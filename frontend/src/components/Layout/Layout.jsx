/**
 * Layout — authenticated app shell: persistent Sidebar + scrollable content.
 * @module components/Layout/Layout
 */
import Sidebar from './Sidebar';

export default function Layout({ children }) {
    return (
        <div className="flex min-h-screen bg-dark-950 text-dark-100">
            <Sidebar />
            <main className="flex-1 overflow-x-hidden">
                <div className="max-w-7xl mx-auto px-6 py-6">{children}</div>
            </main>
        </div>
    );
}
