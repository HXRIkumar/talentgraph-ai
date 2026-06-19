/**
 * EmptyState — shared empty/zero-data panel (enterprise component kit).
 * Honest, calm zero-states instead of blank screens or fabricated content.
 * @module components/ui/EmptyState
 */
export default function EmptyState({ icon: Icon, title, message, action, className = '' }) {
    return (
        <div className={`glass-card p-10 flex flex-col items-center text-center text-dark-400 ${className}`}>
            {Icon && <Icon className="w-10 h-10 mb-3 opacity-50" />}
            {title && <p className="text-dark-200 font-medium">{title}</p>}
            {message && <p className="text-sm mt-1 max-w-md">{message}</p>}
            {action && <div className="mt-4">{action}</div>}
        </div>
    );
}
