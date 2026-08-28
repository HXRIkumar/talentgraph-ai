/**
 * A render throw must show an error, not a blank page.
 *
 * That failure has already happened here once (commit 37f480d): a runtime
 * import error unmounted the tree and left a white screen with the reason only
 * in the console. These tests pin the three things the boundary owes the user —
 * the message on screen, a way back, and a reset on navigation.
 */

import { MemoryRouter, Route, Routes, useNavigate } from 'react-router-dom';
import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import ErrorBoundary, { RouteErrorBoundary } from './ErrorBoundary';

// React logs caught render errors to console.error; the boundary logs too.
// Silence both so a passing run is not full of red.
beforeEach(() => vi.spyOn(console, 'error').mockImplementation(() => { }));
afterEach(() => vi.restoreAllMocks());

function Boom({ message = 'kaboom' }) {
    throw new Error(message);
}

/**
 * A component whose throwing is controlled by the test, so "Try again" has
 * something to recover to. Deliberately not "throws on the first render only":
 * React re-attempts a failed render, so a self-disarming component recovers by
 * itself and the test would pass without the boundary doing anything.
 */
function controllableThrower() {
    const control = { throwing: true };
    function Controlled() {
        if (control.throwing) throw new Error('this component is broken');
        return <p>recovered content</p>;
    }
    return [Controlled, control];
}

describe('<ErrorBoundary />', () => {
    it('renders its children when nothing throws', () => {
        render(<ErrorBoundary><p>all good</p></ErrorBoundary>);
        expect(screen.getByText('all good')).toBeInTheDocument();
    });

    it('shows the actual error message instead of a blank page', () => {
        const { container } = render(
            <ErrorBoundary><Boom message="framer-motion is not defined" /></ErrorBoundary>,
        );
        expect(screen.getByText(/this page failed to render/i)).toBeInTheDocument();
        expect(screen.getByText('framer-motion is not defined')).toBeInTheDocument();
        expect(container.textContent.trim().length).toBeGreaterThan(0);
    });

    it('offers a reset that re-renders the subtree', () => {
        const [Controlled, control] = controllableThrower();
        render(<ErrorBoundary><Controlled /></ErrorBoundary>);
        expect(screen.getByText('this component is broken')).toBeInTheDocument();

        control.throwing = false;
        fireEvent.click(screen.getByRole('button', { name: /try again/i }));
        expect(screen.getByText('recovered content')).toBeInTheDocument();
        expect(screen.queryByText(/this page failed to render/i)).toBeNull();
    });

    it('offers a way back to the dashboard', () => {
        render(<ErrorBoundary><Boom /></ErrorBoundary>);
        expect(screen.getByRole('link', { name: /back to dashboard/i }))
            .toHaveAttribute('href', '/dashboard');
    });

    it('clears the error when the reset key changes', () => {
        const [Controlled, control] = controllableThrower();
        const { rerender } = render(
            <ErrorBoundary resetKey="/broken"><Controlled /></ErrorBoundary>,
        );
        expect(screen.getByText(/this page failed to render/i)).toBeInTheDocument();

        control.throwing = false;
        rerender(<ErrorBoundary resetKey="/somewhere-else"><Controlled /></ErrorBoundary>);
        expect(screen.getByText('recovered content')).toBeInTheDocument();
    });

    it('logs the error rather than swallowing it', () => {
        render(<ErrorBoundary><Boom message="silently gone?" /></ErrorBoundary>);
        expect(console.error).toHaveBeenCalled();
    });
});

describe('<RouteErrorBoundary />', () => {
    function Navigator() {
        const navigate = useNavigate();
        return <button onClick={() => navigate('/fine')}>go</button>;
    }

    it('recovers when the user navigates away from the broken route', () => {
        render(
            <MemoryRouter initialEntries={['/broken']}>
                <Navigator />
                <RouteErrorBoundary>
                    <Routes>
                        <Route path="/broken" element={<Boom message="this route is broken" />} />
                        <Route path="/fine" element={<p>a working page</p>} />
                    </Routes>
                </RouteErrorBoundary>
            </MemoryRouter>,
        );
        expect(screen.getByText('this route is broken')).toBeInTheDocument();

        fireEvent.click(screen.getByRole('button', { name: 'go' }));
        expect(screen.getByText('a working page')).toBeInTheDocument();
        expect(screen.queryByText(/this page failed to render/i)).toBeNull();
    });
});
