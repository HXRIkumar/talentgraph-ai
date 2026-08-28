"""qa_provenance.py — fail the build on any number a user cannot be shown a source for.

This project's whole claim is that it does not fabricate. Two panels did anyway:

    pages/Analysis.jsx   value: a.resume_score ? Math.min(a.resume_score + 5, 100) : 50
    pages/AILab.jsx      setInterval(() => { setActiveStep(step); step++ }, 800)

The first invented radar axes by doing arithmetic on unrelated scores and fell
back to 50/45/40/55/60 when the payload was empty. The second marched a
fabricated progress bar across five agents that had not reported anything. Both
passed code review, both passed CI, and both shipped. This check is the
regression test for the class, not for the instances: it reads the frontend
source and refuses any *displayed numeric value* that cannot be traced to the
API payload, and it reads the backend source and refuses any *served
measurement* that nothing measured.

    cd backend && .venv/bin/python scripts/qa_provenance.py
    exit 0 = every number has a source; 1 = at least one is invented.

WHAT IT CAN AND CANNOT DO. This is a source-level check, not a type system. It
reasons about the syntactic shapes that fabrication actually took here; it does
not prove the absence of fabrication in general, and it is not a substitute for
the grounding harness in tests/test_grounding.py, which checks what the pipeline
concludes from a real document rather than how a number is written down.
Anything it flags that is
genuinely sourced belongs in ALLOWLIST below, WITH A REASON — the reason is the
point, because writing one is where you notice you cannot justify the number.

THE RULES

R1-R5 read the frontend: a number on screen with no field behind it. R6-R7 read
the backend, because the frontend gate is blind by construction to the other way
a fabricated number reaches a user — being *served* as one. `conversion_rate:
30.0` renders through a perfectly honest `{stats.conversion_rate}%`, and R1-R5
see nothing wrong, because nothing is wrong on that side of the wire.

R6 and R7 are the two places that number lived. The service passed `30.0` and
the response model defaulted to it, and task 17 deleted both by hand — but the
gate written afterwards learned only the first, so half of that fix was
guarded and half of it was on trust. Removing either copy alone still serves
30.0, which is why both need a rule.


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

  R6 served-literal-metric
      A backend payload carries a bare numeric literal under a measurement name:
      `conversion_rate=30.0`, `{"success_rate": 95}`, `per_call_usd = 0.0002`.
      This is task 17's bug, and the two numbers it fixed are the fixtures.
      A literal in a branch counts (`0.0 if testing else 0.0002` hid one there).
      Exempt: zero, which says "none"; anything read from a name, call or
      attribute, which has a source by definition; and policy knobs — a
      threshold, limit or weight is an input the operator chose, not a
      measurement claimed about a person. Names are matched by segment, never by
      substring: `conversion_rate` contains "version", and an early draft of
      this rule read that as a policy knob and silently exempted the exact bug
      it was written to catch.

  R7 schema-default-metric
      A response model declares a measurement-named field with a non-zero
      numeric default: `conversion_rate: float = 30.0`. A default is what the
      user is served when nothing measured, so this is R6's claim made one level
      up, where R6 cannot see it — it reads function bodies, and this is a class
      body. Written however the default is written: `= 30.0`, `Field(30.0)` and
      `Field(default=30.0)` are the same declaration.
      Exempt: zero; `default_factory` and required fields, which supply no
      number; the same policy-knob names R6 exempts; and settings classes, whose
      every field is an operator input read from the environment.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FRONTEND_SRC = REPO_ROOT / "frontend" / "src"
BACKEND_SRC = REPO_ROOT / "backend" / "app"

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


# ─── R6: numeric literals served in backend payloads ─────────────────────────

# A name means a measurement if one of its segments does. Segments, not
# substrings: "conversion_rate" contains "version", and matching substrings made
# the first draft of this rule exempt the very number it exists to catch.
MEASUREMENT_SEGMENTS = frozenset({
    "rate", "score", "scores", "percent", "percentage", "pct", "confidence",
    "readiness", "count", "total", "avg", "average", "usd", "ms", "rating",
})
# An operator's chosen input, not a claim about a person. A threshold of 0.70 is
# the policy; the readiness it is compared against is the measurement.
POLICY_SEGMENTS = frozenset({
    "threshold", "limit", "max", "min", "timeout", "weight", "default",
    "version", "page", "size", "retry", "window", "cap", "ttl",
})

# snake_case and camelCase both split into their parts.
_NAME_SEGMENTS = re.compile(r"[^A-Za-z0-9]+|(?<=[a-z0-9])(?=[A-Z])")


def _segments(name: str) -> set[str]:
    return {s.lower() for s in _NAME_SEGMENTS.split(name) if s}


def _is_measurement(name: str) -> bool:
    segs = _segments(name)
    return bool(segs & MEASUREMENT_SEGMENTS) and not segs & POLICY_SEGMENTS


def _literal_values(node: ast.expr) -> list[float] | None:
    """Every number this expression can evaluate to, or None if it is not a pure
    literal — a name, call or attribute is sourced from somewhere by definition,
    and this check has nothing to say about it."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            return None
        return [float(node.value)]
    if isinstance(node, ast.IfExp):
        # `0.0 if testing else 0.0002` — a literal in a branch is still a
        # literal, and that is exactly where task 17's cost estimate hid.
        body, orelse = _literal_values(node.body), _literal_values(node.orelse)
        if body is None or orelse is None:
            return None
        return body + orelse
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _literal_values(node.operand)
        return None if inner is None else [-v for v in inner]
    return None


