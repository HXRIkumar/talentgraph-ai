"""talent/learning.py — learning recommendations to close skill gaps.

Maps target skills (a role's missing core skills + high-value adjacent skills)
to concrete next steps: a course, a project, and a certification idea per skill.

HONESTY: these are ILLUSTRATIVE learning paths generated from templates, not a
real/affiliate course catalog. Each recommendation is labelled as such.
"""

from __future__ import annotations

from app.talent import store


def _resources_for(skill: str) -> list[dict]:
    cat = store.category_of(skill) or "the field"
    return [
        {
            "type": "course",
            "title": f"Hands-on {skill} for practitioners",
            "provider": "illustrative",
        },
        {
            "type": "project",
            "title": f"Build a small real project that exercises {skill}",
            "provider": "self-directed",
        },
        {
            "type": "certification",
            "title": f"A recognised {skill} / {cat} credential (where one exists)",
            "provider": "illustrative",
        },
    ]


def learning_recommendations(
    missing_skills: list[str],
    adjacent_skills: list[str] | None = None,
    top_n: int = 8,
) -> list[dict]:
    """Ordered, de-duplicated learning targets: missing role skills first
    (highest leverage for a role move), then strong adjacent skills."""
    ordered: list[str] = []
    seen: set[str] = set()
    for skill in list(missing_skills) + list(adjacent_skills or []):
        if skill and skill not in seen:
            ordered.append(skill)
            seen.add(skill)

    recs = []
    for skill in ordered[:top_n]:
        recs.append({
            "skill": skill,
            "category": store.category_of(skill),
            "resources": _resources_for(skill),
            "note": "Illustrative learning path (template-generated), not real catalog data.",
        })
    return recs
