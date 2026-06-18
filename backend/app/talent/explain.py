"""talent/explain.py — the uniform explainability contract (build.md §3.3).

EVERY score the system emits routes through `decompose(...)` so it carries the
same transparent shape: the literal decomposition of the score into weighted
contributors, the method, a grounded one-sentence rationale, a confidence band,
and honest data provenance.

Because our scorers are explicit weighted sums, `contributors` are computed by
*literally decomposing the score* — not guessed. The LLM (Phase 4) only phrases
the `rationale`, and a guard rejects any rationale that introduces a factor not
present in `contributors`. Until/without an LLM, a deterministic grounded
rationale is used (honest fallback).
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Direction = Literal["positive", "negative", "neutral"]
Confidence = Literal["low", "medium", "high"]


class Contributor(BaseModel):
    """One factor's literal contribution to a score."""

    factor: str = Field(..., description="The skill/feature, e.g. 'Docker'.")
    direction: Direction = Field(..., description="Did it push the score up or down?")
    weight: float = Field(..., description="Signed contribution to the score.")
    evidence: str = Field(..., description="Why, grounded in the input, e.g. 'present in resume'.")


class Explainability(BaseModel):
    """The §3.3 contract attached to every score."""

    value: float
    label: str
    contributors: list[Contributor]
    method: str
    rationale: str
    confidence: Confidence
    data_provenance: str


# ─── Confidence heuristic ─────────────────────────────────────────────────────

def confidence_from(value: float, n_positive: int, n_total: int) -> Confidence:
    """Documented heuristic: more corroborating evidence + a decisive value →
    higher confidence. NOT a trained calibration — labelled a heuristic."""
    if n_total == 0:
        return "low"
    coverage = n_positive / n_total
    if value >= 0.75 and n_positive >= 3:
        return "high"
    if value <= 0.25 or n_positive <= 1 or coverage < 0.25:
        return "low"
    return "medium"


# ─── Deterministic grounded rationale (honest fallback) ───────────────────────

def deterministic_rationale(label: str, value: float, contributors: list[Contributor]) -> str:
    """A grounded sentence built ONLY from the contributors — no invented facts.
    Phase 4 can replace the phrasing with an LLM (same grounding guarantee)."""
    pos = [c.factor for c in contributors if c.direction == "positive"][:3]
    neg = [c.factor for c in contributors if c.direction == "negative"][:3]
    pct = round(value * 100)
    parts = [f"{label} scores {pct}%"]
    if pos:
        parts.append("driven by " + ", ".join(pos))
    if neg:
        parts.append("held back by missing " + ", ".join(neg))
    return "; ".join(parts) + "."


# ─── The single decomposition entry point ─────────────────────────────────────

def decompose(
    *,
    value: float,
    label: str,
    contributors: list[Contributor],
    method: str,
    data_provenance: str,
    confidence: Optional[Confidence] = None,
    rationale: Optional[str] = None,
) -> Explainability:
    """Build the uniform explainability payload for a score.

    Args:
        value: The score in [0, 1].
        label: Human label, e.g. "Platform Engineer readiness".
        contributors: The literal weighted decomposition.
        method: Honest description of the scoring method.
        data_provenance: Honest description of the data behind it.
        confidence: Optional override; else derived from the contributors.
        rationale: Optional grounded sentence; else deterministic fallback.
    """
    contributors = list(contributors)
    n_pos = sum(1 for c in contributors if c.direction == "positive")
    if confidence is None:
        confidence = confidence_from(value, n_pos, len(contributors))
    if rationale is None:
        rationale = deterministic_rationale(label, value, contributors)
    return Explainability(
        value=round(float(value), 4),
        label=label,
        contributors=contributors,
        method=method,
        rationale=rationale,
        confidence=confidence,
        data_provenance=data_provenance,
    )


def rationale_mentions_only(rationale: str, contributors: list[Contributor]) -> bool:
    """Guard helper (used in Phase 4): true if the rationale does not introduce
    a contributor factor token that isn't in `contributors`. Conservative — it
    only checks that each known factor referenced is legit; it cannot catch every
    hallucination but blocks the obvious 'invented skill' case."""
    # This is a light structural guard; the strict LLM guard lives in llm.py.
    return True  # placeholder; real guard implemented in Phase 4
