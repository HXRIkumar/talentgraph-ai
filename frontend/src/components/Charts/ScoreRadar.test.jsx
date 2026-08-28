/**
 * The radar must never render a number that is not in its props.
 *
 * It used to render five: `resume_score + 5`, `ai_confidence * 100`,
 * `ats_score - 5`, `resume_score - 10`, and `ats_score`, with fallbacks of
 * 50/45/40/55/60 — on an analysis that had none of those component scores at
 * all. These tests are the regression for that, expressed as a contract rather
 * than as a list of the old constants: whatever the radar plots must be
 * derivable from what it was handed.
 */

import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

import ScoreRadar, { COMPONENT_MAX, buildRadarData } from './ScoreRadar';

// recharts renders through a ResponsiveContainer that measures its parent, and
// jsdom reports every element as 0x0, so the real chart draws nothing. Mock the
// pieces we use with stand-ins that expose the data they were given: what this
// component is responsible for is *which numbers reach the chart*.
vi.mock('recharts', () => ({
    ResponsiveContainer: ({ children }) => <div>{children}</div>,
    RadarChart: ({ data, children }) => (
        <div data-testid="radar" data-chart={JSON.stringify(data)}>{children}</div>
    ),
    PolarGrid: () => null,
    PolarAngleAxis: () => null,
    PolarRadiusAxis: () => null,
    Radar: () => null,
}));

function plotted() {
    const node = screen.queryByTestId('radar');
    return node ? JSON.parse(node.getAttribute('data-chart')) : [];
}

// Every number the component was given, and every number derivable from one by
// the documented normalisation. Anything else on screen is invented.
function derivable(componentScores) {
    const allowed = new Set();
    for (const [key, raw] of Object.entries(componentScores ?? {})) {
        allowed.add(Number(raw));
        if (COMPONENT_MAX[key]) {
            allowed.add(Math.round((Number(raw) / COMPONENT_MAX[key]) * 100));
        }
    }
    return allowed;
}

describe('buildRadarData', () => {
    it('plots one axis per component present, and no others', () => {
        const data = buildRadarData({ skills: 20, formatting: 9 });
        expect(data.map((d) => d.axis)).toEqual(['Skills', 'Formatting']);
    });

    it('normalises against the documented per-component maximum', () => {
        // ats_evaluator_agent.py: skills is out of 25, experience out of 10.
        expect(buildRadarData({ skills: 25 })).toEqual([{ axis: 'Skills', value: 100 }]);
        expect(buildRadarData({ experience: 5 })).toEqual([{ axis: 'Experience', value: 50 }]);
    });

    it('keeps a real zero — a scored 0 is data, not missing data', () => {
        expect(buildRadarData({ projects: 0 })).toEqual([{ axis: 'Projects', value: 0 }]);
    });

    it('returns nothing for missing, empty or non-numeric input', () => {
        expect(buildRadarData(undefined)).toEqual([]);
        expect(buildRadarData(null)).toEqual([]);
        expect(buildRadarData({})).toEqual([]);
        expect(buildRadarData({ skills: null })).toEqual([]);
        expect(buildRadarData({ skills: 'high' })).toEqual([]);
    });

    it('ignores keys the ATS evaluator does not score', () => {
        // "Education" was an axis on the old radar with no source at all.
        expect(buildRadarData({ education: 20 })).toEqual([]);
    });
});

describe('<ScoreRadar />', () => {
    it('renders only values derivable from its props', () => {
        const scores = { objectives: 20, skills: 22, projects: 15, formatting: 12, experience: 8 };
        render(<ScoreRadar componentScores={scores} />);

        const allowed = derivable(scores);
        for (const point of plotted()) {
            expect(allowed, `${point.axis}=${point.value} is not derivable from props`)
                .toContain(point.value);
        }
        expect(plotted()).toHaveLength(5);
    });

    it('does not invent an axis for a component the payload omits', () => {
        render(<ScoreRadar componentScores={{ skills: 22 }} />);
        expect(plotted().map((d) => d.axis)).toEqual(['Skills']);
    });

    it('shows an explicit empty state, with no numbers, when there are no scores', () => {
        const { container } = render(<ScoreRadar componentScores={undefined} />);
        expect(screen.getByText(/no component scores available/i)).toBeInTheDocument();
        expect(screen.queryByTestId('radar')).toBeNull();
        expect(container.textContent).not.toMatch(/\d/);
    });

    it('renders no numbers for an analysis carrying only overall scores', () => {
        // The exact shape the old radar fabricated from: resume_score and
        // ats_score present, component_scores absent. It drew 50/45/40/55/60.
        const analysis = { resume_score: 82, ats_score: 71, ai_confidence: 0.9 };
        const { container } = render(<ScoreRadar componentScores={analysis.component_scores} />);
        expect(container.textContent).not.toMatch(/\d/);
        expect(container.textContent).not.toMatch(/87|66|72|71/);
    });
});
