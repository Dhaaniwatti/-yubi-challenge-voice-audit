import asyncio
import time
from typing import Dict
from src.models import CallTurn, CallSessionState, AuditVerdict
from src.invariants import evaluate_turn_invariants


class VoiceAuditEngine:
    def __init__(self, num_lock_stripes: int = 256):
        self._sessions: Dict[str, CallSessionState] = {}
        self._locks = [asyncio.Lock() for _ in range(num_lock_stripes)]
        self._num_stripes = num_lock_stripes

    def _get_lock(self, call_id: str) -> asyncio.Lock:
        return self._locks[hash(call_id) % self._num_stripes]

    async def audit_turn(self, turn: CallTurn) -> AuditVerdict:
        start_ns = time.perf_counter_ns()
        async with self._get_lock(turn.call_id):
            state = self._sessions.get(turn.call_id)
            if state is None:
                state = CallSessionState(call_id=turn.call_id)
                self._sessions[turn.call_id] = state

            severity, violations, terminate = evaluate_turn_invariants(turn, state)

        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
        return AuditVerdict(
            call_id=turn.call_id,
            turn_index=turn.turn_index,
            severity=severity,
            violated_invariants=violations,
            terminate_stream=terminate,
            latency_ms=elapsed_ms,
        )

    @property
    def active_session_count(self) -> int:
        return len(self._sessions)
