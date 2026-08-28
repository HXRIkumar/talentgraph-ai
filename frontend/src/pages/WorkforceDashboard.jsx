/**
 * WorkforceDashboard — org-level talent intelligence over many résumés.
 * Load the synthetic demo batch (or upload PDFs) → skill distribution, gaps,
 * internal-mobility candidates with drill-down evidence, promotion-ready count.
 * @module pages/WorkforceDashboard
 */
import { useCallback, useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import {
    BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
} from 'recharts';
import { Users, Upload, Loader2, ArrowUpRight, Award } from 'lucide-react';

import { runDemoBatch, uploadBatch } from '../api/workforce';

function StatCard({ label, value, sub }) {
    return (
        <div className="glass-card p-4">
            <p className="text-xs text-dark-400 uppercase tracking-wide">{label}</p>
            <p className="text-2xl font-bold mt-1 text-primary-400">{value}</p>
            {sub && <p className="text-xs text-dark-400 mt-0.5">{sub}</p>}
        </div>
    );
}

function MobilitySection({ role, info }) {
    const [open, setOpen] = useState(false);
    return (
        <div className="glass-card p-4">
            <button onClick={() => setOpen((o) => !o)} className="w-full flex items-center justify-between">
                <span className="flex items-center gap-2 font-medium">
                    <ArrowUpRight className="w-4 h-4 text-primary-400" /> {role}
                </span>
                <span className="text-sm text-dark-300">{info.ready_count} ready</span>
            </button>
            {open && (
                <div className="mt-3 overflow-x-auto">
                    <table className="w-full text-sm">
                        <thead>
                            <tr className="text-left text-xs text-dark-400 border-b border-dark-700">
                                <th className="py-2">Person</th><th>Current role</th><th>Readiness</th><th>Would need</th>
                            </tr>
                        </thead>
                        <tbody>
                            {info.candidates.map((c) => (
                                <tr key={c.name} className="border-b border-dark-800">
                                    <td className="py-2 font-medium">{c.name}</td>
                                    <td className="text-dark-300">{c.current_role}</td>
                                    <td className="font-mono text-primary-400">{Math.round(c.readiness * 100)}%</td>
                                    <td className="text-dark-400">{(c.missing_core || []).join(', ') || '—'}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}

export default function WorkforceDashboard() {
    const [agg, setAgg] = useState(null);
    const [loading, setLoading] = useState(false);

    const loadDemo = useCallback(async () => {
        setLoading(true);
        try {
            const res = await runDemoBatch();
            setAgg(res.data.aggregate);
            toast.success('Loaded synthetic workforce batch');
        } catch (e) {
            toast.error(e.message || 'Failed to load demo batch');
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => { loadDemo(); }, [loadDemo]);

    const onUpload = async (e) => {
        const files = e.target.files;
        if (!files?.length) return;
        setLoading(true);
        try {
            const res = await uploadBatch(files, 'Uploaded batch');
            setAgg(res.data.aggregate);
            toast.success(`Processed ${files.length} résumés`);
        } catch (err) {
            toast.error(err.message || 'Upload failed');
        } finally {
            setLoading(false);
        }
    };

    const topSkills = (agg?.top_present_skills || []).slice(0, 10);

    return (
        <div className="space-y-6 animate-fade-in">
            <div className="flex items-center justify-between gap-3 flex-wrap">
                <div className="flex items-center gap-3">
                    <Users className="w-6 h-6 text-primary-400" />
                    <div>
                        <h1 className="text-2xl font-bold font-display">Workforce Intelligence</h1>
                        <p className="text-dark-400 text-sm">Skill coverage, gaps, and internal-mobility candidates across a résumé set.</p>
                    </div>
                </div>
                <div className="flex items-center gap-2">
                    <button onClick={loadDemo} className="px-3 py-2 rounded-lg bg-dark-800 border border-dark-600 hover:border-primary-500/40 text-sm">
                        Load synthetic batch
                    </button>
                    <label className="px-3 py-2 rounded-lg bg-primary-600 hover:bg-primary-500 text-white text-sm cursor-pointer flex items-center gap-2">
                        <Upload className="w-4 h-4" /> Upload PDFs
                        <input type="file" accept="application/pdf" multiple className="hidden" onChange={onUpload} />
                    </label>
                </div>
            </div>

            {loading && <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 text-primary-400 animate-spin" /></div>}

            {agg && !loading && (
                <>
                    <p className="text-[11px] text-amber-300/80">{agg.note}</p>

                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <StatCard label="Headcount" value={agg.headcount} />
                        <StatCard
                            label="Promotion-ready"
                            value={agg.promotion_ready?.count ?? 0}
                            sub={
                                agg.promotion_ready?.threshold_pct != null
                                    ? `top next-role readiness ≥ ${agg.promotion_ready.threshold_pct}%`
                                    : 'top next-role readiness above the configured threshold'
                            }
                        />
                        <StatCard label="Distinct skills" value={Object.keys(agg.skill_distribution || {}).length} />
                        <StatCard label="Target roles" value={(agg.target_roles || []).length} />
                    </div>

                    {/* Skill distribution */}
                    <div className="glass-card p-5">
                        <h3 className="text-sm font-semibold mb-4">Top skills across the workforce</h3>
                        <ResponsiveContainer width="100%" height={280}>
                            <BarChart data={topSkills} layout="vertical" margin={{ left: 30 }}>
                                <XAxis type="number" stroke="#64748b" fontSize={11} />
                                <YAxis type="category" dataKey="skill" stroke="#94a3b8" fontSize={11} width={110} />
                                <Tooltip contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8 }} />
                                <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                                    {topSkills.map((_, i) => <Cell key={i} fill="#1D9E75" />)}
                                </Bar>
                            </BarChart>
                        </ResponsiveContainer>
                    </div>

                    {/* Skill gaps */}
                    {(agg.top_skill_gaps || []).length > 0 && (
                        <div className="glass-card p-5">
                            <h3 className="text-sm font-semibold mb-3">Biggest skill gaps vs target roles</h3>
                            <div className="flex flex-wrap gap-2">
                                {agg.top_skill_gaps.slice(0, 12).map((g) => (
                                    <span key={g.skill} className="text-xs px-2.5 py-1 rounded-full bg-red-500/10 text-red-300 border border-red-500/20">
                                        {g.skill} <span className="text-red-400/70">· missing in {g.missing_in}</span>
                                    </span>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Internal mobility */}
                    <div>
                        <h3 className="text-sm font-semibold text-dark-300 mb-3 flex items-center gap-2">
                            <Award className="w-4 h-4 text-primary-400" /> Internal-mobility candidates (click to drill into evidence)
                        </h3>
                        <div className="space-y-3">
                            {Object.entries(agg.mobility_candidates || {}).map(([role, info]) => (
                                <MobilitySection key={role} role={role} info={info} />
                            ))}
                        </div>
                    </div>

                    <p className="text-[11px] text-dark-500 pt-2 border-t border-dark-700">{agg.provenance}</p>
                </>
            )}
        </div>
    );
}
