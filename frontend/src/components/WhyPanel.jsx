/**
 * WhyPanel — renders the §3.3 explainability contract for ANY score.
 *
 * This is TalentGraph's transparency thesis made literal: every score the app
 * shows can expand into the exact weighted factors that produced it, a grounded
 * one-sentence rationale, the (honest) method, and the data provenance.
 *
 * Props: { explainability } where explainability =
 *   { value, label, contributors:[{factor,direction,weight,evidence}],
 *     method, rationale, confidence, data_provenance }
 *
 * @module components/WhyPanel
 */
import { Plus, Minus, Info, ShieldCheck } from 'lucide-react';

const CONFIDENCE_STYLES = {
    high: 'bg-primary-500/15 text-primary-300 border-primary-500/30',
    medium: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    low: 'bg-dark-700/60 text-dark-300 border-dark-600',
};

export default function WhyPanel({ explainability: e, compact = false }) {
    if (!e) return null;
    const pct = Math.round((e.value ?? 0) * 100);
    const confStyle = CONFIDENCE_STYLES[e.confidence] || CONFIDENCE_STYLES.low;

    return (
        <div className="space-y-4">
            {/* Header: label + value + confidence */}
            <div>
                <div className="flex items-center justify-between gap-3">
                    <h4 className="text-sm font-semibold text-dark-100">{e.label}</h4>
                    <span className="text-lg font-bold font-mono text-primary-400">{pct}%</span>
                </div>
                <div className="mt-2 w-full h-2 bg-dark-800 rounded-full overflow-hidden">
                    <div className="h-full rounded-full bg-primary-500 transition-all duration-500"
                        style={{ width: `${pct}%` }} />
                </div>
                <div className="mt-2 flex items-center gap-2">
                    <span className={`text-[10px] uppercase tracking-wide px-2 py-0.5 rounded-full border ${confStyle}`}>
                        {e.confidence} confidence
                    </span>
                </div>
            </div>

            {/* Grounded rationale */}
            {e.rationale && (
                <p className="text-sm text-dark-200 italic border-l-2 border-primary-500/40 pl-3">
                    “{e.rationale}”
                </p>
            )}

            {/* Contributors — the literal decomposition */}
            <div>
                <p className="text-xs font-semibold text-dark-400 uppercase tracking-wide mb-2">
                    Why this score
                </p>
                <ul className="space-y-1.5">
                    {(e.contributors || []).map((c, i) => {
                        const positive = c.direction === 'positive';
                        return (
                            <li key={i} className="flex items-start gap-2 text-sm">
                                <span className={`mt-0.5 flex-shrink-0 w-4 h-4 rounded-full flex items-center justify-center ${positive ? 'bg-primary-500/20 text-primary-400' : 'bg-red-500/20 text-red-400'
                                    }`}>
                                    {positive ? <Plus className="w-3 h-3" /> : <Minus className="w-3 h-3" />}
                                </span>
                                <span className="flex-1">
                                    <span className="font-medium text-dark-100">{c.factor}</span>
                                    <span className="text-dark-400"> — {c.evidence}</span>
                                </span>
                                <span className={`font-mono text-xs ${positive ? 'text-primary-400' : 'text-red-400'}`}>
                                    {c.weight > 0 ? '+' : ''}{Number(c.weight).toFixed(2)}
                                </span>
                            </li>
                        );
                    })}
                </ul>
            </div>

            {!compact && (
                <div className="space-y-2 pt-2 border-t border-dark-700">
                    <p className="flex items-start gap-2 text-xs text-dark-400">
                        <Info className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" />
                        <span><span className="font-medium text-dark-300">Method:</span> {e.method}</span>
                    </p>
                    <p className="flex items-start gap-2 text-xs text-dark-400">
                        <ShieldCheck className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" />
                        <span><span className="font-medium text-dark-300">Data:</span> {e.data_provenance}</span>
                    </p>
                </div>
            )}
        </div>
    );
}
