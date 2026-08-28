/**
 * A KPI card must not claim more than the number behind it measures.
 *
 * `ai_confidence` is the share of pipeline agents that completed without
 * raising. It shipped as a card labelled "AI Confidence", so a recipe uploaded
 * as a résumé — zero skills, zero scores, every agent completing normally and
 * honestly finding nothing — reported 100%.
 *
 * This is the one shape the provenance gate cannot catch. R1-R7 ask whether a
 * number has a source; this number has an honest one. The lie was the label,
 * and a label is not something a static rule can check, so it is checked here.
 */

import { describe, expect, it } from 'vitest';

import { buildKpis } from './Analysis';

const kpi = (a, label) => buildKpis(a).find((k) => k.label === label);

describe('buildKpis', () => {
    it('does not call the pipeline metric a confidence', () => {
        const labels = buildKpis({ ai_confidence: 1.0 }).map((k) => k.label);
        expect(labels).not.toContain('AI Confidence');
        expect(labels).toContain('Pipeline Completed');
    });

    it('reports a completed run over an empty document without claiming certainty', () => {
        // Exactly the non-résumé payload the API serves: every agent ran, and
        // there was nothing to find.
        const nonResume = {
            ai_confidence: 1.0,
            resume_score: 0,
            ats_score: 0,
            present_skills: [],
        };

        expect(kpi(nonResume, 'Pipeline Completed').value).toBe('100%');
        expect(kpi(nonResume, 'Resume Score').value).toBe(0);
        expect(kpi(nonResume, 'ATS Score').value).toBe(0);
    });

    it('converts the fraction at the render boundary', () => {
        expect(kpi({ ai_confidence: 0.62 }, 'Pipeline Completed').value).toBe('62%');
        expect(kpi({ ai_confidence: 0.8 }, 'Pipeline Completed').value).toBe('80%');
    });

    it('distinguishes a measured zero from a missing field', () => {
        // No agent completed. That is a measurement, and it is not 'N/A'.
        expect(kpi({ ai_confidence: 0 }, 'Pipeline Completed').value).toBe('0%');
        expect(kpi({}, 'Pipeline Completed').value).toBe('N/A');
        expect(kpi({ ai_confidence: null }, 'Pipeline Completed').value).toBe('N/A');
    });

    it('renders no number that is not in the payload', () => {
        const numbers = buildKpis({})
            .map((k) => k.value)
            .filter((v) => v !== 'N/A');

        // Absent scores floor at 0 and an absent improvements list has length
        // 0 — every one of those is a zero, never a plausible-looking number.
        expect(numbers).toEqual([0, 0, 0]);
    });
});
