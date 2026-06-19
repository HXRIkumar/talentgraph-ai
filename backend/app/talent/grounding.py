"""talent/grounding.py — honesty gate for the analyze pipeline.

The #1 v2 fix: NOTHING the app shows may be fabricated. A blank or non-résumé
upload must yield an honest "insufficient content" state — zero skills, no
scores, no trajectory — instead of inventing output.

Two defenses:
  1. `assess_content(text)` — classifies the extracted text as a usable résumé
     ("ok") or "insufficient" (empty/near-empty, or prose with no résumé
     structure). When insufficient the pipeline emits the honest empty state.
  2. `clean_skills(found)` — drops false-positive matches: ambiguous single/
     short tokens ("C", "R", "Go", "less", "excel") that aren't corroborated by
     any distinctive skill, and a standalone "Apache" when "Apache X" is present.
"""

from __future__ import annotations

import re

MIN_WORDS = 15  # below this, there isn't enough text to analyze honestly

STATUS_OK = "ok"
STATUS_INSUFFICIENT = "insufficient_content"

# Short / common-word skill names that frequently false-match in ordinary prose.
# They only count when at least one distinctive skill corroborates the document.
AMBIGUOUS_SKILLS = {"c", "r", "go", "d", "less", "excel", "gin", "lean", "apache"}

# Matches a résumé section header at the START of a line — both the standalone
# form ("SKILLS") and the inline-label form ("Skills: Python, SQL"). Ordinary
# prose rarely begins a line with one of these words.
_SECTION_HEADER = re.compile(
    r"(?im)^\s*(summary|objective|profile|experience|work\s+experience|work\s+history|"
    r"employment|education|skills|technical\s+skills|core\s+competencies|projects|"
    r"certifications?|publications|achievements)\b"
)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_YEAR = re.compile(r"\b(19|20)\d{2}\b")
_PHONE = re.compile(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b")


def resume_signals(text: str) -> dict[str, bool]:
    """Structural signals that distinguish a résumé from arbitrary prose."""
    return {
        "section_header": bool(_SECTION_HEADER.search(text)),
        "email": bool(_EMAIL.search(text)),
        "year": bool(_YEAR.search(text)),
        "phone": bool(_PHONE.search(text)),
    }


def assess_content(text: str) -> dict:
    """Classify extracted text. Returns {status, reason, word_count, signals}."""
    text = text or ""
    word_count = len(text.split())
    signals = resume_signals(text)
    signal_count = sum(signals.values())

    if word_count < MIN_WORDS:
        reason = (
            "No readable text found in the file."
            if word_count == 0
            else f"Only {word_count} words of text — too little to analyze."
        )
        status = STATUS_INSUFFICIENT
    elif signal_count == 0:
        reason = (
            "This doesn't look like a résumé — no sections (Experience, Education, "
            "Skills), dates, or contact details were found."
        )
        status = STATUS_INSUFFICIENT
    else:
        reason = "Résumé content detected."
        status = STATUS_OK

    return {
        "status": status,
        "reason": reason,
        "word_count": word_count,
        "signals": signals,
    }


def clean_skills(found) -> list[str]:
    """Remove false-positive skill matches. Returns a sorted canonical list."""
    found = set(found)

    # "Apache" alone is a false positive when it's really "Apache Kafka/Airflow/…"
    if "Apache" in found and any(s != "Apache" and s.startswith("Apache ") for s in found):
        found.discard("Apache")

    # Ambiguous short/common-word skills only count if a distinctive skill exists.
    distinctive = {s for s in found if s.lower() not in AMBIGUOUS_SKILLS}
    if not distinctive:
        found = {s for s in found if s.lower() not in AMBIGUOUS_SKILLS}

    return sorted(found)
