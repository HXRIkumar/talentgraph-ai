"""gen_sample_resumes.py — generate SYNTHETIC résumé PDFs for the demo.

Reads the committed synthetic personas (sample_profiles.json) and writes one PDF
per persona to backend/sample_resumes/ plus a manifest.json. These let the human
demo the real `POST /workforce/batch` multipart upload without uploading anything
of their own. The PDFs are NOT real people and are git-ignored (*.pdf).

Usage:  python scripts/gen_sample_resumes.py
"""

from __future__ import annotations

import json
from pathlib import Path

PROFILES = Path(__file__).resolve().parent.parent / "app" / "talent" / "ontology" / "sample_profiles.json"
OUT_DIR = Path(__file__).resolve().parent.parent / "sample_resumes"


def _resume_text(p: dict) -> str:
    skills = ", ".join(p["skills"])
    text = (
        f"{p['name']}\n"
        f"[SYNTHETIC RESUME - illustrative demo data, not a real person]\n\n"
        f"Current title: {p.get('recent_title', 'Engineer')}\n\n"
        f"EXPERIENCE\n"
        f"{p.get('recent_title', 'Engineer')} - 3+ years building production systems. "
        f"Worked hands-on with {skills}.\n\n"
        f"SKILLS\n{skills}\n\n"
        f"EDUCATION\nBS in Computer Science\n"
    )
    # core PDF fonts are latin-1 only; keep the synthetic text safe.
    return text.encode("latin-1", "replace").decode("latin-1")


def main() -> None:
    try:
        from fpdf import FPDF
    except ImportError:
        raise SystemExit("fpdf2 not installed — run `pip install -r requirements.txt`.")

    profiles = json.loads(PROFILES.read_text())["profiles"]
    OUT_DIR.mkdir(exist_ok=True)
    manifest = []
    for i, p in enumerate(profiles):
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Helvetica", size=11)
        width = pdf.epw  # effective page width (page minus margins)
        for line in _resume_text(p).split("\n"):
            if line.strip() == "":
                pdf.ln(4)
            else:
                pdf.multi_cell(w=width, h=6, text=line)
        fname = f"resume_{i:02d}_{p['name'].replace(' ', '_')}.pdf"
        pdf.output(str(OUT_DIR / fname))
        manifest.append({"file": fname, "name": p["name"],
                         "recent_title": p.get("recent_title"), "skills": p["skills"]})

    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Wrote {len(profiles)} synthetic résumé PDFs + manifest to {OUT_DIR}")


if __name__ == "__main__":
    main()
