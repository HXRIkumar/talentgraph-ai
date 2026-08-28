/**
 * The breakdown must never render a bar for a component it was not given.
 *
 * It used to substitute five bars — Objectives, Skills, Projects, Formatting,
 * Experience — all reading 0%, whenever `scores` was empty. Labelled zeros are
 * not an empty state: they say "we measured five dimensions and every one was
 * zero", which is a different claim from "we have no component scores". The
 * radar was fixed to stop making exactly that claim; this component sat beside
 * it on the same page, reading the same payload, still making it.
 *
 * Expressed as a contract rather than as a list of the old labels: every bar
 * rendered must correspond to something in props.
 */

import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import ScoreBreakdownChart from './ScoreBreakdownChart';

const COMPONENTS = ['Objectives', 'Skills', 'Projects', 'Formatting', 'Experience'];

describe('ScoreBreakdownChart', () => {
    it('renders an explicit empty state rather than five zeros', () => {
        render(<ScoreBreakdownChart scores={[]} />);

        expect(screen.getByText(/no component scores available/i)).toBeInTheDocument();
        for (const label of COMPONENTS) {
            expect(screen.queryByText(label)).not.toBeInTheDocument();
        }
        expect(screen.queryByText('0%')).not.toBeInTheDocument();
    });

    it('treats a missing prop the same as an empty one', () => {
        render(<ScoreBreakdownChart />);
        expect(screen.getByText(/no component scores available/i)).toBeInTheDocument();
        expect(screen.queryByText('0%')).not.toBeInTheDocument();
    });

    it('renders only the components it was handed', () => {
        render(<ScoreBreakdownChart scores={[{ label: 'Skills', value: 80 }]} />);

        expect(screen.getByText('Skills')).toBeInTheDocument();
        expect(screen.getByText('80%')).toBeInTheDocument();
        for (const label of COMPONENTS.filter((l) => l !== 'Skills')) {
            expect(screen.queryByText(label)).not.toBeInTheDocument();
        }
    });

    it('renders a measured zero, which is a real value', () => {
        // The point of the empty state is to distinguish absent from zero, so
        // a component genuinely scored at 0 must still show up as a bar.
        render(<ScoreBreakdownChart scores={[{ label: 'Projects', value: 0 }]} />);

        expect(screen.getByText('Projects')).toBeInTheDocument();
        expect(screen.getByText('0%')).toBeInTheDocument();
        expect(screen.queryByText(/no component scores available/i)).not.toBeInTheDocument();
    });

    it('renders no number that is not derived from its props', () => {
        const scores = [
            { label: 'Skills', value: 64 },
            { label: 'Experience', value: 30 },
        ];
        const { container } = render(<ScoreBreakdownChart scores={scores} />);

        const shown = [...container.querySelectorAll('span')]
            .map((el) => el.textContent)
            .filter((t) => /\d/.test(t));

        expect(shown.sort()).toEqual(['30%', '64%']);
    });
});
