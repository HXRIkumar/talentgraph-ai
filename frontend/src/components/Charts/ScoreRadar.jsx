/**
 * Score Radar — the five ATS component scores, and nothing else.
 *
 * This panel used to compute its axes as arithmetic on two unrelated scores
 * (`resume_score + 5`, `ats_score - 5`, `resume_score - 10`) with hardcoded
 * fallbacks of 50/45/40/55/60, including an "Education" axis with no source at
 * all. In a project whose whole claim is that it does not fabricate, it was the
 * most-visible fabricated thing on the screen.
 *
 * The contract now: every plotted value is one component the ATS evaluator
 * actually scored, normalised to a percentage of that component's documented
 * maximum. A component missing from the payload is not plotted. No components
 * at all means an explicit empty state, never a number.
 *
 * @module components/Charts/ScoreRadar
 */

import {
    Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer,
} from 'recharts';
import { AlertTriangle } from 'lucide-react';

// Maximum points the ATS evaluator assigns per component (ats_evaluator_agent.py).
// Used only to normalise a real score into a percentage — never to invent one.
export const COMPONENT_MAX = {
    objectives: 25, skills: 25, projects: 25, formatting: 15, experience: 10,
};

export const COMPONENT_LABEL = {
    objectives: 'Objectives', skills: 'Skills', projects: 'Projects',
    formatting: 'Formatting', experience: 'Experience',
};

/**
 * Turn the API's `component_scores` into radar axes.
 *
 * @param {Record<string, number>|null|undefined} componentScores
 * @returns {{axis: string, value: number}[]} One entry per component actually
 *   present and numeric. Never longer than the input; never invents an axis.
 */
export function buildRadarData(componentScores) {
    const scores = componentScores ?? {};
    return Object.keys(COMPONENT_MAX)
        .filter((key) => scores[key] != null && Number.isFinite(Number(scores[key])))
        .map((key) => ({
            axis: COMPONENT_LABEL[key],
            value: Math.round((Number(scores[key]) / COMPONENT_MAX[key]) * 100),
        }));
}

export default function ScoreRadar({ componentScores }) {
    const data = buildRadarData(componentScores);

    if (data.length === 0) {
        return (
            <div className="h-[220px] flex flex-col items-center justify-center text-center px-4">
                <AlertTriangle className="w-6 h-6 text-dark-500 mb-2" />
                <p className="text-sm text-dark-400">No component scores available</p>
                <p className="text-xs text-dark-500 mt-1">
                    This analysis did not record per-component ATS scores, so there is
                    nothing to plot.
                </p>
            </div>
        );
    }

    return (
        <ResponsiveContainer width="100%" height={220}>
            <RadarChart data={data} cx="50%" cy="50%" outerRadius="70%">
                <PolarGrid stroke="#334155" />
                <PolarAngleAxis dataKey="axis" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <PolarRadiusAxis
                    angle={90}
                    domain={[0, 100]}
                    tick={{ fill: '#64748b', fontSize: 10 }}
                />
                <Radar
                    dataKey="value"
                    stroke="#1D9E75"
                    fill="#1D9E75"
                    fillOpacity={0.2}
                    strokeWidth={2}
                />
            </RadarChart>
        </ResponsiveContainer>
    );
}
