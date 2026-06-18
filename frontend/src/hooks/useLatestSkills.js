/**
 * useLatestSkills — pull the present skills from the user's most recent analysis,
 * falling back to a demo skill set so the talent views are usable before any
 * résumé is uploaded.
 * @module hooks/useLatestSkills
 */
import { useEffect } from 'react';
import { useAnalysisStore } from '../store/analysisStore';

export const DEMO_SKILLS = ['Python', 'FastAPI', 'PostgreSQL', 'Docker', 'Git', 'REST', 'SQL', 'Linux'];

export function useLatestSkills() {
    const { analyses, currentAnalysis, fetchMyAnalyses } = useAnalysisStore();

    useEffect(() => {
        fetchMyAnalyses?.();
    }, [fetchMyAnalyses]);

    const latest = currentAnalysis || analyses?.[0] || null;
    const skills = (latest?.present_skills || [])
        .map((s) => (typeof s === 'string' ? s : s?.name))
        .filter(Boolean);

    return { latest, skills: skills.length ? skills : DEMO_SKILLS, isDemo: skills.length === 0 };
}