def _named_values(node: ast.AST) -> list[tuple[str, ast.expr, int]]:
    """(name, value expression, line) for each way a payload names a number."""
    if isinstance(node, ast.Assign):
        return [
            (t.id, node.value, node.lineno)
            for t in node.targets if isinstance(t, ast.Name)
        ]
    if isinstance(node, ast.AnnAssign):
        # `rate: float = 30.0`. The same statement as the one above with a type
        # written on it; reading only the untyped form made an annotation a
        # one-word way past the rule.
        if isinstance(node.target, ast.Name) and node.value is not None:
            return [(node.target.id, node.value, node.lineno)]
        return []
    if isinstance(node, ast.Dict):
        return [
            (k.value, v, k.lineno)
            for k, v in zip(node.keys, node.values)
            if isinstance(k, ast.Constant) and isinstance(k.value, str)
        ]
    if isinstance(node, ast.Call):
        return [(kw.arg, kw.value, kw.value.lineno) for kw in node.keywords if kw.arg]
    return []


def _check_served_literals(rel: str, source: str) -> list[Violation]:
    """Flag measurement-named numeric literals inside function bodies.

    Module scope is deliberately not scanned: a module-level constant is the
    project's way of declaring a tuning input, and the convention established
    elsewhere is to ship it with the payload (`threshold_pct`) rather than to
    hide it. What this rule is about is a number invented at the point of being
    served.
    """
    out: list[Violation] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return out

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for inner in ast.walk(node):
            for name, value, lineno in _named_values(inner):
                if not _is_measurement(name):
                    continue
                values = _literal_values(value)
                if not values:
                    continue
                invented = [v for v in values if v != 0]
                if invented:
                    shown = invented[0] if len(invented) == 1 else invented
                    out.append(Violation(
                        rel, lineno, "R6", "served-literal-metric",
                        f"{name} = {shown}",
                    ))
    return out


# ─── R7: numeric defaults declared on served models ──────────────────────────

