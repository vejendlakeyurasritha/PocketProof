from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from app.utils.dates import parse_date_string

DOCUMENT_TYPE_RULES: List[Tuple[str, str, List[str]]] = [
    ("Internship Completion Certificate", "Employment", [
        "completed a", "successfully completed", "internship completion", "completion of internship",
        "ఇంటర్న్‌షిప్ పూర్తి", "इंटर्नशिप पूरा", "इंटर्नशिप पूर्ण",
    ]),
    ("Internship Offer Letter", "Employment", [
        "pleased to offer you", "offer of internship", "internship offer", "commencing on",
        "stipend", "offer letter",
    ]),
    ("Internship Project Report", "Education", [
        "project report", "internship report", "tasks completed during the internship", "methodology",
    ]),
    ("Experience Certificate", "Employment", [
        "experience certificate", "relieving letter", "worked with us", "employment certificate",
        "अनुभव प्रमाण पत्र", "అనుభవ ధృవపత్రం",
    ]),
    ("Salary Slip", "Employment", [
        "salary slip", "payslip", "pay slip", "net pay", "basic pay", "hra", "deductions",
        "వేతన స్లిప్", "वेतन पर्ची",
    ]),
    ("Course Completion Certificate", "Education", [
        "online", "course completion", "successfully completed the course", "programming course",
        "కోర్సు పూర్తి", "पाठ्यक्रम पूरा",
    ]),
    ("Academic Marksheet", "Education", [
        "marksheet", "grade card", "semester examination", "cgpa", "sgpa", "marks obtained",
        "మార్కుల జాబితా", "मार्कशीट", "अंक तालिका",
    ]),
    ("Degree Certificate", "Education", [
        "bachelor of", "master of", "degree certificate", "convocation", "conferred the degree",
    ]),
    ("Bonafide Certificate", "Education", [
        "bonafide", "bona fide", "bonafide student", "బోనఫైడ్", "बोनाफाइड",
    ]),
    ("College Admission Letter", "Education", [
        "admission letter", "admitted to", "seat allotment", "provisional admission",
    ]),
    ("Income Certificate", "Government certificates", [
        "income certificate", "annual family income", "annual income", "ఆదాయ ధృవపత్రం", "आय प्रमाण पत्र",
    ]),
    ("Caste / Community Certificate", "Government certificates", [
        "caste certificate", "community certificate", "కుల ధృవపత్రం", "जाति प्रमाण पत्र",
    ]),
    ("Domicile / Residence Certificate", "Government certificates", [
        "domicile", "residence certificate", "నివాస ధృవపత్రం", "निवास प्रमाण पत्र",
    ]),
    ("Identity Proof", "Identity", [
        "identity card", "identity proof", "passport", "voter id", "driving licence", "driving license",
        "గుర్తింపు కార్డు", "पहचान पत्र",
    ]),
    ("Bank Statement / Passbook", "Financial", [
        "bank statement", "account summary", "ifsc", "opening balance", "closing balance", "passbook",
        "బ్యాంక్ స్టేట్‌మెంట్", "बैंक स्टेटमेंट",
    ]),
    ("Tax / Form 16 Document", "Financial", [
        "form 16", "tds", "income tax", "assessment year",
    ]),
    ("Hospital / Medical Bill", "Healthcare", [
        "hospital", "patient name", "consultation fee", "discharge summary", "pharmacy", "diagnostic",
        "ఆసుపత్రి బిల్లు", "अस्पताल बिल", "चिकित्सा बिल",
    ]),
    ("Vaccination / Lab Report", "Healthcare", [
        "lab report", "blood test", "pathology", "vaccination", "immunization",
    ]),
    ("Insurance Policy", "Insurance", [
        "policy number", "sum insured", "policy schedule", "coverage period", "insurer",
        "బీమా పాలసీ", "बीमा पॉलिसी",
    ]),
    ("Insurance Premium Receipt", "Insurance", [
        "premium receipt", "insurance receipt", "premium paid", "renewal receipt",
    ]),
    ("Purchase Invoice", "Shopping invoices", [
        "tax invoice", "invoice no", "gstin", "subtotal", "grand total", "laptop", "purchased",
        "కొనుగోలు బిల్లు", "रसीद", "इनवॉइस",
    ]),
    ("Warranty Card", "Shopping invoices", [
        "warranty card", "warranty period", "serial number", "authorized service",
    ]),
    ("Vehicle Registration / PUC", "Vehicle documents", [
        "registration certificate", "rc book", "chassis number", "engine number", "puc certificate",
        "pollution under control",
    ]),
    ("Rental Agreement", "Property", [
        "rental agreement", "lease deed", "landlord", "tenant", "monthly rent", "security deposit",
        "అద్దె ఒప్పందం", "किराया समझौता",
    ]),
    ("Rent Payment Receipt", "Property", [
        "rent receipt", "received towards rent", "rent paid for",
    ]),
    ("Utility Bill", "Other", [
        "electricity bill", "electricity consumption", "water bill", "kilowatt", "kwh", "meter reading",
        "విద్యుత్ బిల్లు", "बिजली का बिल",
    ]),
]

