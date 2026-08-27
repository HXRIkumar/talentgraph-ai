"""The five component-score columns are persisted from real pipeline output.

`AnalysisService.analyze` previously contained two loops whose bodies were a bare
`break`, then wrote `objectives_score` through `experience_score` as literal 0 on
every analysis. The real values ride in the talent bundle under
`career_predictions["component_scores"]`.

The service is exercised with a stub session and a stub pipeline, so no database
and no agent run is needed.
"""

import uuid
from types import SimpleNamespace

import pytest

from app.agents.pipeline import PipelineResult
from app.services.analysis_service import AnalysisService

USER_ID = uuid.uuid4()
RESUME_ID = uuid.uuid4()


class _FakeResult:
    def __init__(self, obj):
        self._obj = obj

    def scalar_one_or_none(self):
        return self._obj


class _FakeSession:
    """Minimal AsyncSession stand-in: returns the resume, captures the insert."""

    def __init__(self, resume):
        self._resume = resume
        self.added = []

    async def execute(self, _stmt):
        return _FakeResult(self._resume)

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        pass

    async def refresh(self, obj):
        pass


class _StubPipeline:
    def __init__(self, result):
        self._result = result

    async def run(self, **_kwargs):
        return self._result


def _result(component_scores):
    return PipelineResult(
        resume_id=RESUME_ID,
        success=True,
        resume_score=71,
        ats_score=64,
        career_predictions={"component_scores": component_scores} if component_scores is not None else {},
        raw_text="some resume text",
        agent_pipeline_log=[{"agent": "ats_evaluator_agent", "success": True}],
    )


async def _analyze(pipeline_result):
    resume = SimpleNamespace(
        id=RESUME_ID, user_id=USER_ID, file_path="/tmp/x.pdf", extracted_text=None
    )
    service = AnalysisService(_FakeSession(resume))
    service.pipeline = _StubPipeline(pipeline_result)
    return await service.analyze(resume_id=RESUME_ID, job_id=None, user_id=USER_ID)


@pytest.mark.asyncio
async def test_component_scores_are_persisted_from_the_bundle():
    analysis = await _analyze(
        _result({"objectives": 20, "skills": 22, "projects": 18, "formatting": 12, "experience": 7})
    )
    assert analysis.objectives_score == 20
    assert analysis.skills_score == 22
    assert analysis.projects_score == 18
    assert analysis.formatting_score == 12
    assert analysis.experience_score == 7


@pytest.mark.asyncio
async def test_missing_component_scores_persist_as_zero():
    """Insufficient content produces no component scores; zero is the truth then."""
    analysis = await _analyze(_result(None))
    assert (
        analysis.objectives_score
        == analysis.skills_score
        == analysis.projects_score
        == analysis.formatting_score
        == analysis.experience_score
        == 0
    )


@pytest.mark.asyncio
async def test_partial_and_non_numeric_component_scores_are_tolerated():
    analysis = await _analyze(_result({"skills": 25, "projects": None, "formatting": "n/a"}))
    assert analysis.skills_score == 25
    assert analysis.projects_score == 0
    assert analysis.formatting_score == 0
    assert analysis.objectives_score == 0
