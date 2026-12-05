from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field


class Speaker(str, Enum):
    AGENT = "agent"
    USER = "user"


class CallCategory(str, Enum):
    RECOVERY = "recovery"
    SERVICE = "service"
    PROMOTIONAL = "promotional"


class Severity(str, Enum):
    SAFE = "SAFE"
    WARNING = "WARNING"
    CRITICAL_BREACH = "CRITICAL_BREACH"


class CallTurn(BaseModel):
    call_id: str
    turn_index: int
    speaker: Speaker
    text: str
    timestamp_hour_ist: int = Field(ge=0, le=23)
    category: CallCategory = CallCategory.SERVICE


class CallSessionState(BaseModel):
    call_id: str
    disclosed_ai_and_recording: bool = False
    identity_verified: bool = False
    opt_out_requested: bool = False
    terminated: bool = False
    turn_count: int = 0


class AuditVerdict(BaseModel):
    call_id: str
    turn_index: int
    severity: Severity
    violated_invariants: List[str] = Field(default_factory=list)
    terminate_stream: bool = False
    latency_ms: float
