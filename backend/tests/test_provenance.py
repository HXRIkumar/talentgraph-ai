"""The provenance check, checked.

`scripts/qa_provenance.py` fails the build when a user is shown a number nothing
can account for — rendered without a payload field behind it (R1-R5), or served
without anything having measured it (R6). A check like that is only worth having
if it would have caught the bugs that motivated it, so the cases below are the
*actual* code that shipped — copied from `git show 46813c4^`, `git show 5a086e1^`
and `git show f982f7f^` — asserted to be flagged, alongside the honest constructs
that replaced them, asserted not to be.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import qa_provenance as prov  # noqa: E402


def _rules(violations) -> set[str]:
    return {v.rule for v in violations}


# ─── The whole frontend, as it stands ────────────────────────────────────────

def test_the_frontend_renders_no_unsourced_numbers():
    """The gate itself. If this fails, read the printed violations — each one is
    a number on screen that the API payload does not contain."""
    violations = prov.scan()
    assert violations == [], "\n\n".join(str(v) for v in violations)


def test_it_actually_scans_something():
    """A check that silently scanned zero files would pass forever."""
    assert len(prov._source_files()) > 10


def test_component_sources_are_scanned_and_their_tests_are_not():
    """Test files paste in the fabricated code on purpose. Scanning them would
    make the gate fail on its own regression fixtures — but the components they
    cover must still be scanned."""
    scanned = {p.name for p in prov._source_files()}
    assert "ScoreRadar.jsx" in scanned
    assert "ScoreRadar.test.jsx" not in scanned
    assert not any(name.endswith((".test.jsx", ".test.js")) for name in scanned)


# ─── The radar (task 1) — the code that shipped ──────────────────────────────

SHIPPED_RADAR = """
    const radarData = [
        { axis: 'Skills', value: a.resume_score ? Math.min(a.resume_score + 5, 100) : 50 },
        { axis: 'Projects', value: a.ai_confidence ? a.ai_confidence * 100 : 45 },
        { axis: 'Experience', value: a.ats_score ? Math.min(a.ats_score - 5, 100) : 40 },
        { axis: 'Education', value: a.resume_score ? Math.min(a.resume_score - 10, 100) : 55 },
        { axis: 'Formatting', value: a.ats_score ?? 60 },
    ];
"""

HONEST_RADAR = """
    const radarData = Object.keys(COMPONENT_MAX)
        .filter((k) => comp[k] != null)
        .map((k) => ({
            axis: COMPONENT_LABEL[k],
            value: Math.round((Number(comp[k]) / COMPONENT_MAX[k]) * 100),
        }));
"""


def test_the_shipped_radar_is_caught():
    found = prov._check_value_expressions("pages/Analysis.jsx", SHIPPED_RADAR)
    assert {"R1", "R2"} <= _rules(found)
    # Four of the five axes did arithmetic on an unrelated score.
    assert len([v for v in found if v.rule == "R1"]) >= 3
    # All five fell back to a fabricated number.
    assert len([v for v in found if v.rule == "R2"]) == 5


def test_the_honest_radar_passes():
    assert prov._check_value_expressions("pages/Analysis.jsx", HONEST_RADAR) == []


def test_a_clamp_is_not_read_as_a_value():
    """Math.min(x, 100) bounds a value; it does not invent one."""
    src = "{ value: Math.min(a.ats_score, 100) }"
    assert prov._check_value_expressions("x.jsx", src) == []


def test_unit_conversion_is_not_fabrication():
    """Task 2's fix: a 0-1 confidence becomes a percentage at the render
    boundary. Scaling is a unit change, not a new claim."""
    src = "{ value: Math.round(p.confidence * 100) }"
    assert prov._check_value_expressions("x.jsx", src) == []


def test_a_zero_fallback_is_honest_but_a_number_is_not():
    assert prov._check_value_expressions("x.jsx", "{ value: a.resume_score ?? 0 }") == []
    assert _rules(prov._check_value_expressions("x.jsx", "{ value: a.resume_score ?? 60 }")) == {"R2"}


def test_a_string_fallback_is_honest():
    src = "{ value: a.ai_confidence ? `${Math.round(a.ai_confidence * 100)}%` : 'N/A' }"
    assert prov._check_value_expressions("x.jsx", src) == []


# ─── The fake pipeline animation (task 4) — the code that shipped ────────────

SHIPPED_ANIMATION = """
    useEffect(() => {
        if (!isAnalyzing) { setActiveStep(-1); return; }
        let step = 0;
        const timer = setInterval(() => {
            setActiveStep(step);
            step++;
            if (step >= PIPELINE_STEPS.length) clearInterval(timer);
        }, 800);
        return () => clearInterval(timer);
    }, [isAnalyzing]);
