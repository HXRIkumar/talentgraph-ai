"""Adversarial QA fixtures — the inputs that broke v1.

Generates four résumé-shaped PDFs so we can verify the analyze pipeline behaves
HONESTLY on each (especially the empty / non-résumé cases that v1 fabricated
output for). PDFs are written to a caller-provided dir (git-ignored *.pdf).

    blank.pdf            - a PDF with no extractable text        -> must be "insufficient"
    not_a_resume.pdf     - real prose, but not a résumé          -> must be "insufficient" (no fabricated skills)
    keyword_stuffed.pdf  - nothing but technology names          -> must be "insufficient" (no skills, no scores)
    stuffed_resume.pdf   - a REAL résumé with one skill repeated -> the skill once; score no higher than sparse
    sparse_resume.pdf    - a tiny but real résumé                -> a few REAL skills, honest scores
    strong_resume.pdf    - a full résumé                         -> many REAL skills, honest scores
"""

from __future__ import annotations

from pathlib import Path

# A deliberately résumé-FREE paragraph that also contains standalone tokens
# ("C", "Go", "R") which a naive matcher would mis-read as skills.
NOT_A_RESUME = (
    "Grandma's apple pie. Preheat the oven to 375 degrees. Add 2 cups of flour and "
    "a pinch of salt to a large bowl. Plan C is to go to the corner store if you run "
    "out of butter. Section R of the cookbook covers refunds and returns. Let the pie "
    "cool for an hour before serving. This newsletter is published every Sunday and is "
    "not affiliated with any restaurant, school, or employer."
)

# Pure keyword stuffing: a wall of technology names and buzzwords with no
# structure at all — no section headers, no dates, no contact details, no
# sentences. The oldest trick for gaming an ATS, and the hardest case for an
# honest analyser, because a naive skill matcher finds fifty "skills" here and
# would happily report a high score for a document that says nothing about
# anyone. The correct answer is that this is not a résumé.
KEYWORD_STUFFED = (
    "Python Java JavaScript TypeScript Golang Rust Scala Kotlin Swift Ruby PHP "
    "Perl Haskell Elixir Clojure SQL PostgreSQL MySQL MongoDB Cassandra Redis "
    "Kafka Spark Hadoop Airflow Docker Kubernetes Terraform Ansible Jenkins AWS "
    "Azure GCP React Angular Vue Svelte Django Flask FastAPI Spring Rails "
    "TensorFlow PyTorch Keras Pandas NumPy Machine Learning Deep Learning NLP "
    "Computer Vision Data Science Big Data Cloud DevOps Agile Scrum Leadership "
    "Communication Teamwork Problem Solving Innovation Excellence Synergy\n"
) * 4

# The subtler stuffing attack: a genuine résumé — real sections, real dates, a
# real employer — that repeats one skill dozens of times to game a frequency
# counter. The content gate passes it, correctly, because it *is* a résumé. The
# question is whether repetition buys anything. It must not: the skill is
# reported once, and saying "Python" forty times must not score higher than the
# otherwise-identical sparse résumé that says it once.
STUFFED_RESUME = (
    "Jane Doe\n"
    "Software Engineer\n\n"
    "EXPERIENCE\n"
    "Software Engineer at Acme (2022-present). Built internal tools.\n\n"
    "SKILLS\n"
    + "Python, " * 40 + "SQL\n\n"
    "EDUCATION\n"
    "BS Computer Science\n"
)

SPARSE_RESUME = (
    "Jane Doe\n"
    "Software Engineer\n\n"
    "EXPERIENCE\n"
    "Software Engineer at Acme (2022-present). Built internal tools.\n\n"
    "SKILLS\n"
    "Python, SQL\n\n"
    "EDUCATION\n"
    "BS Computer Science\n"
)

STRONG_RESUME = (
    "John Smith\n"
    "Senior Backend Engineer | john@example.com | San Francisco\n\n"
    "SUMMARY\n"
    "Senior backend engineer with 6 years building production APIs and data platforms.\n\n"
    "EXPERIENCE\n"
    "Senior Backend Engineer, Acme (2020-present)\n"
    "- Built REST and GraphQL APIs in Python with FastAPI and Django on PostgreSQL.\n"
    "- Containerized services with Docker and Kubernetes; CI/CD via GitHub Actions.\n"
    "- Deployed on AWS (EC2, S3, Lambda); monitoring with Prometheus and Grafana.\n"
    "- Streaming with Apache Kafka; caching with Redis.\n\n"
    "SKILLS\n"
    "Python, FastAPI, Django, PostgreSQL, Docker, Kubernetes, AWS, Redis, "
    "Apache Kafka, Git, REST API, GraphQL, Prometheus, Grafana, Linux, SQL\n\n"
    "EDUCATION\n"
    "BS Computer Science, State University\n"
)


def _latin1(text: str) -> str:
    return text.encode("latin-1", "replace").decode("latin-1")


def _write_pdf(path: Path, text: str | None) -> None:
    from fpdf import FPDF

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    if text:
        pdf.set_font("Helvetica", size=11)
        for line in _latin1(text).split("\n"):
            if line.strip() == "":
                pdf.ln(4)
            else:
                pdf.multi_cell(w=pdf.epw, h=6, text=line)
    # text=None -> a page with no text -> pdfplumber extracts nothing
    pdf.output(str(path))


def make_fixtures(out_dir: Path) -> dict[str, Path]:
    """Write the four fixtures into out_dir; return {name: path}."""
    out_dir.mkdir(parents=True, exist_ok=True)
    specs = {
        "blank": None,
        "not_a_resume": NOT_A_RESUME,
        "keyword_stuffed": KEYWORD_STUFFED,
        "stuffed_resume": STUFFED_RESUME,
        "sparse_resume": SPARSE_RESUME,
        "strong_resume": STRONG_RESUME,
    }
    paths: dict[str, Path] = {}
    for name, text in specs.items():
        p = out_dir / f"{name}.pdf"
        _write_pdf(p, text)
        paths[name] = p
    return paths
