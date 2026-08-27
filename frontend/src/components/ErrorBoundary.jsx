/**
 * Error boundary — stops a render throw from blanking the whole app.
 *
 * Without one, any exception thrown while rendering unmounts the entire tree and
 * leaves a white page with the error only in the console (this has happened here
 * before: commit 37f480d). Two are mounted:
 *
 * - `<ErrorBoundary>` at the root in `main.jsx`, outside the router, as a
 *   last-resort backstop. Its fallback uses a plain anchor because router
 *   components are not available above `<BrowserRouter>`.
 * - `<RouteErrorBoundary>` around each routed page in `App.jsx`, so one broken
 *   page keeps the shell and navigation alive and resets itself on navigation.
 *
 * @module components/ErrorBoundary
 */

import { Component } from 'react';
import { useLocation } from 'react-router-dom';
import { AlertTriangle, RotateCcw } from 'lucide-react';

function DefaultFallback({ error, onReset }) {
    return (
        <div className="flex items-center justify-center min-h-[60vh] p-6">
            <div className="glass-card p-8 max-w-lg w-full text-center">
                <div className="w-12 h-12 rounded-xl bg-red-500/10 flex items-center justify-center mx-auto mb-4">
                    <AlertTriangle className="w-6 h-6 text-red-400" />
                </div>
                <h2 className="text-lg font-semibold mb-2">This page failed to render</h2>
                <p className="text-sm text-dark-400">
                    The error is shown below rather than hidden behind a blank screen.
                </p>
                <pre className="mt-4 text-left font-mono text-xs text-dark-300 bg-dark-800/50 border border-dark-700 rounded-xl p-4 overflow-x-auto whitespace-pre-wrap">
                    {error?.message || String(error)}
                </pre>
                <div className="flex items-center justify-center gap-3 mt-6">
                    <button
                        onClick={onReset}
                        className="inline-flex items-center gap-2 px-5 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-500 transition-colors text-sm font-medium"
                    >
                        <RotateCcw className="w-4 h-4" />
                        Try again
                    </button>
                    <a
                        href="/dashboard"
                        className="px-5 py-2 rounded-lg bg-dark-800 text-dark-300 hover:text-dark-100 hover:bg-dark-700 transition-colors text-sm font-medium"
                    >
                        Back to dashboard
                    </a>
                </div>
            </div>
        </div>
    );
}

export default class ErrorBoundary extends Component {
    state = { error: null };

    static getDerivedStateFromError(error) {
        return { error };
    }

    componentDidCatch(error, errorInfo) {
        console.error('Render error caught by boundary:', error, errorInfo);
    }

    componentDidUpdate(prevProps) {
        // Clear the error when the reset key changes — e.g. the user navigates
        // to a different route — so a broken page does not stick around.
        if (this.state.error && prevProps.resetKey !== this.props.resetKey) {
            this.setState({ error: null });
        }
    }

    handleReset = () => this.setState({ error: null });

    render() {
        const { error } = this.state;
        if (error) {
            return <DefaultFallback error={error} onReset={this.handleReset} />;
        }
        return this.props.children;
    }
}

/** Route-level boundary: resets itself whenever the path changes. */
export function RouteErrorBoundary({ children }) {
    const location = useLocation();
    return <ErrorBoundary resetKey={location.pathname}>{children}</ErrorBoundary>;
}
