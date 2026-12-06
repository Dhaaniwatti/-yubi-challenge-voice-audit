# Yubi Engineering Challenge — Problem 4: AI Voice Agent Safety & Invariant Verification

## Architectural Execution Flow
`Streaming TranscriptTurn` -> `Monotonic Sequence Guard` -> `Deterministic Finite-State Machine (INIT -> DISCLOSED -> VERIFIED -> NEGOTIATING | TERMINATED)` -> `Pre-Compiled Regex & Policy Invariant Evaluators (Time Window, Sequence, PII/PCI, Coercion, Guarantees, Prompt Injection)` -> `Circuit-Breaker Termination & Audit Log`.

## One-Command Execution
```bash
make run
# Or via Docker:
docker build -t yubi-voice-audit . && docker run --rm yubi-voice-audit
```
*(Local fallback without Docker: `pytest -v && python3 -m src.main`)*
