"""Pydantic models for request/response validation."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Scenario(str, Enum):
    THROMBOSIS = "thrombosis"
    FIBROSIS = "fibrosis"


class ThrombosisPreset(str, Enum):
    ARTERIAL = "arterial"
    VENOUS = "venous"


class FibrosisPreset(str, Enum):
    LIVER = "liver"
    LUNG = "lung"
    KIDNEY = "kidney"


class RunMode(str, Enum):
    FAST = "fast"
    DEEP = "deep"


class MutationEntry(BaseModel):
    residue_number: int = Field(..., ge=1)
    wildtype: str = Field(..., min_length=1, max_length=3)
    mutant: str = Field(..., min_length=1, max_length=3)


class JobRequest(BaseModel):
    scenario: Scenario
    preset: str
    mode: RunMode
    mutations: list[MutationEntry] = Field(default_factory=list)


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class JobMeta(BaseModel):
    job_id: str
    status: JobStatus
    scenario: Scenario
    preset: str
    mode: RunMode
    progress: float = 0.0
    error: Optional[str] = None


class JobResult(BaseModel):
    job_id: str
    status: JobStatus
    scenario: Scenario
    preset: str
    mode: RunMode
    curves: dict = Field(default_factory=dict)
    metrics: dict = Field(default_factory=dict)
    drivers: list[dict] = Field(default_factory=list)
    mechanism_text: str = ""
    mutation_features: list[dict] = Field(default_factory=list)
    animation_params: dict = Field(default_factory=dict)
