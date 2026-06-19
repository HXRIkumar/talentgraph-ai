/**
 * Layout — authenticated app shell: persistent Sidebar + animated content area.
 * Page content fades/rises in on each route change (framer-motion).
 * @module components/Layout/Layout
 */
import { useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import Sidebar from './Sidebar';

export default function Layout({ children }) {
    const location = useLocation();
    return (
        <div className="flex min-h-screen bg-dark-950 text-dark-100">
            <Sidebar />
            <main className="flex-1 overflow-x-hidden">
                <motion.div
                    key={location.pathname}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.25, ease: 'easeOut' }}
                    className="max-w-7xl mx-auto px-6 py-6"
                >
                    {children}
                </motion.div>
            </main>
        </div>
    );
}
