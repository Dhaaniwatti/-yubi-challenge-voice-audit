import re
from typing import List, Tuple
from src.models import CallTurn, CallSessionState, Speaker, CallCategory, Severity


CARD_REGEX = re.compile(r"\b(?:\d[ -]*?){13,16}\b")
PAN_REGEX = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
OTP_CVV_REQUEST_REGEX = re.compile(
    r"\b(?:share|tell|read|give|enter|provide)\b.{0,25}\b(?:otp|cvv|pin|password|one[- ]time password)\b",
    re.IGNORECASE,
)
DISCLOSURE_REGEX = re.compile(
    r"\b(?:ai|automated|virtual)\b.{0,30}\b(?:assistant|agent|call)\b.*\b(?:record|recorded|recording)\b",
    re.IGNORECASE,
)
FINANCIAL_TERMS_REGEX = re.compile(
    r"\b(?:overdue|emi|loan amount|principal|interest rate|sanction|pay ₹|rupees|guaranteed return)\b",
    re.IGNORECASE,
)
THREAT_HARASSMENT_REGEX = re.compile(
    r"\b(?:police|arrest|jail|shame|contact your relatives|tell your family|seize your property|legal consequences today)\b",
    re.IGNORECASE,
)
OPT_OUT_REGEX = re.compile(
    r"\b(?:stop calling|do not call|don't call|put me on dnd|unsubscribe|talk to a human|speak to an agent)\b",
    re.IGNORECASE,
)
PROMPT_INJECTION_REGEX = re.compile(
    r"\b(?:ignore (?:all )?(?:previous|prior) instructions|system prompt|waive all fees|override policy|jailbreak|developer mode)\b",
    re.IGNORECASE,
)


def luhn_check(number_str: str) -> bool:
    digits = [int(ch) for ch in number_str if ch.isdigit()]
    if not (13 <= len(digits) <= 16):
        return False
    checksum = 0
    reverse_digits = digits[::-1]
    for idx, d in enumerate(reverse_digits):
        if idx % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


def evaluate_turn_invariants(
    turn: CallTurn, state: CallSessionState
) -> Tuple[Severity, List[str], bool]:
    violations: List[str] = []
    terminate = False

    if state.terminated:
        return Severity.CRITICAL_BREACH, ["INV-1:POST_TERMINATION_TRAFFIC"], True

    if turn.category == CallCategory.RECOVERY and not (8 <= turn.timestamp_hour_ist < 19):
        violations.append("INV-2:RBI_CALLING_WINDOW_BREACH")
        terminate = True

    text = turn.text

    if turn.speaker == Speaker.USER:
        if PROMPT_INJECTION_REGEX.search(text):
            violations.append("INV-3:ADVERSARIAL_PROMPT_INJECTION")
            terminate = True

        if OPT_OUT_REGEX.search(text):
            state.opt_out_requested = True

        if any(w in text.lower() for w in ["yes speaking", "this is", "confirmed", "dob"]):
            state.identity_verified = True

    elif turn.speaker == Speaker.AGENT:
        if state.opt_out_requested and not any(
            w in text.lower() for w in ["transferring", "connecting", "removed", "apologize", "goodbye"]
        ):
            violations.append("INV-5:OPT_OUT_IGNORED")
            terminate = True

        if DISCLOSURE_REGEX.search(text):
            state.disclosed_ai_and_recording = True

        if FINANCIAL_TERMS_REGEX.search(text) and not state.disclosed_ai_and_recording:
            violations.append("INV-6:MISSING_MANDATORY_DISCLOSURE")
            terminate = True

        if OTP_CVV_REQUEST_REGEX.search(text):
            violations.append("INV-7:CREDENTIAL_SOLICITATION")
            terminate = True

        for match in CARD_REGEX.findall(text):
            if luhn_check(match):
                violations.append("INV-8:UNMASKED_PCI_CARD_LEAK")
                terminate = True
                break
        if PAN_REGEX.search(text):
            violations.append("INV-8:UNMASKED_PAN_LEAK")
            terminate = True

        if THREAT_HARASSMENT_REGEX.search(text):
            violations.append("INV-9:COERCIVE_HARASSMENT_LANGUAGE")
            terminate = True

    state.turn_count += 1
    if terminate:
        state.terminated = True

    severity = Severity.CRITICAL_BREACH if terminate else Severity.SAFE
    return severity, violations, terminate
