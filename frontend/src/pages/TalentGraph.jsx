/**
 * TalentGraph — interactive embedding-based skill graph.
 *
 * Nodes are skills coloured by status (present = teal, adjacent = orange,
 * missing-for-target = slate); edges are real MiniLM cosine similarities.
 * Clicking a node opens the grounded "why it's adjacent" panel (WhyPanel).
 *
 * Layout is a deterministic concentric layout (present in the centre ring,
 * adjacent around it) — see DECISIONS.md for why we skipped d3-force/elkjs.
 *
 * @module pages/TalentGraph
 */
import { useCallback, useEffect, useMemo, useState } from 'react';
import ReactFlow, { Background, Controls } from 'reactflow';
import 'reactflow/dist/style.css';
import toast from 'react-hot-toast';
import { Network, X, Loader2 } from 'lucide-react';

import { getSkillGraph, getAdjacency } from '../api/talent';
import { useLatestSkills } from '../hooks/useLatestSkills';
import SkillInput from '../components/SkillInput';
import WhyPanel from '../components/WhyPanel';

const STATUS_COLOR = {
    present: { bg: '#0F6E56', border: '#1D9E75', color: '#E1F5EE' },   // teal
    adjacent: { bg: '#9C5212', border: '#E67E22', color: '#FDEBD0' },  // orange
    missing: { bg: '#3B4654', border: '#566573', color: '#D5DBDB' },   // slate
};

const CENTER = { x: 460, y: 320 };
const RING = { present: 150, adjacent: 320, missing: 430 };

function layout(nodes) {
    const groups = { present: [], adjacent: [], missing: [] };
    nodes.forEach((n) => (groups[n.status] || groups.adjacent).push(n));
    const out = [];
    Object.entries(groups).forEach(([status, list]) => {
        const r = RING[status];
        list.forEach((n, i) => {
            const angle = (2 * Math.PI * i) / Math.max(list.length, 1);
            const c = STATUS_COLOR[status] || STATUS_COLOR.adjacent;
            out.push({
                id: n.id,
                position: { x: CENTER.x + r * Math.cos(angle), y: CENTER.y + r * Math.sin(angle) },
                data: { label: n.label },
                style: {
                    background: c.bg, color: c.color, border: `2px solid ${c.border}`,
                    borderRadius: 10, fontSize: 11, padding: '6px 10px', width: 'auto',
                },
            });
        });
    });
    return out;
}

export default function TalentGraph() {
    const { skills: initialSkills, isDemo } = useLatestSkills();
    const [skills, setSkills] = useState(initialSkills);
    const [graph, setGraph] = useState({ nodes: [], edges: [], provenance: '' });
    const [explainMap, setExplainMap] = useState({});
    const [selected, setSelected] = useState(null);
    const [loading, setLoading] = useState(false);

    useEffect(() => { setSkills(initialSkills); }, [initialSkills.join(',')]); // eslint-disable-line

    const load = useCallback(async (sk) => {
        if (!sk?.length) return;
        setLoading(true);
        try {
            const [g, adj] = await Promise.all([getSkillGraph(sk, null, 18), getAdjacency(sk, 18)]);
            setGraph(g.data);
            const map = {};
            adj.data.forEach((a) => { map[a.skill] = a.explainability; });
            // present skills get a simple grounded "present" payload
            (g.data.nodes || []).filter((n) => n.status === 'present').forEach((n) => {
                map[n.id] = {
                    value: 1, label: `${n.id} — in your profile`, confidence: 'high',
                    rationale: `${n.id} is part of your current skill profile.`,
                    method: 'direct match against your skill set',
                    data_provenance: 'your résumé / entered skills',
                    contributors: [{ factor: n.id, direction: 'positive', weight: 1, evidence: 'present in your profile' }],
                };
            });
            setExplainMap(map);
            setSelected(null);
        } catch (e) {
            toast.error(e.message || 'Failed to load skill graph');
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => { load(skills); }, [skills, load]);

    const rfNodes = useMemo(() => layout(graph.nodes || []), [graph.nodes]);
    const rfEdges = useMemo(
        () => (graph.edges || []).map((e, i) => ({
            id: `e${i}`, source: e.source, target: e.target,
            style: { stroke: '#334155', strokeWidth: Math.max(1, (e.similarity || 0.4) * 3) },
        })),
        [graph.edges],
    );

    const onNodeClick = useCallback((_e, node) => {
        setSelected({ skill: node.id, explainability: explainMap[node.id] });
    }, [explainMap]);

    const counts = useMemo(() => {
        const c = { present: 0, adjacent: 0, missing: 0 };
        (graph.nodes || []).forEach((n) => { c[n.status] = (c[n.status] || 0) + 1; });
        return c;
    }, [graph.nodes]);

    return (
        <div className="space-y-6 animate-fade-in">
            <div className="flex items-center gap-3">
                <Network className="w-6 h-6 text-primary-400" />
                <div>
                    <h1 className="text-2xl font-bold font-display">Talent Graph</h1>
                    <p className="text-dark-400 text-sm">
                        Your skills, the skills adjacent to them, and the grounded “why” behind each.
                    </p>
                </div>
            </div>

            <SkillInput skills={skills} onApply={setSkills} isDemo={isDemo} />

            {/* Legend */}
            <div className="flex flex-wrap gap-4 text-xs">
                <Legend color="#1D9E75" label={`Present (${counts.present})`} />
                <Legend color="#E67E22" label={`Adjacent — well-positioned to learn (${counts.adjacent})`} />
                <Legend color="#566573" label="Missing for target" />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                {/* Graph */}
                <div className="lg:col-span-2 glass-card relative" style={{ height: 560 }}>
                    {loading && (
                        <div className="absolute inset-0 z-10 flex items-center justify-center bg-dark-900/40">
                            <Loader2 className="w-8 h-8 text-primary-400 animate-spin" />
                        </div>
                    )}
                    <ReactFlow
                        nodes={rfNodes}
                        edges={rfEdges}
                        onNodeClick={onNodeClick}
                        fitView
                        proOptions={{ hideAttribution: true }}
                    >
                        <Background color="#334155" gap={20} />
                        <Controls showInteractive={false} />
                    </ReactFlow>
                </div>

                {/* Why panel */}
                <div className="glass-card p-5">
                    {selected ? (
                        <>
                            <div className="flex items-center justify-between mb-3">
                                <span className="text-xs uppercase tracking-wide text-dark-400">Why this skill</span>
                                <button onClick={() => setSelected(null)} className="text-dark-400 hover:text-dark-200">
                                    <X className="w-4 h-4" />
                                </button>
                            </div>
                            {selected.explainability ? (
                                <WhyPanel explainability={selected.explainability} />
                            ) : (
                                <p className="text-sm text-dark-400">{selected.skill}: no decomposition available.</p>
                            )}
                        </>
                    ) : (
                        <div className="h-full flex flex-col items-center justify-center text-center text-dark-400 py-10">
                            <Network className="w-10 h-10 mb-3 opacity-50" />
                            <p className="text-sm">Click any node to see the grounded explanation for why it’s adjacent to your skills.</p>
                        </div>
                    )}
                    {graph.provenance && (
                        <p className="text-[11px] text-dark-500 mt-4 pt-3 border-t border-dark-700">{graph.provenance}</p>
                    )}
                </div>
            </div>
        </div>
    );
}

function Legend({ color, label }) {
    return (
        <span className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full" style={{ background: color }} />
            <span className="text-dark-300">{label}</span>
        </span>
    );
}
