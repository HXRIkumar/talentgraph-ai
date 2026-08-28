/**
 * The confidence bar renders a unit, not a guess.
 *
 * `career_prediction_agent._compute_confidence` returns 0.0–1.0. The bar and
 * label are percentages. Before the fix the component rendered `width: 0.62%`
 * and the label "1%" for a confidence of 0.62 — a real number, displayed as a
 * completely different one. It also fell back to `90 - i * 15` when a
 * prediction carried no confidence, which invented four descending bars out of
 * the row index.
 */

import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import CareerPredictionRow, { confidencePercent } from './CareerPredictionRow';

describe('confidencePercent', () => {
    it('converts the backend fraction to a percentage', () => {
        expect(confidencePercent({ confidence: 0.62 })).toBeCloseTo(62);
        expect(confidencePercent({ confidence: 1 })).toBe(100);
        expect(confidencePercent({ confidence: 0 })).toBe(0);
    });

    it('returns null rather than a default when there is no confidence', () => {
        expect(confidencePercent({ role: 'Staff Engineer' })).toBeNull();
        expect(confidencePercent({ confidence: null })).toBeNull();
        expect(confidencePercent('Staff Engineer')).toBeNull();
        expect(confidencePercent({ confidence: 'high' })).toBeNull();
    });
});

describe('<CareerPredictionRow />', () => {
    it('labels 0.62 as 62%, not 1%', () => {
        render(<CareerPredictionRow prediction={{ role: 'Staff Engineer', confidence: 0.62 }} rank={1} />);
        expect(screen.getByText('62%')).toBeInTheDocument();
        expect(screen.queryByText('1%')).toBeNull();
    });

    it('sizes the bar in percent, so 0.62 is most of the track', () => {
        render(<CareerPredictionRow prediction={{ role: 'Staff Engineer', confidence: 0.62 }} rank={1} />);
        expect(screen.getByTestId('confidence-bar')).toHaveStyle({ width: '62%' });
    });

    it('renders a zero-width bar for a real zero', () => {
        render(<CareerPredictionRow prediction={{ role: 'Astronaut', confidence: 0 }} rank={4} />);
        expect(screen.getByTestId('confidence-bar')).toHaveStyle({ width: '0%' });
        expect(screen.getByText('0%')).toBeInTheDocument();
    });

    it('renders no bar and an em dash when confidence is absent', () => {
        const { container } = render(
            <CareerPredictionRow prediction={{ role: 'Staff Engineer' }} rank={3} />,
        );
        expect(screen.queryByTestId('confidence-bar')).toBeNull();
        expect(screen.getByText('—')).toBeInTheDocument();
        // The rank is the only number on the row — no fabricated percentage.
        expect(container.textContent.match(/\d+/g)).toEqual(['3']);
    });

    it('handles a bare role string without inventing a confidence', () => {
        render(<CareerPredictionRow prediction="Engineering Manager" rank={2} />);
        expect(screen.getByText('Engineering Manager')).toBeInTheDocument();
        expect(screen.queryByTestId('confidence-bar')).toBeNull();
        expect(screen.getByText('—')).toBeInTheDocument();
    });

    it('does not derive a percentage from the row position', () => {
        // The old fallback was `90 - i * 15`: rank 1 -> 90%, rank 2 -> 75%, ...
        render(<CareerPredictionRow prediction={{ role: 'Architect' }} rank={1} />);
        expect(screen.queryByText('90%')).toBeNull();
    });
});
