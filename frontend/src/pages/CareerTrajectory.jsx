/**
 * CareerTrajectory — current role -> ranked next roles, each with a readiness
 * bar, horizon badge, and an expandable "Why this recommendation?" (WhyPanel).
 * @module pages/CareerTrajectory
 */
import { useCallback, useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import { TrendingUp, Clock, ChevronDown, ChevronUp, Loader2 } from 'lucide-react';

import { getTrajectory } from '../api/talent';
import { useLatestSkills } from '../hooks/useLatestSkills';
import SkillInput from '../components/SkillInput';
import WhyPanel from '../components/WhyPanel';
import EmptyState from '../components/UI/EmptyState';

function ReadinessBar({ value }) {
    const pct = Math.round((value ?? 0) * 100);
    return (
        <div className="w-full h-2 bg-dark-800 rounded-full overflow-hidden">
            <div className="h-full rounded-full bg-primary-500 transition-all duration-500" style={{ width: `${pct}%` }} />
        </div>
    );
}

function RoleCard({ role }) {
    const [open, setOpen] = useState(false);
    const pct = Math.round((role.readiness ?? 0) * 100);
    return (
        <div className="glass-card p-5">
            <div className="flex items-start justify-between gap-3">
                <div>
                    <h3 className="text-lg font-semibold">{role.role}</h3>
                    <p className="text-xs text-dark-400">{role.family}</p>
                </div>
                <span className="flex items-center gap-1 text-xs px-2 py-1 rounded-full bg-dark-800 border border-dark-600 text-dark-300">
                    <Clock className="w-3 h-3" /> ~{role.horizon_months} mo
                </span>
            </div>

            <div className="mt-3 flex items-center gap-3">
                <ReadinessBar value={role.readiness} />
                <span className="font-mono text-sm text-primary-400 w-12 text-right">{pct}%</span>
            </div>

            <div className="mt-3 flex flex-wrap gap-1.5">
                {(role.present_core || []).slice(0, 6).map((s) => (
                    <span key={s} className="text-[11px] px-2 py-0.5 rounded-full bg-primary-500/10 text-primary-300 border border-primary-500/20">{s}</span>
                ))}
                {(role.missing_core || []).slice(0, 4).map((s) => (
                    <span key={s} className="text-[11px] px-2 py-0.5 rounded-full bg-red-500/10 text-red-300 border border-red-500/20">missing: {s}</span>
                ))}
            </div>

            <button
                onClick={() => setOpen((o) => !o)}
                className="mt-4 flex items-center gap-1 text-sm text-primary-400 hover:text-primary-300"
            >
                {open ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                Why this recommendation?
            </button>
            {open && (
                <div className="mt-3 pt-3 border-t border-dark-700">
                    <WhyPanel explainability={role.explainability} />
                </div>
            )}
        </div>
    );
}

/**
 * Why the server says it inferred no role, quoted rather than re-narrated.
 *
 * The backend distinguishes "no skills were supplied" from "skills were
 * supplied and scored 0 readiness against all 82 roles" and ships the reason on
 * `current_readiness.explainability.method`. This page used to hardcode "Add
 * some skills above", which is the wrong story for the second case — and the
 * second case is the one that reaches a user, because `load()` never fires
 * without skills. The empty state has no more right to invent its explanation
 * than a chart has to invent its numbers.
 * @param {object} data trajectory payload
 * @returns {string} the served reason, or a neutral fallback if it is absent
 */
export function noRoleMessage(data) {
    return data?.current_readiness?.explainability?.method
        || 'No current role could be inferred from these skills.';
}

export default function CareerTrajectory() {
    const { skills: initialSkills, latest, isDemo } = useLatestSkills();
    const [skills, setSkills] = useState(initialSkills);
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(false);

    useEffect(() => { setSkills(initialSkills); }, [initialSkills.join(',')]); // eslint-disable-line

    const load = useCallback(async (sk) => {
        if (!sk?.length) return;
        setLoading(true);
        try {
            const res = await getTrajectory(sk, latest?.current_title || null, 6);
            setData(res.data);
        } catch (e) {
            toast.error(e.message || 'Failed to load trajectory');
        } finally {
            setLoading(false);
        }
    }, [latest]);

    useEffect(() => { load(skills); }, [skills, load]);

    return (
        <div className="space-y-6 animate-fade-in">
            <div className="flex items-center gap-3">
                <TrendingUp className="w-6 h-6 text-primary-400" />
                <div>
                    <h1 className="text-2xl font-bold font-display">Career Trajectory</h1>
                    <p className="text-dark-400 text-sm">
                        Where your skills can take you next — with the interpretable readiness behind each move.
                    </p>
                </div>
            </div>

            <SkillInput skills={skills} onApply={setSkills} isDemo={isDemo} />

            {loading && (
                <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 text-primary-400 animate-spin" /></div>
            )}

            {data && !loading && !data.current_role && (
                <EmptyState
                    icon={TrendingUp}
                    title="No role to report"
                    message={noRoleMessage(data)}
                />
            )}

            {data && !loading && data.current_role && (
                <>
                    <div className="glass-card p-5">
                        <p className="text-xs uppercase tracking-wide text-dark-400">Best-fit current role</p>
                        <div className="flex items-center justify-between gap-3 mt-1">
                            <h2 className="text-xl font-bold">{data.current_role}</h2>
                            <span className="font-mono text-primary-400">
                                {Math.round((data.current_readiness?.readiness ?? 0) * 100)}% match
                            </span>
                        </div>
                    </div>

                    <div>
                        <h3 className="text-sm font-semibold text-dark-300 mb-3">Recommended next roles</h3>
                        {(data.next_roles || []).length > 0 ? (
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {data.next_roles.map((r) => <RoleCard key={r.role} role={r} />)}
                            </div>
                        ) : (
                            <EmptyState title="No next-role suggestions for this skill set"
                                message="Try adding more skills to surface adjacent roles." />
                        )}
                    </div>
                </>
            )}
        </div>
    );
}
