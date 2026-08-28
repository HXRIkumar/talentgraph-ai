/**
 * Score breakdown component — one horizontal progress bar per component score.
 *
 * Displays whichever of Objectives, Skills, Projects, Formatting and Experience
 * the payload actually carries. It used to fall back to all five at 0%, which
 * reads as "you scored zero on every dimension" rather than "we have no
 * component scores" — the same claim the radar was fixed to stop making, in the
 * component sitting next to it on the same page and reading the same object.
 * Absent data now renders an explicit empty state, matching ScoreRadar.
 *
 * @param {{ scores: { label: string, value: number, color?: string }[] }} props
 * @module components/Charts/ScoreBreakdownChart
 */

import React from 'react';
import { AlertTriangle } from 'lucide-react';

const ScoreBreakdownChart = React.memo(function ScoreBreakdownChart({ scores }) {
    const data = scores ?? [];

    if (data.length === 0) {
        return (
            <div className="glass-card p-6">
                <h3 className="text-lg font-semibold mb-5">Score Breakdown</h3>
                <div className="h-[220px] flex flex-col items-center justify-center text-center px-4">
                    <AlertTriangle className="w-6 h-6 text-dark-500 mb-2" />
                    <p className="text-sm text-dark-400">No component scores available</p>
                    <p className="text-xs text-dark-500 mt-1">
                        This analysis did not record per-component ATS scores, so there is
                        nothing to break down.
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className="glass-card p-6">
            <h3 className="text-lg font-semibold mb-5">Score Breakdown</h3>
            <div className="space-y-4">
                {data.map(({ label, value, color }, i) => (
                    <div key={i}>
                        <div className="flex items-center justify-between mb-1.5">
                            <span className="text-sm text-dark-300">{label}</span>
                            <span className="text-sm font-mono font-bold text-dark-200">
                                {Math.round(value)}%
                            </span>
                        </div>
                        <div className="w-full h-2.5 bg-dark-800 rounded-full overflow-hidden">
                            <div
                                className="h-full rounded-full transition-all duration-700 ease-out"
                                style={{
                                    width: `${Math.min(value, 100)}%`,
                                    backgroundColor: color || '#1D9E75',
                                }}
                            />
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
});

export default ScoreBreakdownChart;
