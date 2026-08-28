/**
 * One career-path prediction: rank, role, and a confidence bar.
 *
 * UNIT: `career_prediction_agent._compute_confidence` returns a fraction in
 * 0.0–1.0. The bar width and the label are percentages, so the conversion
 * happens here, at the render boundary, and never in the backend — which is why
 * the unit is named in this file and not left to be rediscovered. Before this
 * was fixed, a confidence of 0.62 rendered as a 1% bar labelled "1%".
 *
 * A prediction that carries no confidence gets no bar and an em dash, not a
 * placeholder number.
 *
 * @module components/CareerPredictionRow
 */

/**
 * @param {object|string} prediction A prediction object, or a bare role string.
 * @returns {number|null} Confidence as a percentage, or null when the
 *   prediction carries none. Never a default.
 */
export function confidencePercent(prediction) {
    if (typeof prediction === 'string' || prediction?.confidence == null) return null;
    const fraction = Number(prediction.confidence);
    if (!Number.isFinite(fraction)) return null;
    return fraction * 100;
}

/** @param {object|string} prediction @returns {string|undefined} */
export function predictionRole(prediction) {
    return typeof prediction === 'string' ? prediction : prediction?.role || prediction?.title;
}

export default function CareerPredictionRow({ prediction, rank }) {
    const role = predictionRole(prediction);
    const pct = confidencePercent(prediction);

    return (
        <div className="flex items-center gap-4">
            <div className="w-8 h-8 rounded-lg bg-primary-500/10 flex items-center justify-center text-sm font-mono font-bold text-primary-400">
                #{rank}
            </div>
            <div className="flex-1">
                <p className="text-sm font-medium mb-1">{role}</p>
                {pct != null && (
                    <div className="w-full h-2 bg-dark-800 rounded-full overflow-hidden">
                        <div
                            className="h-full rounded-full bg-primary-500 transition-all duration-700"
                            style={{ width: `${pct}%` }}
                            data-testid="confidence-bar"
                        />
                    </div>
                )}
            </div>
            <span className="text-sm font-mono text-primary-400">
                {pct == null ? '—' : `${Math.round(pct)}%`}
            </span>
        </div>
    );
}
