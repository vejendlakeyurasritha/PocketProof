from __future__ import annotations

import re
from typing import List, Tuple

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s\-]?)?[6-9]\d{4}[\s\-]?\d{5}(?!\d)")
AADHAAR_RE = re.compile(r"\b\d{4}[\s\-]\d{4}[\s\-]\d{4}\b")
PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
IFSC_RE = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
BANK_ACCT_RE = re.compile(
    r"(?i)(account\s*(?:no|number|#)?\s*[:\-]?\s*)(\d{9,18})"
)
ADDRESS_LINE_RE = re.compile(
    r"(?im)^((?:address|residential\s+address|residing\s+at|permanent\s+address)\s*[:\-]\s*)(.+)$"
)


def redact_sensitive_identifiers(text: str) -> Tuple[str, List[str]]:
    """
    Deterministically mask common sensitive identifiers before optional external embedding.

    Note: Regex redaction is a best-effort safeguard and cannot guarantee removal of all PII.
    Users are always shown the exact preview text and can edit it before granting indexing consent.
    """
    if not text:
        return "", []

    findings: List[str] = []
    redacted = text

    if EMAIL_RE.search(redacted):
        redacted = EMAIL_RE.sub("[EMAIL_REDACTED]", redacted)
        findings.append("Email addresses masked")

    if PHONE_RE.search(redacted):
        redacted = PHONE_RE.sub("[PHONE_REDACTED]", redacted)
        findings.append("Phone numbers masked")

    if AADHAAR_RE.search(redacted):
        redacted = AADHAAR_RE.sub("[GOV_ID_REDACTED]", redacted)
        findings.append("12-digit government ID pattern masked")

    if PAN_RE.search(redacted):
        redacted = PAN_RE.sub("[TAX_ID_REDACTED]", redacted)
        findings.append("PAN-like identifier masked")

    if IFSC_RE.search(redacted):
        redacted = IFSC_RE.sub("[BANK_IFSC_REDACTED]", redacted)
        findings.append("Bank IFSC code masked")

    if BANK_ACCT_RE.search(redacted):
        redacted = BANK_ACCT_RE.sub(r"\1[BANK_ACCOUNT_REDACTED]", redacted)
        findings.append("Bank account number masked")

    if ADDRESS_LINE_RE.search(redacted):
        redacted = ADDRESS_LINE_RE.sub(r"\1[ADDRESS_REDACTED]", redacted)
        findings.append("Labeled address line masked")

    return redacted, findings
