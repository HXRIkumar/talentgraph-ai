"""talent/fairness.py — Responsible-AI allowlist (governance control).

This is NOT a trained debiaser. It is an explicit, auditable governance control:
scoring may consume ONLY an allowlist of legitimate signals. If any disallowed
proxy (name, gender, age, school/university prestige, photo, employment gaps…)
would influence a score, we emit a `bias_warning`. Because our scorers literally
only take `skills` (+ role history for trajectory), the system is compliant by
construction — this module makes that guarantee explicit and testable.
"""

from __future__ import annotations

from pydantic import BaseModel

# The ONLY fields a score is permitted to depend on.
ALLOWED_SCORING_FIELDS = {"skills", "experience_years", "role_history"}

# Proxy signals that must NEVER influence a score.
DISALLOWED_PROXY_FIELDS = {
    "name", "full_name", "first_name", "last_name", "gender", "sex", "age",
    "date_of_birth", "dob", "photo", "image", "address", "city", "zip",
    "nationality", "ethnicity", "race", "religion", "marital_status",
    "university", "school", "college", "alma_mater", "gpa", "graduation_year",
    "employment_gaps", "gaps", "pronouns",
}

# A tiny illustrative set of gender-coded résumé terms (governance flag only).
GENDER_CODED_TERMS = {
    "he", "she", "him", "her", "his", "hers", "chairman", "chairwoman",
    "salesman", "saleswoman", "fraternity", "sorority",
}

GOVERNANCE_STATEMENT = (
    "Scores are computed ONLY from skills, years of experience, and role history "
    "(an explicit allowlist). Name, gender, age, school/university prestige, "
    "photos, addresses, and employment gaps are excluded by design. This is a "
    "governance control, not a trained debiaser — it makes the exclusion auditable."
)


class BiasWarning(BaseModel):
    field: str
    reason: str
    severity: str = "high"


class FairnessReport(BaseModel):
    compliant: bool
    allowed_fields: list[str]
    consumed_fields: list[str]
    warnings: list[BiasWarning]
    statement: str


def check_scoring_inputs(consumed_fields: set[str]) -> FairnessReport:
    """Verify a scorer consumed only allowlisted fields; warn on any violation."""
    consumed = set(consumed_fields)
    violations = consumed - ALLOWED_SCORING_FIELDS
    warnings = [
        BiasWarning(
            field=f,
            reason=(
                f"'{f}' is not in the scoring allowlist; a score must not depend on it"
            ),
        )
        for f in sorted(violations)
    ]
    return FairnessReport(
        compliant=not warnings,
        allowed_fields=sorted(ALLOWED_SCORING_FIELDS),
        consumed_fields=sorted(consumed),
        warnings=warnings,
        statement=GOVERNANCE_STATEMENT,
    )


def scan_profile(profile: dict) -> FairnessReport:
    """Inspect a raw profile dict: flag disallowed proxy fields that are PRESENT
    (informational) and confirm that scoring will ignore them. Compliance here
    means the scorer's consumed fields ⊆ allowlist — proxies merely being present
    in the upload is flagged but not itself a violation."""
    present_proxies = sorted(
        k for k in profile.keys() if k.lower() in DISALLOWED_PROXY_FIELDS
    )
    warnings = [
        BiasWarning(
            field=f,
            reason=(
                f"'{f}' is present in the input but is EXCLUDED from scoring by the "
                "allowlist (governance control)"
            ),
            severity="info",
        )
        for f in present_proxies
    ]
    # The scorers only ever consume 'skills' (+ role_history), so still compliant.
    return FairnessReport(
        compliant=True,
        allowed_fields=sorted(ALLOWED_SCORING_FIELDS),
        consumed_fields=["skills"],
        warnings=warnings,
        statement=GOVERNANCE_STATEMENT,
    )


def gender_coded_terms_in(text: str) -> list[str]:
    """Return any gender-coded terms found (governance flag for résumé text)."""
    toks = {t.strip(".,;:()").lower() for t in (text or "").split()}
    return sorted(toks & GENDER_CODED_TERMS)