def _base_name(node: ast.expr) -> str | None:
    """`BaseModel` from either `BaseModel` or `pydantic.BaseModel`."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _is_settings_class(node: ast.ClassDef) -> bool:
    """A settings class declares operator inputs, not measurements.

    Every field on it is read from the environment, so its default is the
    value an operator did not bother to override — a knob at rest, not a claim
    about a person. `LLM_COST_PER_ANALYSIS_USD` is the live example: an openly
    labelled cost assumption that ships as an estimate with its basis, which is
    the remedy task 17 chose for exactly this kind of number.
    """
    return any(_base_name(b) == "BaseSettings" for b in node.bases)


def _field_default(node: ast.expr) -> ast.expr | None:
    """The number a field declaration carries, however it is written.

    `= 30.0`, `= Field(default=30.0)` and `= Field(30.0)` all declare the same
    default. A rule that read only the bare form would be one keyword away from
    being evaded, and this codebase already writes the second form.
    Returns None for `default_factory=...` and for a required field: neither
    supplies a number.
    """
    if isinstance(node, ast.Call) and _base_name(node.func) == "Field":
        for kw in node.keywords:
            if kw.arg == "default":
                return kw.value
        return node.args[0] if node.args else None
    return node


def _check_schema_defaults(rel: str, source: str) -> list[Violation]:
    """Flag measurement-named fields whose declared default is a real number.

    A default is what a user is served when nothing measured. R6 watches the
    function that builds a payload; this watches the model that shape is poured
    into, which is the same claim made one level up and out of R6's reach.
    `conversion_rate: float = 30.0` sat on `AdminAnalyticsResponse` from the
    first commit until task 17 deleted it along with the service's copy. Both
    halves were fixed by hand; only the service half got a rule, so until now
    nothing stopped the schema half coming back.

    Only annotated fields count. A bare class-level assignment is a constant,
    and constants are out of scope here for the reason module scope is: naming
    one is how this project declares a tuning input, not how it invents a
    measurement.
    """
    out: list[Violation] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return out

    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef) or _is_settings_class(node):
            continue
        for stmt in node.body:
            if not isinstance(stmt, ast.AnnAssign) or stmt.value is None:
                continue
            if not isinstance(stmt.target, ast.Name):
                continue
            name = stmt.target.id
            if not _is_measurement(name):
                continue
            default = _field_default(stmt.value)
            if default is None:
                continue
            values = _literal_values(default)
            if not values:
                continue
            invented = [v for v in values if v != 0]
            if invented:
                shown = invented[0] if len(invented) == 1 else invented
                out.append(Violation(
                    rel, stmt.lineno, "R7", "schema-default-metric",
                    f"{node.name}.{name} defaults to {shown}",
                ))
    return out


def _backend_files() -> list[Path]:
    return sorted(
        p for p in BACKEND_SRC.rglob("*.py")
        if "__pycache__" not in p.parts
    )


# ─── Driver ──────────────────────────────────────────────────────────────────

def scan() -> list[Violation]:
    """Return every unallowlisted violation across the frontend and backend."""
    violations: list[Violation] = []
    for path in _source_files():
        rel = _rel(path)
        source = _strip_comments(path.read_text(encoding="utf-8"))
        violations += _check_value_expressions(rel, source)
        violations += _check_unit_literals(rel, source)
        violations += _check_timer_progress(rel, source)
        violations += _check_value_props(rel, source)
    for path in _backend_files():
        rel = _rel(path)
        source = path.read_text(encoding="utf-8")
        violations += _check_served_literals(rel, source)
        violations += _check_schema_defaults(rel, source)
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

    for src in (FRONTEND_SRC, BACKEND_SRC):
        if not src.is_dir():
            print(f"PROVENANCE: cannot find {src}", file=sys.stderr)
            return 2

    violations = scan()
    scanned = len(_source_files()) + len(_backend_files())
    if not violations:
        print(
            f"PROVENANCE OK — {scanned} source files, every number a user can "
            f"see is either rendered from a payload field or measured into one."
        )
        return 0

    print(f"PROVENANCE FAILED — {len(violations)} number(s) with no traceable source:\n")
    for v in violations:
        print(v)
        print()
    print(
        "R1-R5: the UI renders a number the API payload does not contain. Fix it\n"
        "by reading the real field, or render an explicit empty state.\n"
        "R6: the API serves a number nothing measured. Count it, or label it an\n"
        "estimate and ship the basis alongside it.\n"
        "R7: a model declares that number as its default, so it is served\n"
        "whenever nothing measured. Default to 0, or make the field required.\n"
        "If the number really is sourced, add it to ALLOWLIST in "
        "backend/scripts/qa_provenance.py with a reason."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
