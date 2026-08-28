"""qa_provenance.py — fail the build when the UI renders a number it cannot source.

This project's whole claim is that it does not fabricate. Two panels did anyway:

    pages/Analysis.jsx   value: a.resume_score ? Math.min(a.resume_score + 5, 100) : 50
    pages/AILab.jsx      setInterval(() => { setActiveStep(step); step++ }, 800)

The first invented radar axes by doing arithmetic on unrelated scores and fell
back to 50/45/40/55/60 when the payload was empty. The second marched a
fabricated progress bar across five agents that had not reported anything. Both
passed code review, both passed CI, and both shipped. This check is the
regression test for the class, not for the two instances: it reads the frontend
source and refuses any *displayed numeric value* that cannot be traced to the
API payload.

    cd backend && .venv/bin/python scripts/qa_provenance.py
    exit 0 = every displayed number has a source; 1 = at least one is invented.

WHAT IT CAN AND CANNOT DO. This is a source-level check, not a type system. It
reasons about four syntactic shapes that fabrication actually took here; it does
not prove the absence of fabrication in general, and it is not a substitute for
the grounding harness in tests/test_grounding.py, which checks the other end of
the pipe (that the API itself invents nothing). Anything it flags that is
genuinely sourced belongs in ALLOWLIST below, WITH A REASON — the reason is the
point, because writing one is where you notice you cannot justify the number.

THE FOUR RULES

  R1 fabricated-arithmetic
      A displayed value adds or subtracts a constant: `score + 5`, `ats - 10`.
      Scaling is exempt (`* 100`, `/ 100`) — converting a 0-1 fraction to a
      percentage at the render boundary is a unit change, not an invention.
      Clamps are exempt (`Math.min(x, 100)`) — a bound is not a value.

  R2 fabricated-fallback
      A displayed value falls back to a non-zero constant when its source is
      missing: `?? 60`, `|| 45`, `x ? y : 50`, or a bare `value: 42`.
      Falling back to 0 or to a string ('N/A', '—') is fine: those say "no
      data". 60 says "sixty".

  R3 hardcoded-unit-literal
      A number with a unit is written directly into rendered text: `35%`,
      `120 ms`. Percentages and durations are the two units this UI displays,
      and both must come from the payload.

  R4 timer-driven-progress
      A setInterval/setTimeout callback increments a local counter and feeds it
      to a state setter — i.e. progress is a function of elapsed time rather
      than of work reported by the server. Polling that stores *fetched* data on
      a timer is fine and is not flagged.

  R5 hardcoded-value-prop
      A numeric literal is passed straight to a value-bearing JSX prop:
      `<ScoreCard value={82} />`, `<ReadinessBar value={0.7} />`. Same claim as
      R2, made through a prop instead of an object key — the shape the radar
      would have taken if it had been a component from the start. Zero is
      allowed, for the same reason it is allowed in R2.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FRONTEND_SRC = REPO_ROOT / "frontend" / "src"

# Object keys whose value a chart or a metric card renders as a number.
VALUE_KEYS = (
    "value", "score", "percent", "percentage", "confidence",
    "progress", "width", "count",
)

# ─── Allowlist ───────────────────────────────────────────────────────────────
# (path suffix, rule, substring that must appear in the flagged snippet, why).
# A reason is mandatory. "It's fine" is not a reason; name the payload field or
# explain why the number is not a claim about the user's résumé.
# Empty today, on purpose: nothing in the current frontend needs an exemption.
ALLOWLIST: list[tuple[str, str, str, str]] = []


@dataclass(frozen=True)
class Violation:
    path: str          # repo-relative
    line: int
    rule: str
    label: str
    snippet: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}  {self.rule} {self.label}\n      {self.snippet}"


def _allowed(v: Violation) -> bool:
    return any(
        v.path.endswith(suffix) and v.rule == rule and needle in v.snippet
        for suffix, rule, needle, _why in ALLOWLIST
    )


# ─── Source handling ─────────────────────────────────────────────────────────

_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_LINE_COMMENT = re.compile(r"(?<!:)//[^\n]*")


def _strip_comments(source: str) -> str:
    """Blank out comments, preserving line numbering.

    Comments are full of numbers ("returns 0.0-1.0") and of the very examples
    this check exists to describe, so scanning them would flag the docs.
    """
    def _blank(match: re.Match) -> str:
        return re.sub(r"[^\n]", " ", match.group(0))

    return _LINE_COMMENT.sub(_blank, _BLOCK_COMMENT.sub(_blank, source))


# Test files are not UI surfaces, and they deliberately contain the fabricated
# shapes as fixtures — ScoreRadar.test.jsx literally pastes in the old
# `value: 50` radar to prove the checker catches it. Scanning them would make
# the gate fail on its own regression tests.
_TEST_FILE = re.compile(r"\.(test|spec)\.(js|jsx)$")


def _is_test_file(path: Path) -> bool:
    return bool(_TEST_FILE.search(path.name)) or "__tests__" in path.parts


def _source_files() -> list[Path]:
    files = [p for p in FRONTEND_SRC.rglob("*.jsx")]
    files += [p for p in FRONTEND_SRC.rglob("*.js")]
    return sorted(
        p for p in files
        if "node_modules" not in p.parts and not _is_test_file(p)
    )


def _rel(path: Path) -> str:
    return str(path.relative_to(REPO_ROOT))


# ─── R1 / R2: displayed value expressions ────────────────────────────────────

_VALUE_PROP = re.compile(
    r"\b(?P<key>" + "|".join(VALUE_KEYS) + r")\s*:\s*(?P<expr>[^\n]*?)\s*,?\s*$",
    re.IGNORECASE,
)
# `+ 5` / `- 10`, but not `+ 100%` inside a template and not a decimal exponent.
_ADDITIVE_CONST = re.compile(r"[+\-]\s*\d+(?:\.\d+)?(?!\s*%)")
# `?? 60`, `|| 45`, `: 50` — a constant standing in for missing data.
_NONZERO_FALLBACK = re.compile(r"(?:\?\?|\|\||:)\s*(\d+(?:\.\d+)?)\s*(?:[,)\]}]|$)")
_BARE_NUMBER = re.compile(r"^\d+(?:\.\d+)?$")


def _strip_clamps(expr: str) -> str:
    """Drop Math.min/max bound arguments so a clamp is not read as a value."""
    return re.sub(r"Math\.(?:min|max)\s*\(", "(", expr)


def _check_value_expressions(rel: str, source: str) -> list[Violation]:
    out: list[Violation] = []
    for lineno, raw in enumerate(source.splitlines(), start=1):
        match = _VALUE_PROP.search(raw)
        if not match:
            continue
        expr = match.group("expr").strip().rstrip(",")
        if not expr:
            continue
        probe = _strip_clamps(expr)

        if _ADDITIVE_CONST.search(probe):
            out.append(Violation(
                rel, lineno, "R1", "fabricated-arithmetic",
                f"{match.group('key')}: {expr}",
            ))

        # `{ value: 50 }` on one line leaves a trailing brace on the captured
        # expression; strip closers before asking "is this just a number?".
        bare = expr.rstrip(" \t,;)}]")
        fallbacks = [float(n) for n in _NONZERO_FALLBACK.findall(probe)]
        if any(n != 0 for n in fallbacks) or (
            _BARE_NUMBER.match(bare) and float(bare) != 0
        ):
            out.append(Violation(
                rel, lineno, "R2", "fabricated-fallback",
                f"{match.group('key')}: {expr}",
            ))
    return out


# ─── R3: unit literals in rendered text ──────────────────────────────────────

# Text between JSX tags, carrying a number with a unit.
_JSX_TEXT = re.compile(r">(?P<text>[^<>{}]*\d[^<>{}]*)<")
# A string literal inside a JSX expression container: {'35%'} / {"120 ms"}.
_JSX_STRING_EXPR = re.compile(r"\{\s*(?P<q>['\"])(?P<text>[^'\"]*\d[^'\"]*)(?P=q)\s*\}")
_UNIT_LITERAL = re.compile(r"(?<![\w.$])\d+(?:\.\d+)?\s*(?:%|ms\b)")


def _check_unit_literals(rel: str, source: str) -> list[Violation]:
    out: list[Violation] = []
    for lineno, raw in enumerate(source.splitlines(), start=1):
        for pattern in (_JSX_TEXT, _JSX_STRING_EXPR):
            for text_match in pattern.finditer(raw):
                text = text_match.group("text")
                if _UNIT_LITERAL.search(text):
                    out.append(Violation(
                        rel, lineno, "R3", "hardcoded-unit-literal", text.strip(),
                    ))
    return out


# ─── R5: numeric literals passed to value-bearing JSX props ──────────────────

# `width` is deliberately absent: as an object key it is a CSS percentage driven
# by data (`style={{ width: `${pct}%` }}`), but as a JSX prop it is a layout
# dimension in pixels — `<YAxis width={110} />` claims nothing about anyone.
VALUE_PROPS = tuple(k for k in VALUE_KEYS if k != "width")

_VALUE_PROP_LITERAL = re.compile(
    r"\b(?P<prop>" + "|".join(VALUE_PROPS) + r")\s*=\s*\{\s*(?P<num>\d+(?:\.\d+)?)\s*\}",
    re.IGNORECASE,
)


def _check_value_props(rel: str, source: str) -> list[Violation]:
    out: list[Violation] = []
    for lineno, raw in enumerate(source.splitlines(), start=1):
        for hit in _VALUE_PROP_LITERAL.finditer(raw):
            if float(hit.group("num")) == 0:
                continue
            out.append(Violation(
                rel, lineno, "R5", "hardcoded-value-prop", hit.group(0),
            ))
    return out


# ─── R4: timer-driven progress ───────────────────────────────────────────────

_TIMER = re.compile(r"\bset(?:Interval|Timeout)\s*\(")
_INCREMENT = re.compile(r"\b(\w+)\s*(?:\+\+|\+=)")
_STATE_SETTER = re.compile(r"\bset[A-Z]\w*\s*\(\s*(\w+)\s*[,)]")


def _callback_body(source: str, start: int) -> str:
    """Text from the timer's opening paren to its matching close."""
    depth = 0
    for i in range(start, len(source)):
        char = source[i]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return source[start:i]
    return source[start:]


