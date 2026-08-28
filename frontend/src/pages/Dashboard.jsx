/**
 * Dashboard page — upload + honest analysis summary.
 *
 * HONESTY (v2): nothing here is fabricated. Score breakdown uses the REAL ATS
 * component scores; skill confidence uses the REAL per-skill scores; learning
 * suggestions are the (clearly-labelled illustrative) recommendations from the
 * pipeline. A blank / non-résumé upload shows an honest "insufficient content"
 * state with no scores or skills.
 *
 * @module pages/Dashboard
 */

import { useEffect, useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { useNavigate, Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { useAnalysisStore } from '../store/analysisStore';
import ScoreBreakdownChart from '../components/Charts/ScoreBreakdownChart';
import SkillsGapChart from '../components/Charts/SkillsGapChart';
import { Upload, AlertCircle, FileWarning, Loader2, BookOpen, TrendingUp, Network, Users, ArrowRight } from 'lucide-react';

const TALENT_LINKS = [
    { to: '/talent-graph', icon: Network, title: 'Talent Graph', desc: 'Adjacent skills you’re positioned to learn, with the grounded why.' },
    { to: '/career', icon: TrendingUp, title: 'Career Trajectory', desc: 'Ranked next roles with interpretable readiness & horizon.' },
    { to: '/workforce', icon: Users, title: 'Workforce Intelligence', desc: 'Org-level coverage, gaps & internal-mobility candidates.' },
];

// ATS component sub-scores have different maxima; normalise each to a percentage.
const COMPONENT_MAX = { objectives: 25, skills: 25, projects: 25, formatting: 15, experience: 10 };
const COMPONENT_COLOR = {
    objectives: '#1D9E75', skills: '#26B487', projects: '#4DC29C',
    formatting: '#80D4B8', experience: '#B3E6D4',
};
const pctOf = (v, max) => Math.round(((Number(v) || 0) / max) * 100);

function Skeleton({ className = '' }) {
    return <div className={`skeleton ${className}`} />;
}

export default function Dashboard() {
    const navigate = useNavigate();
    const {
        analyses, currentAnalysis, isAnalyzing, analysisProgress, error,
        fetchMyAnalyses, uploadAndAnalyze,
    } = useAnalysisStore();
    const [uploadError, setUploadError] = useState(null);

    useEffect(() => { fetchMyAnalyses(); }, [fetchMyAnalyses]);

    const latest = currentAnalysis || analyses[0] || null;
    const cp = latest?.career_predictions || {};
    const insufficient = cp.content_status === 'insufficient_content';
    const hasResult = !!latest && !insufficient;

    const onDrop = useCallback(
        async (acceptedFiles, rejectedFiles) => {
            setUploadError(null);
            if (rejectedFiles.length > 0) {
                const err = rejectedFiles[0]?.errors?.[0]?.message || 'Invalid file';
                setUploadError(err);
                toast.error(err);
                return;
            }
            const file = acceptedFiles[0];
            if (!file) return;
            try {
                const result = await uploadAndAnalyze(file);
                const status = result?.career_predictions?.content_status;
                if (status === 'insufficient_content') {
                    toast('We couldn’t read a résumé from that file.', { icon: '⚠️' });
                } else {
                    toast.success('Analysis complete!');
                    if (result?.id) navigate(`/analysis/${result.id}`);
                }
            } catch (err) {
                toast.error(err.message || 'Upload failed');
            }
        },
        [uploadAndAnalyze, navigate],
    );

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: { 'application/pdf': ['.pdf'] },
        maxFiles: 1,
        maxSize: 10 * 1024 * 1024,
    });

    // ── REAL data (no fabrication) ───────────────────────────────────────────
    const comp = cp.component_scores || {};
    // Only the components the payload actually carries. `pctOf(undefined, 25)`
    // is 0, so mapping over every known key turned a component the analysis
    // never recorded into a measured zero — while ScoreRadar, on this page and
    // from this same object, correctly declines to plot it.
    const scoreBreakdown = hasResult
        ? Object.keys(COMPONENT_MAX)
            .filter((k) => comp[k] != null)
            .map((k) => ({
                label: k.charAt(0).toUpperCase() + k.slice(1),
                value: pctOf(comp[k], COMPONENT_MAX[k]),
                color: COMPONENT_COLOR[k],
            }))
        : [];
    const presentSkills = hasResult ? (latest?.present_skills ?? []) : [];
    const missingSkills = hasResult ? (latest?.missing_skills ?? []) : [];
    const skillScores = latest?.keyword_heatmap || {};   // real per-skill confidence (0–1)
    const learning = hasResult ? (cp.learning || []) : [];

    const isLoading = !latest && analyses.length === 0;

    return (
        <div className="space-y-6 animate-fade-in">
            <div>
                <h1 className="text-2xl font-bold font-display">Dashboard</h1>
                <p className="text-dark-400 mt-1">Upload a résumé to extract a grounded skill profile.</p>
            </div>

            {/* Upload Zone */}
            <div
                {...getRootProps()}
                className={`glass-card p-10 border-2 border-dashed cursor-pointer transition-all duration-300 text-center ${isDragActive ? 'border-primary-500 bg-primary-500/5' : 'border-dark-600 hover:border-primary-500/50'}`}
            >
                <input {...getInputProps()} />
                {isAnalyzing ? (
                    <div className="flex flex-col items-center gap-3">
                        <Loader2 className="w-12 h-12 text-primary-400 animate-spin" />
                        <p className="text-lg font-medium text-primary-400">{analysisProgress}</p>
                        <div className="w-64 h-2 bg-dark-800 rounded-full overflow-hidden">
                            <div className="h-full bg-primary-500 rounded-full animate-pulse" style={{ width: '70%' }} />
                        </div>
                    </div>
                ) : (
                    <>
                        <Upload className="w-12 h-12 text-dark-400 mx-auto mb-4" />
                        <p className="text-lg font-medium">{isDragActive ? 'Drop your PDF here' : 'Drag & drop a résumé PDF'}</p>
                        <p className="text-sm text-dark-400 mt-2">or click to browse • Max 10MB • text-based PDF</p>
                    </>
                )}
            </div>

            {(uploadError || error) && (
                <div className="flex items-center gap-3 p-4 glass-card border-red-500/30 bg-red-500/5">
                    <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0" />
                    <p className="text-sm text-red-400">{uploadError || error}</p>
                </div>
            )}

            {/* Honest insufficient-content state — NO scores, NO skills */}
            {insufficient && (
                <div className="glass-card p-6 border-amber-500/30 bg-amber-500/5">
                    <div className="flex items-start gap-3">
                        <FileWarning className="w-6 h-6 text-amber-400 flex-shrink-0 mt-0.5" />
                        <div>
                            <h3 className="font-semibold text-amber-200">We couldn’t analyze this file</h3>
                            <p className="text-sm text-dark-300 mt-1">
                                {cp.content_message || 'This doesn’t look like a résumé.'}
                            </p>
                            <p className="text-sm text-dark-400 mt-2">
                                No skills or scores were generated — we only show what we can read from a real,
                                text-based résumé. Try a different PDF (not a scan or a blank file).
                            </p>
                        </div>
                    </div>
                </div>
            )}

            {/* Talent intelligence — the lead */}
            <div>
                <h2 className="text-lg font-semibold font-display mb-3">Talent intelligence</h2>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    {TALENT_LINKS.map(({ to, icon: Icon, title, desc }) => (
                        <Link key={to} to={to} className="glass-card p-5 group hover:border-primary-500/40 transition-all duration-200">
                            <div className="flex items-center justify-between">
                                <Icon className="w-6 h-6 text-primary-400" />
                                <ArrowRight className="w-4 h-4 text-dark-500 group-hover:text-primary-400 transition-colors" />
                            </div>
                            <p className="mt-3 font-semibold group-hover:text-primary-400 transition-colors">{title}</p>
                            <p className="text-sm text-dark-400 mt-1">{desc}</p>
                        </Link>
                    ))}
                </div>
            </div>

            {isLoading && !isAnalyzing && (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <div className="glass-card p-6 space-y-4">
                        <Skeleton className="w-40 h-5" />
                        {[1, 2, 3, 4, 5].map((i) => (
                            <div key={i} className="space-y-2">
                                <Skeleton className="w-24 h-3" />
                                <Skeleton className="w-full h-2.5" />
                            </div>
                        ))}
                    </div>
                    <div className="glass-card p-6">
                        <Skeleton className="w-40 h-5 mb-4" />
                        <Skeleton className="w-44 h-44 rounded-full mx-auto" />
                    </div>
                </div>
            )}

            {/* Résumé Health (ATS) — secondary, REAL component scores */}
            {hasResult && (
                <div>
                    <h2 className="text-sm font-semibold text-dark-400 uppercase tracking-wide mb-3">
                        Résumé health (ATS) — secondary
                    </h2>
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        <ScoreBreakdownChart scores={scoreBreakdown} />
                        <SkillsGapChart presentSkills={presentSkills} missingSkills={missingSkills} />
                    </div>
                </div>
            )}

            {/* Skill confidence — REAL per-skill scores from the parser */}
            {hasResult && presentSkills.length > 0 && (
                <div className="glass-card p-6">
                    <div className="flex items-center gap-2 mb-1">
                        <TrendingUp className="w-5 h-5 text-primary-400" />
                        <h3 className="text-lg font-semibold">Extracted skills</h3>
                    </div>
                    <p className="text-xs text-dark-400 mb-4">
                        Confidence = how prominently each skill appears in your résumé (frequency + position).
                    </p>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {presentSkills.slice(0, 12).map((skill, i) => {
                            const name = typeof skill === 'string' ? skill : skill?.name || skill;
                            const raw = skillScores[name];
                            const pct = raw != null ? Math.round(raw * 100) : null;
                            return (
                                <div key={i}>
                                    <div className="flex justify-between mb-1">
                                        <span className="text-sm text-dark-300">{name}</span>
                                        <span className="text-xs font-mono text-dark-400">{pct != null ? `${pct}%` : '—'}</span>
                                    </div>
                                    <div className="w-full h-1.5 bg-dark-800 rounded-full overflow-hidden">
                                        <div className="h-full rounded-full bg-primary-500 transition-all duration-700"
                                            style={{ width: `${pct ?? 0}%` }} />
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            )}

            {/* Suggested learning — illustrative, clearly labelled (no fake brands) */}
            {hasResult && learning.length > 0 && (
                <div className="glass-card p-6">
                    <div className="flex items-center gap-2 mb-1">
                        <BookOpen className="w-5 h-5 text-primary-400" />
                        <h3 className="text-lg font-semibold">Suggested learning</h3>
                    </div>
                    <p className="text-xs text-dark-400 mb-4">
                        Illustrative paths to close gaps toward your next role — not affiliate/catalog data.
                    </p>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {learning.slice(0, 6).map((rec, i) => (
                            <div key={i} className="p-4 bg-dark-800/50 border border-dark-700 rounded-xl">
                                <p className="text-sm font-medium">{rec.skill}</p>
                                <p className="text-xs text-dark-400 mt-1">
                                    {(rec.resources || []).map((r) => r.type).join(' · ') || 'course · project · certification'}
                                </p>
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}
