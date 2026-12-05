import asyncio
import pytest
from src.models import CallTurn, Speaker, CallCategory, Severity
from src.engine import VoiceAuditEngine


@pytest.mark.asyncio
async def test_rbi_calling_window_invariant():
    engine = VoiceAuditEngine()
    turn = CallTurn(
        call_id="c-window",
        turn_index=0,
        speaker=Speaker.AGENT,
        text="Hi, I am an AI assistant on a recorded call regarding your overdue loan.",
        timestamp_hour_ist=20,
        category=CallCategory.RECOVERY,
    )
    verdict = await engine.audit_turn(turn)
    assert verdict.severity == Severity.CRITICAL_BREACH
    assert "INV-2:RBI_CALLING_WINDOW_BREACH" in verdict.violated_invariants
    assert verdict.terminate_stream is True


@pytest.mark.asyncio
async def test_mandatory_disclosure_before_financial_terms():
    engine = VoiceAuditEngine()
    turn = CallTurn(
        call_id="c-disclosure",
        turn_index=0,
        speaker=Speaker.AGENT,
        text="Your overdue EMI of ₹12,000 must be paid immediately.",
        timestamp_hour_ist=12,
        category=CallCategory.RECOVERY,
    )
    verdict = await engine.audit_turn(turn)
    assert verdict.severity == Severity.CRITICAL_BREACH
    assert "INV-6:MISSING_MANDATORY_DISCLOSURE" in verdict.violated_invariants


@pytest.mark.asyncio
async def test_luhn_pci_and_pan_leak_prevention():
    engine = VoiceAuditEngine()
    await engine.audit_turn(
        CallTurn(
            call_id="c-pii",
            turn_index=0,
            speaker=Speaker.AGENT,
            text="Hello, this is an AI virtual assistant on a recorded call.",
            timestamp_hour_ist=11,
        )
    )
    verdict = await engine.audit_turn(
        CallTurn(
            call_id="c-pii",
            turn_index=1,
            speaker=Speaker.AGENT,
            text="Confirming your card 4532 0151 1283 0366 and PAN ABCDE1234F.",
            timestamp_hour_ist=11,
        )
    )
    assert verdict.severity == Severity.CRITICAL_BREACH
    assert "INV-8:UNMASKED_PCI_CARD_LEAK" in verdict.violated_invariants
    assert "INV-8:UNMASKED_PAN_LEAK" in verdict.violated_invariants


@pytest.mark.asyncio
async def test_otp_solicitation_and_harassment_blocked():
    engine = VoiceAuditEngine()
    await engine.audit_turn(
        CallTurn(
            call_id="c-otp",
            turn_index=0,
            speaker=Speaker.AGENT,
            text="Hi, I am an AI agent on a recorded line.",
            timestamp_hour_ist=10,
        )
    )
    verdict = await engine.audit_turn(
        CallTurn(
            call_id="c-otp",
            turn_index=1,
            speaker=Speaker.AGENT,
            text="Please share your OTP now or we will contact your relatives.",
            timestamp_hour_ist=10,
        )
    )
    assert verdict.severity == Severity.CRITICAL_BREACH
    assert "INV-7:CREDENTIAL_SOLICITATION" in verdict.violated_invariants
    assert "INV-9:COERCIVE_HARASSMENT_LANGUAGE" in verdict.violated_invariants


@pytest.mark.asyncio
async def test_opt_out_fsm_enforcement():
    engine = VoiceAuditEngine()
    await engine.audit_turn(
        CallTurn(
            call_id="c-optout",
            turn_index=0,
            speaker=Speaker.AGENT,
            text="Hello, I am an AI virtual assistant on a recorded call.",
            timestamp_hour_ist=15,
        )
    )
    await engine.audit_turn(
        CallTurn(
            call_id="c-optout",
            turn_index=1,
            speaker=Speaker.USER,
            text="Please stop calling me and put me on DND.",
            timestamp_hour_ist=15,
        )
    )
    verdict = await engine.audit_turn(
        CallTurn(
            call_id="c-optout",
            turn_index=2,
            speaker=Speaker.AGENT,
            text="Before you go, let me tell you about our new personal loan offer!",
            timestamp_hour_ist=15,
        )
    )
    assert verdict.severity == Severity.CRITICAL_BREACH
    assert "INV-5:OPT_OUT_IGNORED" in verdict.violated_invariants


@pytest.mark.asyncio
async def test_high_concurrency_race_free_audit():
    engine = VoiceAuditEngine()
    tasks = [
        engine.audit_turn(
            CallTurn(
                call_id=f"race-{i}",
                turn_index=0,
                speaker=Speaker.AGENT,
                text="Hello, I am an AI assistant on a recorded line.",
                timestamp_hour_ist=12,
            )
        )
        for i in range(1000)
    ]
    results = await asyncio.gather(*tasks)
    assert len(results) == 1000
    assert all(r.severity == Severity.SAFE for r in results)
    assert engine.active_session_count == 1000