"""

REAL_POLLING = """
    pollAnalysis: (id) => {
        const intervalId = setInterval(async () => {
            const { data } = await getAnalysisResult(id);
            set({ currentAnalysis: data });
            if (data.resume_score > 0) {
                clearInterval(intervalId);
                set({ isAnalyzing: false, analysisProgress: 'Complete' });
            }
        }, 2000);
        return () => clearInterval(intervalId);
    },
"""


def test_the_fake_animation_is_caught():
    found = prov._check_timer_progress("pages/AILab.jsx", SHIPPED_ANIMATION)
    assert _rules(found) == {"R4"}
    assert "step" in found[0].snippet


def test_real_polling_is_not_flagged():
    """Progress driven by data the server returned is not fabricated progress —
    the rule must distinguish the two or it would ban polling."""
    assert prov._check_timer_progress("store/analysisStore.js", REAL_POLLING) == []


# ─── Unit literals in rendered text ──────────────────────────────────────────

def test_a_hardcoded_percentage_in_rendered_text_is_caught():
    src = "<span className=\"text-xs\">35%</span>"
    assert _rules(prov._check_unit_literals("x.jsx", src)) == {"R3"}


def test_a_hardcoded_duration_in_rendered_text_is_caught():
    src = "<div>120 ms</div>"
    assert _rules(prov._check_unit_literals("x.jsx", src)) == {"R3"}


def test_a_rendered_expression_is_not_a_literal():
    """`{agent.execution_ms} ms` is sourced — the number comes from the payload."""
    src = "<div>{agent.execution_ms} ms</div>"
    assert prov._check_unit_literals("x.jsx", src) == []


def test_tailwind_classes_are_not_rendered_text():
    src = '<div className="w-1/2 h-4 opacity-50" style={{ width: `${w}%` }} />'
    assert prov._check_unit_literals("x.jsx", src) == []


# ─── Comments are documentation, not UI ──────────────────────────────────────

def test_comments_are_not_scanned():
    """This very file, and qa_provenance.py's own docstring, quote the flagged
    code. A checker that read comments would flag its own explanation."""
    src = "// value: a.resume_score + 5 was the bug\nconst x = 1;\n"
    assert prov._check_value_expressions("x.jsx", prov._strip_comments(src)) == []


def test_stripping_comments_preserves_line_numbers():
    src = "/* a\n b */\n{ value: a.score ?? 60 }\n"
    stripped = prov._strip_comments(src)
    assert len(stripped.splitlines()) == len(src.splitlines())
    assert prov._check_value_expressions("x.jsx", stripped)[0].line == 3

# ─── R5: numeric literals in value props ─────────────────────────────────────

def test_a_hardcoded_value_prop_is_caught():
    """The shape the radar would have taken if it had been a component."""
    assert _rules(prov._check_value_props("x.jsx", "<ScoreCard value={82} />")) == {"R5"}
    assert _rules(prov._check_value_props("x.jsx", "<Bar percent={40} />")) == {"R5"}


def test_a_sourced_value_prop_passes():
    src = "<ScoreCard value={stats?.total_users ?? 0} />"
    assert prov._check_value_props("x.jsx", src) == []


def test_a_zero_value_prop_is_honest():
    assert prov._check_value_props("x.jsx", "<ScoreCard value={0} />") == []


def test_layout_dimensions_are_not_claims():
    """`width` is a data-driven CSS percentage as an object key and a pixel
    dimension as a JSX prop. R5 must not confuse the two, or every chart axis
    in the app becomes a fabrication."""
    assert prov._check_value_props("x.jsx", "<YAxis width={110} />") == []
    assert prov._check_value_props("x.jsx", "<ResponsiveContainer height={280} />") == []
    # ...but the object-key form is still checked by R2.
    assert _rules(prov._check_value_expressions("x.jsx", "{ width: 110 }")) == {"R2"}


def test_a_unit_literal_in_a_jsx_expression_is_caught():
    """{'35%'} renders exactly like >35%< and used to slip past."""
    assert _rules(prov._check_unit_literals("x.jsx", "<span>{'35%'}</span>")) == {"R3"}
    assert prov._check_unit_literals("x.jsx", "<span>{`${pct}%`}</span>") == []


# ─── R6: numbers invented on the way out (task 17) ───────────────────────────

# The literal that shipped, from `git show f982f7f^`. It reached the admin
# dashboard through `{stats.conversion_rate}%` — a render R1-R5 correctly find
# nothing wrong with, because nothing is wrong with it. The lie was upstream.
SHIPPED_CONVERSION = """
async def get_analytics(self):
    return AdminAnalyticsResponse(
        total_users=total_users,
        conversion_rate=30.0,
    )