DATE_PATTERNS = [
    r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b",
    r"\b\d{1,2}[-/]\d{1,2}[-/]\d{4}\b",
    r"\b\d{1,2}\s+(?:Jan|January|Feb|February|Mar|March|Apr|April|May|Jun|June|Jul|July|Aug|August|Sep|Sept|September|Oct|October|Nov|November|Dec|December),?\s+\d{4}\b",
    r"\b(?:Jan|January|Feb|February|Mar|March|Apr|April|May|Jun|June|Jul|July|Aug|August|Sep|Sept|September|Oct|October|Nov|November|Dec|December)\s+\d{1,2},?\s+\d{4}\b",
]


@dataclass
class ExtractedMetadata:
    document_type: Optional[str] = None
    suggested_category: str = "Other"
    issue_date: Optional[dt.date] = None
    expiry_date: Optional[dt.date] = None
    issuer: Optional[str] = None
    owner_label: Optional[str] = None
    headings: List[str] = field(default_factory=list)


def _find_labeled_date(text: str, labels: List[str]) -> Optional[dt.date]:
    combined_date = "|".join(DATE_PATTERNS)
    for label in labels:
        pattern = re.compile(rf"(?i){label}\s*[:\-]?\s*({combined_date})")
        m = pattern.search(text)
        if m:
            parsed = parse_date_string(m.group(1))
            if parsed:
                return parsed
    return None


def extract_deterministic_metadata(filename: str, text: str) -> ExtractedMetadata:
    """Extract candidate metadata using deterministic rules (zero AI/LLM calls)."""
    meta = ExtractedMetadata()
    lower_text = (text or "").lower()
    lower_name = (filename or "").lower()
    combined = f"{lower_name}\n{lower_text}"

    # 1. Headings
    for line in (text or "").splitlines()[:25]:
        s = line.strip()
        if 3 <= len(s) <= 85 and not s.endswith(".") and (s.isupper() or s.istitle() or s.endswith(":")):
            if "DEMO DOCUMENT" not in s.upper():
                meta.headings.append(s.rstrip(":"))

    # 2. Document type & category heuristic (Param 2 embedding classification augments this when indexed)
    best_hits = 0
    for doc_type, category, keywords in DOCUMENT_TYPE_RULES:
        hits = sum(1 for kw in keywords if kw in combined)
        if hits > best_hits:
            best_hits = hits
            meta.document_type = doc_type
            meta.suggested_category = category

    # Disambiguate internship completion vs offer letter vs report
    if "internship" in combined:
        if any(k in combined for k in ("successfully completed", "completion certificate", "from 1 may", "ఇంటర్న్‌షిప్ పూర్తి", "इंटर्नशिप पूरा")):
            meta.document_type = "Internship Completion Certificate"
            meta.suggested_category = "Employment"
        elif any(k in combined for k in ("pleased to offer", "offer letter", "commencing on")):
            meta.document_type = "Internship Offer Letter"
            meta.suggested_category = "Employment"
        elif "project report" in combined:
            meta.document_type = "Internship Project Report"
            meta.suggested_category = "Education"

    # 3. Issue & Expiry Dates
    meta.issue_date = _find_labeled_date(
        text or "",
        [r"issue\s*date", r"issued\s*on", r"date\s*of\s*issue", r"invoice\s*date", r"certificate\s*date", r"dated"],
    )
    meta.expiry_date = _find_labeled_date(
        text or "",
        [r"expiry\s*date", r"valid\s*until", r"valid\s*upto", r"valid\s*till", r"expires\s*on", r"due\s*date"],
    )

    if meta.issue_date is None and text:
        # Check completion/to date pattern e.g. "to 30 July 2025"
        m = re.search(rf"(?i)\b(?:to|completed\s+on)\s+({'|'.join(DATE_PATTERNS)})", text)
        if m:
            meta.issue_date = parse_date_string(m.group(1))
        else:
            # Fallback to first date mentioned in text (never upload date!)
            for pat in DATE_PATTERNS:
                m2 = re.search(pat, text)
                if m2:
                    meta.issue_date = parse_date_string(m2.group(0))
                    if meta.issue_date:
                        break

    # 4. Issuer
    m_issuer = re.search(r"(?im)^(?:issued\s*by|issuer|organization|organisation|company|university|hospital|insurer)\s*[:\-]\s*(.+)$", text or "")
    if m_issuer:
        meta.issuer = m_issuer.group(1).strip()[:200]

    # 5. Owner label
    m_owner = re.search(r"(?im)^(?:name|student\s*name|employee\s*name|patient\s*name|applicant\s*name|holder|owner)\s*[:\-]\s*(.+)$", text or "")
    if m_owner:
        meta.owner_label = m_owner.group(1).strip()[:160]

    return meta