def _check_timer_progress(rel: str, source: str) -> list[Violation]:
    out: list[Violation] = []
    for timer in _TIMER.finditer(source):
        body = _callback_body(source, timer.end() - 1)
        incremented = {name for name in _INCREMENT.findall(body)}
        if not incremented:
            continue
        fed = {name for name in _STATE_SETTER.findall(body)}
        shared = incremented & fed
        if shared:
            lineno = source.count("\n", 0, timer.start()) + 1
            out.append(Violation(
                rel, lineno, "R4", "timer-driven-progress",
                f"timer increments {sorted(shared)} and feeds it to a state setter",
            ))
    return out


# ─── Driver ──────────────────────────────────────────────────────────────────

def scan() -> list[Violation]:
    """Return every unallowlisted violation across the frontend source."""
    violations: list[Violation] = []
    for path in _source_files():
        rel = _rel(path)
        source = _strip_comments(path.read_text(encoding="utf-8"))
        violations += _check_value_expressions(rel, source)
        violations += _check_unit_literals(rel, source)
        violations += _check_timer_progress(rel, source)
        violations += _check_value_props(rel, source)
    return [v for v in violations if not _allowed(v)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--list-allowlist", action="store_true",
        help="print the allowlist with its reasons and exit",
    )
    args = parser.parse_args()

    if args.list_allowlist:
        for suffix, rule, needle, why in ALLOWLIST:
            print(f"{suffix}  {rule}  {needle!r}\n    {why}")
        return 0

    if not FRONTEND_SRC.is_dir():
        print(f"PROVENANCE: cannot find {FRONTEND_SRC}", file=sys.stderr)
        return 2

    violations = scan()
    scanned = len(_source_files())
    if not violations:
        print(f"PROVENANCE OK — {scanned} source files, every displayed number has a source.")
        return 0

    print(f"PROVENANCE FAILED — {len(violations)} displayed number(s) with no traceable source:\n")
    for v in violations:
        print(v)
        print()
    print(
        "Each of these renders a number the API payload does not contain.\n"
        "Fix it by reading the real field, or render an explicit empty state.\n"
        "If the number really is sourced, add it to ALLOWLIST in "
        "backend/scripts/qa_provenance.py with a reason."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
