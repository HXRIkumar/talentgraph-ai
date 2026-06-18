/**
 * SkillInput — edit the skill set the talent views run against (chips + a
 * comma-separated editor). Lets the demo work even without an uploaded résumé.
 * @module components/SkillInput
 */
import { useState } from 'react';
import { Search } from 'lucide-react';

export default function SkillInput({ skills, onApply, isDemo }) {
    const [text, setText] = useState(skills.join(', '));

    const apply = () => {
        const parsed = text.split(',').map((s) => s.trim()).filter(Boolean);
        onApply(parsed);
    };

    return (
        <div className="glass-card p-4">
            <div className="flex items-center gap-2 mb-2">
                <Search className="w-4 h-4 text-primary-400" />
                <span className="text-sm font-medium">Skill set</span>
                {isDemo && (
                    <span className="text-[10px] uppercase tracking-wide px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
                        demo skills — upload a résumé to use yours
                    </span>
                )}
            </div>
            <div className="flex gap-2">
                <input
                    value={text}
                    onChange={(e) => setText(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && apply()}
                    placeholder="Python, FastAPI, Docker, …"
                    className="flex-1 bg-dark-800 border border-dark-600 rounded-lg px-3 py-2 text-sm focus:border-primary-500 outline-none"
                />
                <button
                    onClick={apply}
                    className="px-4 py-2 rounded-lg bg-primary-600 hover:bg-primary-500 text-white text-sm font-medium transition-colors"
                >
                    Apply
                </button>
            </div>
            <div className="flex flex-wrap gap-1.5 mt-3">
                {skills.map((s) => (
                    <span key={s} className="text-xs px-2 py-1 rounded-full bg-primary-500/10 text-primary-300 border border-primary-500/20">
                        {s}
                    </span>
                ))}
            </div>
        </div>
    );
}