"""

# The same commit's cost estimate, which hid its invented rate in a branch.
SHIPPED_COST = """
def get_operator_metrics(self):
    per_call_usd = 0.0 if testing else 0.0002
    return {"est_per_analysis_usd": per_call_usd}
"""


def test_the_backend_serves_no_unmeasured_numbers():
    """The other half of the gate. R1-R5 watch the screen; this watches the wire."""
    violations = [v for v in prov.scan() if v.rule == "R6"]
    assert violations == [], "\n\n".join(str(v) for v in violations)


def test_the_backend_is_actually_scanned():
    names = {p.name for p in prov._backend_files()}
    assert "admin_service.py" in names
    assert len(names) > 10


def test_the_shipped_conversion_rate_is_caught():
    found = prov._check_served_literals("admin_service.py", SHIPPED_CONVERSION)
    assert _rules(found) == {"R6"}
    assert "conversion_rate" in found[0].snippet


def test_a_literal_hiding_in_a_branch_is_caught():
    """`0.0 if testing else 0.0002` is still an invented rate on one path."""
    found = prov._check_served_literals("admin_service.py", SHIPPED_COST)
    assert _rules(found) == {"R6"}
    assert "0.0002" in found[0].snippet


def test_a_counted_metric_passes():
    """Task 17's fix: the rate is computed, so there is no literal to flag."""
    src = """
async def get_analytics(self):
    conversion_rate = await self._get_conversion_rate(total_users)
    return AdminAnalyticsResponse(conversion_rate=conversion_rate)
"""
    assert prov._check_served_literals("admin_service.py", src) == []


def test_zero_says_none_and_is_honest():
    src = """
def f(self):
    if not total_users:
        return 0.0
    return {"success_rate": 0, "avg_ms": 0.0}
"""
    assert prov._check_served_literals("x.py", src) == []


def test_a_policy_knob_is_not_a_measurement():
    """A threshold is an input the operator chose; readiness is a claim about a
    person. Flagging the first would train people to allowlist the second."""
    src = """
def f(self):
    threshold_pct = 70.0
    page_size = 25
    max_score = 100
    return {"readiness_score": 87.5}
"""
    found = prov._check_served_literals("x.py", src)
    assert _rules(found) == {"R6"}
    assert "readiness_score" in found[0].snippet


def test_segments_not_substrings():
    """`conversion_rate` contains "version". An early draft matched policy names
    by substring and so exempted the exact bug this rule exists to catch."""
    assert prov._is_measurement("conversion_rate")
    assert not prov._is_measurement("schema_version")
    # camelCase splits too.
    assert prov._is_measurement("conversionRate")
    assert not prov._is_measurement("pageSize")


def test_a_non_measurement_literal_is_not_flagged():
    """This rule is about invented measurements, not about every number."""
    src = """
def f(self):
    status_code = 413
    return {"id": 7, "http_status": 200}
"""
    assert prov._check_served_literals("x.py", src) == []


