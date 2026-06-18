"""Pydantic request/response schemas for the talent-intelligence endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AdjacencyRequest(BaseModel):
    present_skills: list[str] = Field(..., description="Skills the person already has.")
    top_n: int = Field(15, ge=1, le=50)


class TrajectoryRequest(BaseModel):
    present_skills: list[str] = Field(..., description="Skills the person already has.")
    recent_title: str | None = Field(None, description="Most recent job title, if known.")
    top_n: int = Field(5, ge=1, le=20)


class SkillGraphRequest(BaseModel):
    present_skills: list[str]
    target_role: str | None = Field(None, description="Optional role to highlight missing skills for.")
    top_n: int = Field(15, ge=1, le=40, description="How many adjacent skills to include.")


class GraphNode(BaseModel):
    id: str
    label: str
    status: str          # "present" | "adjacent" | "missing"
    category: str = ""
    learn_probability: float | None = None


class GraphEdge(BaseModel):
    source: str
    target: str
    similarity: float
    edge_type: str = "similar"


class SkillGraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    provenance: str


class ProfileRequest(BaseModel):
    present_skills: list[str]
    recent_title: str | None = None
    resume_id: str | None = None
    top_roles: int = Field(5, ge=1, le=20)
    top_adjacent: int = Field(15, ge=1, le=50)


class ScoreRef(BaseModel):
    id: str
    kind: str
    label: str
    value: float
    horizon_months: int | None = None


class ProfileResponse(BaseModel):
    profile_id: str
    current_role: str
    scores: list[ScoreRef]      # each id is fetchable via /talent/explain/{id}
    data_provenance: str
