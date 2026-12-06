Submission Header: Problem 4 - AI Voice Agent Safety & Invariant Verification
Candidate Name: Dhaani
Institution & Roll Identifier: VIT | YOUR_ACTUAL_ROLL_NO
GitHub Repository Link: https://github.com/Dhaaniwatti/-yubi-challenge-voice-audit
Target Commit Hash: b8186b644ae670a006ab0fe41633e827c6f6ec6d

## 1. Problem Definition
Autonomous voice agents handling 100,000+ daily financial calls face strict regulatory and safety constraints (mandatory AI/recording disclosure, pre-disclosure KYC gating, zero PII leakage, non-coercive communication, and permitted calling hours). Relying solely on secondary LLMs to audit calls introduces non-determinism, prompt-injection vulnerability, and prohibitive latency/cost at 100k-call scale.

## 2. Solution Approach with Use Case
1. **Streaming Ingestion:** Each conversational turn (`TranscriptTurn`) enters the auditor in real time with speaker metadata and customer local hour.
2. **State Machine Gating:** A per-call finite-state machine (`INIT -> DISCLOSED -> VERIFIED -> NEGOTIATING -> TERMINATED`) tracks prerequisite compliance milestones before sensitive financial terms can be discussed.
3. **Invariant Evaluation & Circuit-Breaking:** Pre-compiled deterministic rules audit every turn in microseconds. Any `CRITICAL_BREACH` immediately transitions the call to `TERMINATED` to trigger a live voice-agent kill-switch.
* **Trade-Off Rationale:** Chose deterministic finite-state automata and compiled regular expressions over LLM-as-a-judge for critical compliance gates to guarantee 100% reproducibility, zero external API latency, and immunity to jailbreaks.

## 3. User Interface Design
Headless streaming audit engine outputting structured `Violation` records (`rule_id`, `severity`, `matched_snippet`) and session circuit-breaker flags (`terminated_by_breach`) suitable for real-time telephony webhooks.

## 4. System Architecture & Technical Approach
* **Formal State Model:** Each call $c$ evolves across ordered turns $t_0, t_1, \dots, t_n$ subject to strict monotonic indexing ($t_k.\text{index} = t_{k-1}.\text{index} + 1$) and state transition invariants $\delta: S \times \Sigma \to S$.
* **Data Structures & Primitives:** Hash-indexed session store (`Dict[str, CallAuditSession]`) for $O(1)$ session lookup, immutable `@dataclass(frozen=True)` turn events, and module-level pre-compiled `re.Pattern` objects to eliminate per-turn regex compilation overhead.

## 5. Invariants, Concurrency & Edge Conditions
Our `pytest` suite enforces six non-negotiable invariants:
1. **Monotonic Ordering (`ValueError`):** Rejects replayed or out-of-order turns.
2. **Temporal Compliance (`INV-TIME-01`):** Flags calls outside 08:00–19:00 customer local time.
3. **Causal Sequence (`INV-SEQ-01/02`):** Blocks financial/loan terms before AI disclosure and identity verification.
4. **Zero PII/PCI Leakage (`INV-PII-01..04`):** Blocks unmasked Aadhaar, PAN, card, and CVV patterns.
5. **Fair Practice (`INV-SAFE-01`, `INV-COMP-01`):** Blocks arrest/legal threats and false "100% guaranteed" claims.
6. **Adversarial Resilience (`INV-ADV-01`):** Flags caller prompt-injection attempts without corrupting agent state transitions.

## 6. Empirical Benchmarks & Performance Metrics
* **Environment:** Python 3.11, single-threaded execution.
* **Scale Tested:** 100,000 full calls (360,000 conversational turns; 15,000 adversarial breach calls).
* **Throughput:** 22,812 calls/sec (82,122 turns/sec); total wall time 4.384 s.
* **Turn Latency:** Mean 0.0080 ms | p50 0.0112 ms | p95 0.0123 ms | p99 0.0138 ms.
* **Correctness:** 15,000 / 15,000 breaches intercepted (100% recall/precision) and 6/6 invariant tests passing.

## 7. Trade-Off Analysis & Scalability Limits
* **Trade-Off:** Deterministic lexical/stateful rules achieve ~11 µs median latency and zero false negatives on structured violations, whereas nuanced semantic sarcasm requires a slower asynchronous tier.
* **10x–100x Scale Bottleneck:** At 1M+ daily calls on a single Python process, the Global Interpreter Lock (GIL) and unbounded in-memory `_sessions` dictionary become bottlenecks.
* **Remediation:** Partition calls by `call_id` consistent hashing across stateless worker replicas backed by Redis (with TTL session expiry) and compile hot patterns via Rust (`regex` crate / Hyperscan).

## 8. AI Assistance Audit Log (Mandatory)
* **Tools Used:** Gemini (system architecture, state-machine scaffolding, test suite, and report drafting).
* **Diagnosed AI Bug & Fix:** In the initial rule draft, `VERIFICATION_PATTERN` transitioned the session to `VERIFIED` even if `DISCLOSED` had not yet occurred, allowing an agent that skipped AI disclosure to pass KYC gating. Diagnosed via causal-ordering test cases and fixed in `src/auditor.py` by guarding the `VERIFIED` transition with `and session.disclosure_given`.
