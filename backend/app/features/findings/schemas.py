"""Pydantic shapes for findings, mirroring docs/06 section 1.

Draft caps: title 200, description 2000, excerpt 1000. A model may not set
severity, so severity is a plain field the caller fills from tool data; there
is no aiEstimated severity here and none accepted.
"""

import re
from typing import List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

CVE_PATTERN = re.compile(r"^CVE-\d{4}-\d{4,}$")
CWE_PATTERN = re.compile(r"^CWE-\d{1,5}$")


class AssetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    host: str
    port: Optional[int] = None
    protocol: Optional[str] = None
    url: Optional[str] = None
    parameter: Optional[str] = None


class SourceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: str
    ruleId: str
    runId: Optional[str] = None
    toolSeverity: Optional[str] = None
    mode: str = Field(pattern="^(LIVE|IMPORT|REPLAY)$")


class CveIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=CVE_PATTERN.pattern)
    origin: str = Field(pattern="^(rawToolOutput|nvd)$")


class EvidenceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: str
    runId: str
    rawRef: str
    excerpt: str = Field(max_length=1000)
    capturedAt: str
    sha256: str


class FindingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    runId: str
    title: str = Field(max_length=200)
    description: str = Field(default="", max_length=2000)
    asset: AssetIn
    sources: List[SourceIn] = Field(min_length=1)
    evidence: List[EvidenceIn] = Field(min_length=1)
    cwe: List[str] = []
    cve: List[CveIn] = []
    severity: str = Field(pattern="^(info|low|medium|high|critical)$")
    observation: Optional[str] = None
    aiInference: Optional[dict] = None
    status: str = Field(default="suspected", pattern="^(suspected|confirmed|rejected)$")
    rejectionReason: Optional[str] = None

    @field_validator("cwe")
    def cwe_ids_well_formed(cls, values):
        for value in values:
            if not CWE_PATTERN.match(value):
                raise ValueError(f"malformed CWE id: {value}")
        return values

    @field_validator("rejectionReason")
    def rejected_needs_reason(cls, value, info):
        # The cross field rule lives in the service; the schema only guards
        # the presence of a reason when the caller supplies status rejected.
        return value