def test_a_typed_local_is_still_a_literal():
    """`rate: float = 30.0` is the same statement with a type written on it.

    Reading only the untyped form made an annotation a one-word way past the
    rule, which is not a bar a fabricated number should have to clear.
    """
    src = """
def get_analytics(self):
    conversion_rate: float = 30.0
    return {"conversion_rate": conversion_rate}
"""
    found = prov._check_served_literals("admin_service.py", src)
    assert _rules(found) == {"R6"}
    assert "conversion_rate" in found[0].snippet


# ─── R7: the same number, declared as a default ──────────────────────────────

# `AdminAnalyticsResponse` as it shipped, from `git show 3287d90`. The invented
# 30.0 lived in two places: the service passed it (R6) and the model defaulted
# to it. Task 17 deleted both by hand, and the gate written afterwards learned
# only the first — so the schema half was fixed on trust until R7.
SHIPPED_SCHEMA = """
class AdminAnalyticsResponse(BaseModel):
    total_users: int = 0
    avg_resume_score: float = 0.0
    conversion_rate: float = 30.0
"""


def test_the_backend_declares_no_unmeasured_defaults():
    """The gate. A default is what a user is served when nothing measured."""
    violations = [v for v in prov.scan() if v.rule == "R7"]
    assert violations == [], "\n\n".join(str(v) for v in violations)


def test_the_shipped_schema_default_is_caught():
    found = prov._check_schema_defaults("app/schemas/analysis.py", SHIPPED_SCHEMA)
    assert _rules(found) == {"R7"}
    assert "conversion_rate" in found[0].snippet
    assert "30.0" in found[0].snippet
    # The honest zeros beside it must not be swept up.
    assert len(found) == 1


def test_the_fix_that_replaced_it_passes():
    """Task 17's remedy: default to 0 and ship the definition beside it."""
    src = """
class AdminAnalyticsResponse(BaseModel):
    conversion_rate: float = Field(
        default=0.0,
        description="Percentage of registered users with a completed analysis.",
    )
    conversion_rate_basis: str = Field(default="")
"""
    assert prov._check_schema_defaults("app/schemas/analysis.py", src) == []


def test_a_default_hiding_in_a_field_call_is_caught():
    """`= 30.0`, `Field(30.0)` and `Field(default=30.0)` declare the same number.

    A rule that read only the bare form would be one keyword away from being
    evaded, and this codebase already writes the Field form.
    """
    src = """
class Stats(BaseModel):
    conversion_rate: float = Field(default=30.0)
    success_rate: float = Field(95.0, description="how often it works")
"""
    found = prov._check_schema_defaults("x.py", src)
    assert _rules(found) == {"R7"}
    assert {"Stats.conversion_rate", "Stats.success_rate"} == {
        v.snippet.split(" ")[0] for v in found
    }


def test_a_field_with_no_number_is_not_a_claim():
    """A required field and a default_factory both supply nothing to flag."""
    src = """
class Stats(BaseModel):
    resume_score: int
    ats_score: int = 0
    score_distribution: dict[str, int] = Field(default_factory=dict)
    scores_over_time: list[int] = Field(default_factory=list)
"""
    assert prov._check_schema_defaults("x.py", src) == []


def test_settings_fields_are_operator_inputs():
    """Every field on a settings class is read from the environment, so its
    default is a knob left at rest — not a measurement claimed about a person.
    The live example is the cost assumption, which ships openly as an estimate.
    """
    src = """
class Settings(BaseSettings):
    LLM_COST_PER_ANALYSIS_USD: float = 0.0002
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30


class Report(BaseModel):
    readiness_score: float = 0.72
"""
    found = prov._check_schema_defaults("config.py", src)
    assert _rules(found) == {"R7"}
    assert "Report.readiness_score" in found[0].snippet


def test_a_class_constant_is_not_a_declared_field():
    """A bare class-level assignment is a constant, out of scope for the reason
    module scope is: naming one is how this project declares a tuning input."""
    src = """
class Scorer:
    PROMOTION_THRESHOLD = 0.70
    MAX_SCORE = 100
"""
    assert prov._check_schema_defaults("x.py", src) == []
