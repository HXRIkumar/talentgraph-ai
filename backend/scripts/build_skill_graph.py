"""build_skill_graph.py — offline skill-embedding + skill-graph builder.

Reads the curated ontology (skills.json), embeds every skill's
`name + short_description` with the free, local `all-MiniLM-L6-v2`
sentence-transformer, and builds an interpretable similarity graph:
for each skill keep its top-k nearest neighbours above a cosine threshold.

Outputs (written next to skills.json, committed for reproducible tests):
  - skills_embeddings.npy   float32 matrix, row i = embedding of skills_index[i]
  - skills_index.json       {"names": [...], "model": ..., "dim": ...}
  - skill_graph.json        {"neighbors": {name: [[neighbor, sim], ...]}, "edges": [...]}

Everything here is HONEST: embeddings are real MiniLM vectors; similarities are
real cosine similarities; the graph is a literal top-k of those similarities.
No proprietary data, no trained black box.

Usage:
    python scripts/build_skill_graph.py            # default k=8, threshold=0.35
    K=10 THRESHOLD=0.30 python scripts/build_skill_graph.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ONTOLOGY_DIR = Path(__file__).resolve().parent.parent / "app" / "talent" / "ontology"
SKILLS_JSON = ONTOLOGY_DIR / "skills.json"
EMB_NPY = ONTOLOGY_DIR / "skills_embeddings.npy"
INDEX_JSON = ONTOLOGY_DIR / "skills_index.json"
GRAPH_JSON = ONTOLOGY_DIR / "skill_graph.json"

MODEL_NAME = "all-MiniLM-L6-v2"
DEFAULT_K = int(os.environ.get("K", "8"))
DEFAULT_THRESHOLD = float(os.environ.get("THRESHOLD", "0.35"))


def _embed_text(skill: dict) -> str:
    """Text that gets embedded for a skill — name carries the most signal,
    description disambiguates, category nudges clustering."""
    aliases = ", ".join(skill.get("aliases", []) or [])
    alias_part = f" (also: {aliases})" if aliases else ""
    return (
        f"{skill['name']}{alias_part}. "
        f"{skill.get('category', '')}. "
        f"{skill.get('short_description', '')}"
    ).strip()


def build(k: int = DEFAULT_K, threshold: float = DEFAULT_THRESHOLD) -> dict:
    import numpy as np

    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:  # pragma: no cover - environment guard
        print(
            "ERROR: sentence-transformers not installed. "
            "Run `pip install -r requirements.txt` in the backend venv.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    if not SKILLS_JSON.exists():
        print(f"ERROR: {SKILLS_JSON} not found. Author the ontology first.", file=sys.stderr)
        raise SystemExit(1)

    data = json.loads(SKILLS_JSON.read_text())
    skills = data["skills"]
    names = [s["name"] for s in skills]
    categories = {s["name"]: s.get("category", "") for s in skills}
    texts = [_embed_text(s) for s in skills]

    print(f"Loading model '{MODEL_NAME}' (downloads ~90MB on first run)…")
    model = SentenceTransformer(MODEL_NAME)
    print(f"Embedding {len(texts)} skills…")
    emb = model.encode(
        texts, batch_size=64, show_progress_bar=False, normalize_embeddings=True
    ).astype("float32")

    # Cosine similarity = dot product of L2-normalised vectors.
    sims = emb @ emb.T
    np.fill_diagonal(sims, -1.0)  # never neighbour with self

    neighbors: dict[str, list] = {}
    edges: list[dict] = []
    for i, name in enumerate(names):
        order = np.argsort(-sims[i])[:k]
        nbrs = []
        for j in order:
            sim = float(sims[i, j])
            if sim < threshold:
                continue
            nbr = names[j]
            nbrs.append([nbr, round(sim, 4)])
            # Edges are undirected conceptually; emit src<dst once to dedupe.
            if name < nbr:
                edges.append({
                    "src": name,
                    "dst": nbr,
                    "similarity": round(sim, 4),
                    "edge_type": (
                        "same_category"
                        if categories.get(name) == categories.get(nbr)
                        else "cross_category"
                    ),
                })
        neighbors[name] = nbrs

    # Persist artifacts.
    np.save(EMB_NPY, emb)
    INDEX_JSON.write_text(json.dumps(
        {"names": names, "model": MODEL_NAME, "dim": int(emb.shape[1])}, indent=2
    ))
    GRAPH_JSON.write_text(json.dumps({
        "model": MODEL_NAME,
        "k": k,
        "threshold": threshold,
        "provenance": data.get("provenance", ""),
        "neighbors": neighbors,
        "edges": edges,
    }, indent=2))

    avg_deg = sum(len(v) for v in neighbors.values()) / max(len(neighbors), 1)
    report = {
        "skills": len(names),
        "edges": len(edges),
        "avg_degree": round(avg_deg, 2),
        "k": k,
        "threshold": threshold,
    }
    print("Built skill graph:", json.dumps(report))

    # Sanity peek — should look sensible.
    for probe in ("Docker", "Python", "Machine Learning"):
        if probe in neighbors:
            top = [n for n, _ in neighbors[probe][:5]]
            print(f"  {probe} -> {top}")
    return report


if __name__ == "__main__":
    build()
