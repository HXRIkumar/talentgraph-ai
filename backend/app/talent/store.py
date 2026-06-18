"""talent/store.py — cached loaders for the ontology + skill graph.

Runtime reads the *precomputed* artifacts (JSON + .npy). It needs only
`numpy` — NOT torch / sentence-transformers — so the API and the test suite
run light. The heavy embedding model is loaded lazily and ONLY when we must
map a résumé skill string that isn't already a known ontology name/alias.

All data here is the curated, illustrative ontology (see provenance fields).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Optional

ONTOLOGY_DIR = Path(__file__).resolve().parent / "ontology"
SKILLS_JSON = ONTOLOGY_DIR / "skills.json"
ROLES_JSON = ONTOLOGY_DIR / "roles.json"
GRAPH_JSON = ONTOLOGY_DIR / "skill_graph.json"
INDEX_JSON = ONTOLOGY_DIR / "skills_index.json"
EMB_NPY = ONTOLOGY_DIR / "skills_embeddings.npy"

MODEL_NAME = "all-MiniLM-L6-v2"


# ─── Raw file loaders (cached) ────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _skills_doc() -> dict:
    return json.loads(SKILLS_JSON.read_text())


@lru_cache(maxsize=1)
def _roles_doc() -> dict:
    return json.loads(ROLES_JSON.read_text())


@lru_cache(maxsize=1)
def _graph_doc() -> dict:
    if not GRAPH_JSON.exists():
        raise FileNotFoundError(
            f"{GRAPH_JSON} missing — run `python scripts/build_skill_graph.py` "
            "(or `make seed`) to build the skill graph."
        )
    return json.loads(GRAPH_JSON.read_text())


# ─── Public accessors ─────────────────────────────────────────────────────────

def get_skills() -> list[dict]:
    return _skills_doc()["skills"]


def get_roles() -> list[dict]:
    return _roles_doc()["roles"]


def skills_provenance() -> str:
    return _skills_doc().get("provenance", "")


def roles_provenance() -> str:
    return _roles_doc().get("provenance", "")


def graph_provenance() -> str:
    return _graph_doc().get("provenance", "")


@lru_cache(maxsize=1)
def _name_lookup() -> dict[str, str]:
    """Lowercased name/alias -> canonical skill name."""
    lut: dict[str, str] = {}
    for s in get_skills():
        canonical = s["name"]
        lut[canonical.lower()] = canonical
        for alias in s.get("aliases", []) or []:
            lut.setdefault(alias.lower(), canonical)
    return lut


@lru_cache(maxsize=1)
def _category_map() -> dict[str, str]:
    return {s["name"]: s.get("category", "") for s in get_skills()}


def category_of(name: str) -> str:
    return _category_map().get(name, "")


def neighbors(name: str) -> list[tuple[str, float]]:
    """Top-k graph neighbours of a canonical skill name: [(neighbor, sim), ...]."""
    raw = _graph_doc().get("neighbors", {}).get(name, [])
    return [(n, float(s)) for n, s in raw]


def graph_meta() -> dict:
    g = _graph_doc()
    return {"k": g.get("k"), "threshold": g.get("threshold"), "model": g.get("model")}


def resolve_skill(raw: str) -> Optional[str]:
    """Map a raw résumé skill string to a canonical ontology name via exact /
    alias / case-insensitive match. Returns None if no clean match (caller may
    fall back to embedding-based resolution). Deterministic, no model needed."""
    if not raw:
        return None
    key = raw.strip().lower()
    lut = _name_lookup()
    if key in lut:
        return lut[key]
    # light normalisation: collapse separators
    compact = key.replace(".", "").replace("-", " ").replace("_", " ")
    compact = " ".join(compact.split())
    for k, v in lut.items():
        kc = k.replace(".", "").replace("-", " ").replace("_", " ")
        kc = " ".join(kc.split())
        if kc == compact:
            return v
    return None


def resolve_skills(raws: list[str]) -> tuple[list[str], list[str]]:
    """Resolve many raw skills. Returns (canonical_matched, unmatched_raw)."""
    matched, unmatched = [], []
    seen = set()
    for r in raws:
        c = resolve_skill(r)
        if c and c not in seen:
            matched.append(c)
            seen.add(c)
        elif not c:
            unmatched.append(r)
    return matched, unmatched


# ─── Lazy embeddings (only when truly needed) ────────────────────────────────

@lru_cache(maxsize=1)
def _embeddings():
    import numpy as np  # local import keeps module import cheap
    return np.load(EMB_NPY)


@lru_cache(maxsize=1)
def _row_index() -> dict[str, int]:
    names = json.loads(INDEX_JSON.read_text())["names"]
    return {n: i for i, n in enumerate(names)}


def embedding_for(name: str):
    """Return the precomputed embedding row for a canonical skill, or None."""
    idx = _row_index().get(name)
    if idx is None:
        return None
    return _embeddings()[idx]


@lru_cache(maxsize=1)
def _model():  # pragma: no cover - heavy, exercised only when embedding novel text
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME)


def resolve_skill_by_embedding(raw: str, min_sim: float = 0.55) -> Optional[str]:
    """Last-resort fuzzy match of a novel skill string to the nearest ontology
    skill via embeddings. Requires sentence-transformers + torch; returns None
    if unavailable or no match clears `min_sim`. Used sparingly at runtime."""
    try:
        import numpy as np
        vec = _model().encode([raw], normalize_embeddings=True)[0]
    except Exception:
        return None
    emb = _embeddings()
    sims = emb @ vec
    best = int(np.argmax(sims))
    if float(sims[best]) < min_sim:
        return None
    names = json.loads(INDEX_JSON.read_text())["names"]
    return names[best]
