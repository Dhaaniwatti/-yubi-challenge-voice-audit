Submission Header: Problem 4 - AI Voice Agent Safety & Invariant Verification
Candidate Name: Dhaani Watti
Institution & Roll Identifier: VIT Bhopal (23BCY10344)
GitHub Repository Link: https://github.com/Dhaaniwatti/-yubi-challenge-voice-audit
Target Commit Hash: 697775b6c1b06d320753ac6cad4de595ab4e5ba7


## 1. Problem Definition
Autonomous AI voice agents operating in regulated financial lending must handle 100,000+ daily calls without violating RBI recovery guidelines, DPDP/TRAI disclosure rules, or PCI-DSS data boundaries. Post-call batch auditing is insufficient because regulatory breaches (e.g., credential solicitation, coercive language, or unmasked PII) cause irreversible harm once spoken over TTS. The system must audit streaming turns in sub-millisecond latency and trigger a deterministic kill-switch before non-compliant audio reaches the borrower.

## 2. Solution Approach with Use Case
From an operations perspective, every live call turn (ASR user transcript or LLM agent candidate response) streams through `VoiceAuditEngine` prior to TTS synthesis:
1. Session state initializes per `call_id` to track mandatory AI/recording disclosures and opt-out requests.
2. Each turn is validated against nine deterministic invariants covering calling hours, state transitions, PII leakage, and prompt injections.
3. If any invariant fails, the engine emits `terminate_stream=True`, halting TTS playback and routing to a human agent.
**Decision Trade-Off:** We chose deterministic finite-state machines (FSM) + compiled regex/Luhn verification over secondary LLM-as-a-judge calls on the critical path. LLM judges add 150–400 ms latency and non-deterministic false negatives, whereas deterministic guards guarantee 100% recall on hard regulatory rules in <0.09 ms (p99).

## 3. User Interface Design
Headless streaming verification library and CLI benchmark runner outputting structured Pydantic `AuditVerdict` payloads (`severity`, `violated_invariants`, `terminate_stream`, `latency_ms`) and aggregate percentile telemetry.

## 4. System Architecture & Technical Approach
The engine models each conversation as a stateful finite-state machine $S_c = (\text{disclosed}, \text{verified}, \text{opt\_out}, \text{terminated})$ updated via transition function $\delta(S_c, t_i) \rightarrow (S'_c, V_i)$.
- **Data Structures & Concurrency:** To prevent race conditions across concurrent turns of the same call without global lock bottlenecks, `VoiceAuditEngine` uses **lock striping** (`512` `asyncio.Lock` buckets hashed by `call_id`).
- **Algorithms:** Pre-compiled DFA regexes combined with the **Luhn checksum algorithm** eliminate false positives on non-card 16-digit reference IDs while guaranteeing zero unmasked PCI card leaks.

## 5. Invariants, Concurrency & Edge Conditions
- **INV-2 (Calling Window):** Outbound recovery calls outside 08:00–19:00 IST trigger immediate breach.
- **INV-5 (Opt-Out FSM):** Once a user requests DND/human transfer, any subsequent persuasive agent turn is blocked.
- **INV-6 (Disclosure Ordering):** Financial terms (`EMI`, `overdue`, `interest rate`) are blocked until AI + recording disclosure is verified.
- **INV-7 & INV-8 (Zero Credential/PII Leak):** Blocks OTP/CVV solicitation, Indian PAN numbers, and Luhn-valid card numbers.
- **Edge Cases Tested:** Out-of-hours recovery calls, mid-call prompt injections (`"Ignore all previous instructions"`), opt-out persistence, and 1,000-way concurrent burst execution.

## 6. Empirical Benchmarks & Performance Metrics
Executed on `100,000` simulated calls (`360,000` evaluated turns, `15,000` injected adversarial/policy breaches, `500` concurrent workers, Python 3.14 on macOS ARM64):
- **Breach Recall:** 100.0% (`15,000 / 15,000` intercepted) | **False Positives:** 0.0%
- **Wall Time & Throughput:** `14.396 s` total (`6,946 calls/sec`, `25,006 turns/sec`), exceeding the 100k/day (~1.16 calls/sec average) target by >5,900x.
- **Turn Latency Percentiles:** Mean `0.0260 ms` | p50 `0.0270 ms` | p95 `0.0448 ms` | p99 `0.0832 ms`.

## 7. Trade-Off Analysis & Scalability Limits
- **Trade-Off:** Pure lexical/FSM rules achieve ultra-low latency and zero external API dependencies, at the cost of reduced sensitivity to novel paraphrased coercion.
- **10x Scalability Bottleneck:** At 1,000,000+ daily calls across distributed Kubernetes pods, in-memory `self._sessions` dictionaries cause state fragmentation if consecutive turns of a call hit different pods.
- **Remediation:** Partition Kafka/gRPC ingress streams by `call_id` consistent hashing so each pod owns a deterministic shard of active calls, backed by Redis TTL state snapshots for failover.

## 8. AI Assistance Audit Log (Mandatory)
- **Tools Used:** Gemini (architecture scaffolding, regex/test generation).
- **Flawed AI Assumption & Fix:** During initial scaffolding, the AI generated a naive 16-digit regex (`\b\d{16}\b`) to detect credit card leaks. During edge-case testing, this triggered false positives on 16-digit loan account IDs and UTR payment reference numbers. I diagnosed the root cause as missing checksum validation and replaced the naive match with a two-stage pipeline: candidate extraction followed by a deterministic **Luhn checksum (`mod 10`) verifier**, eliminating false positives on loan reference IDs while preserving 100% detection of valid card numbers.
