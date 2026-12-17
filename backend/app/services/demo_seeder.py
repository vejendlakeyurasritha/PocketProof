from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.checklist import ChecklistRequirement
from app.models.collection import Collection, CollectionDocument
from app.models.document import Document, DocumentCategory
from app.models.reminder import Reminder
from app.models.task import Task, UserPreference
from app.services.document_ingest import ingest_document_bytes
from app.services.vector_store import delete_document_embeddings
from app.utils.dates import today_kolkata
from app.utils.security import safe_resolve_under

CATEGORIES_SEED: List[Dict[str, Any]] = [
    {
        "id": "cat-education",
        "name": "Education",
        "description": "Academic marksheets, degree certificates, bonafide letters, admission letters, and course completion certificates.",
        "translated_labels": {"en": "Education", "te": "విద్య", "hi": "शिक्षा"},
        "example_phrases": [
            "University semester examination marksheet and grade card",
            "Provisional degree certificate and convocation record",
            "College bonafide student certificate and admission allotment letter",
            "Online programming course completion certificate",
        ],
        "icon": "GraduationCap",
    },
    {
        "id": "cat-employment",
        "name": "Employment",
        "description": "Internship completion certificates, offer letters, experience letters, salary slips, and relieving documents.",
        "translated_labels": {"en": "Employment", "te": "ఉపాధి", "hi": "रोज़गार"},
        "example_phrases": [
            "Software engineering internship completion certificate",
            "Internship offer letter and appointment terms",
            "Previous employment experience and relieving certificate",
            "Monthly employee salary slip and pay statement",
        ],
        "icon": "Briefcase",
    },
    {
        "id": "cat-identity",
        "name": "Identity",
        "description": "Personal identification documents, student IDs, employee badges, passport records, and address proof cards.",
        "translated_labels": {"en": "Identity", "te": "గుర్తింపు", "hi": "पहचान"},
        "example_phrases": [
            "National identity card or citizen verification record",
            "University student identity card and enrollment ID",
            "Passport biodata page and photo identification proof",
        ],
        "icon": "IdCard",
    },
    {
        "id": "cat-financial",
        "name": "Financial",
        "description": "Bank statements, passbooks, Form 16 tax certificates, fee payment challans, and stipend transfer receipts.",
        "translated_labels": {"en": "Financial", "te": "ఆర్థిక", "hi": "वित्तीय"},
        "example_phrases": [
            "Monthly savings bank account statement with IFSC details",
            "Annual Form 16 tax deduction certificate",
            "College tuition fee payment receipt and bank challan",
        ],
        "icon": "Landmark",
    },
    {
        "id": "cat-healthcare",
        "name": "Healthcare",
        "description": "Hospital discharge summaries, consultation bills, diagnostic lab reports, pharmacy receipts, and vaccination certificates.",
        "translated_labels": {"en": "Healthcare", "te": "ఆరోగ్య సంరక్షణ", "hi": "स्वास्थ्य सेवा"},
        "example_phrases": [
            "Hospital inpatient bill and medical discharge summary",
            "Diagnostic blood test and pathology lab report",
            "Vaccination record and pharmacy prescription receipt",
        ],
        "icon": "HeartPulse",
    },
    {
        "id": "cat-insurance",
        "name": "Insurance",
        "description": "Health insurance policies, vehicle insurance schedules, life policy documents, and premium payment receipts.",
        "translated_labels": {"en": "Insurance", "te": "బీమా", "hi": "बीमा"},
        "example_phrases": [
            "Annual health insurance policy schedule and coverage terms",
            "Insurance premium renewal payment receipt",
            "Motor vehicle comprehensive insurance policy certificate",
        ],
        "icon": "ShieldCheck",
    },
    {
        "id": "cat-shopping",
        "name": "Shopping invoices",
        "description": "Electronics purchase bills, GST tax invoices, laptop receipts, warranty cards, and order confirmations.",
        "translated_labels": {"en": "Shopping invoices", "te": "కొనుగోలు బిల్లులు", "hi": "खरीद रसीदें"},
        "example_phrases": [
            "Laptop computer GST tax invoice and purchase receipt",
            "Smartphone warranty card and serial number certificate",
            "Home appliance retail billing receipt",
        ],
        "icon": "Receipt",
    },
    {
        "id": "cat-vehicle",
        "name": "Vehicle documents",
        "description": "Vehicle registration certificates (RC), pollution under control (PUC) certificates, and driving permits.",
        "translated_labels": {"en": "Vehicle documents", "te": "వాహన పత్రాలు", "hi": "वाहन दस्तावेज़"},
        "example_phrases": [
            "Motor vehicle registration certificate RC record",
            "Pollution Under Control PUC emission test certificate",
            "Two-wheeler service bill and driving permit",
        ],
        "icon": "Car",
    },
    {
        "id": "cat-property",
        "name": "Property",
        "description": "Rental agreements, residential lease deeds, rent payment receipts, and hostel accommodation allotments.",
        "translated_labels": {"en": "Property", "te": "ఆస్తి / అద్దె", "hi": "संपत्ति / किराया"},
        "example_phrases": [
            "11-month residential house rental lease agreement",
            "Monthly landlord rent payment receipt",
            "Hostel room allotment and housing clearance letter",
        ],
        "icon": "Home",
    },
    {
        "id": "cat-government",
        "name": "Government certificates",
        "description": "Income certificates, caste/community certificates, domicile certificates, and municipal birth/residence records.",
        "translated_labels": {"en": "Government certificates", "te": "ప్రభుత్వ ధృవపత్రాలు", "hi": "सरकारी प्रमाण पत्र"},
        "example_phrases": [
            "Annual family income certificate issued by revenue office",
            "Domicile and local residence certificate",
            "Community and caste verification certificate",
        ],
        "icon": "FileBadge",
    },
    {
        "id": "cat-personal",
        "name": "Personal documents",
        "description": "Personal declarations, recommendation letters, club memberships, and travel itineraries.",
        "translated_labels": {"en": "Personal documents", "te": "వ్యక్తిగత పత్రాలు", "hi": "व्यक्तिगत दस्तावेज़"},
        "example_phrases": [
            "Faculty letter of recommendation for graduate studies",
            "Personal declaration and emergency contact record",
        ],
        "icon": "UserCheck",
    },
    {
        "id": "cat-other",
        "name": "Other",
        "description": "Utility bills, electricity consumption statements, and general administrative notices.",
        "translated_labels": {"en": "Other", "te": "ఇతర", "hi": "अन्य"},
        "example_phrases": [
            "Monthly household electricity consumption utility bill",
            "Internet broadband monthly billing statement",
        ],
        "icon": "Folder",
    },
]

CHECKLISTS_SEED: List[Dict[str, Any]] = [
    {
        "id": "task-scholarship",
        "task_name": "Scholarship Application",
        "task_description": "Apply for a merit-cum-means student scholarship requiring identity, academic marksheet, valid income proof, bank passbook, bonafide letter, and fee receipt.",
        "translated_labels": {
            "en": "Scholarship Application",
            "te": "స్కాలర్‌షిప్ దరఖాస్తు",
            "hi": "छात्रवृत्ति आवेदन",
        },
        "source_reference": "Fictional Demonstration Checklist (State Merit Scholarship Sample)",
        "checklist_version": "2026.1",
        "requirements": [
            {
                "id": "req-sch-id",
                "requirement_name": "Identity Proof",
                "requirement_description": "Government or institutional photo identity verification document.",
                "accepted_document_types": ["Identity Proof"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-sch-marks",
                "requirement_name": "Academic Marksheet",
                "requirement_description": "Latest university semester examination marksheet or grade card.",
                "accepted_document_types": ["Academic Marksheet"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-sch-income",
                "requirement_name": "Income Certificate",
                "requirement_description": "Current annual family income certificate issued within validity period.",
                "accepted_document_types": ["Income Certificate"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-sch-bank",
                "requirement_name": "Bank Account Document",
                "requirement_description": "Bank statement or passbook showing account holder name and IFSC.",
                "accepted_document_types": ["Bank Statement / Passbook"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-sch-bonafide",
                "requirement_name": "Bonafide Certificate",
                "requirement_description": "Current enrollment bonafide student certificate from college.",
                "accepted_document_types": ["Bonafide Certificate"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-sch-admission",
                "requirement_name": "Admission / Fee Receipt",
                "requirement_description": "College admission letter or tuition fee payment receipt.",
                "accepted_document_types": ["College Admission Letter", "Purchase Invoice"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-sch-caste",
                "requirement_name": "Category / Community Certificate",
                "requirement_description": "Optional community certificate if applying under reserved category.",
                "accepted_document_types": ["Caste / Community Certificate"],
                "required_or_optional": "optional",
                "validity_requirement": "any",
            },
        ],
    },
    {
        "id": "task-college-admission",
        "task_name": "College Admission",
        "task_description": "Submit documents for university or postgraduate college admission verification.",
        "translated_labels": {
            "en": "College Admission",
            "te": "కళాశాల ప్రవేశం",
            "hi": "कॉलेज प्रवेश",
        },
        "source_reference": "Fictional Demonstration Checklist (University Admission Desk)",
        "checklist_version": "2026.1",
        "requirements": [
            {
                "id": "req-col-adm",
                "requirement_name": "Provisional Admission Letter",
                "requirement_description": "Seat allotment or admission offer letter from the institution.",
                "accepted_document_types": ["College Admission Letter"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-col-marks",
                "requirement_name": "Qualifying Academic Marksheet",
                "requirement_description": "Final semester marksheet or consolidated transcript.",
                "accepted_document_types": ["Academic Marksheet", "Degree Certificate"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-col-id",
                "requirement_name": "Photo Identity Proof",
                "requirement_description": "Valid photo identity card.",
                "accepted_document_types": ["Identity Proof"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-col-domicile",
                "requirement_name": "Domicile / Residence Certificate",
                "requirement_description": "Optional state residence certificate for home-state quota.",
                "accepted_document_types": ["Domicile / Residence Certificate"],
                "required_or_optional": "optional",
                "validity_requirement": "any",
            },
        ],
    },
    {
        "id": "task-internship-onboarding",
        "task_name": "Internship Onboarding",
        "task_description": "Prepare student documents required to join a summer engineering internship.",
        "translated_labels": {
            "en": "Internship Onboarding",
            "te": "ఇంటర్న్‌షిప్ చేరిక",
            "hi": "इंटर्नशिप ऑनबोर्डिंग",
        },
        "source_reference": "Fictional Demonstration Checklist (Campus Placement Cell)",
        "checklist_version": "2026.1",
        "requirements": [
            {
                "id": "req-int-offer",
                "requirement_name": "Signed Internship Offer Letter",
                "requirement_description": "Official offer letter specifying start date and stipend.",
                "accepted_document_types": ["Internship Offer Letter"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-int-bonafide",
                "requirement_name": "College Bonafide / NOC",
                "requirement_description": "Bonafide student status confirmation from university.",
                "accepted_document_types": ["Bonafide Certificate"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-int-id",
                "requirement_name": "Identity Card",
                "requirement_description": "Valid photo identity card.",
                "accepted_document_types": ["Identity Proof"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-int-bank",
                "requirement_name": "Bank Account Details",
                "requirement_description": "Bank passbook or statement for stipend credit.",
                "accepted_document_types": ["Bank Statement / Passbook"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
        ],
    },
    {
        "id": "task-employment-onboarding",
        "task_name": "Employment Onboarding",
        "task_description": "Prepare background verification and HR joining documents for a new full-time job.",
        "translated_labels": {
            "en": "Employment Onboarding",
            "te": "ఉద్యోగ చేరిక పత్రాలు",
            "hi": "नौकरी जॉइनिंग दस्तावेज़",
        },
        "source_reference": "Fictional Demonstration Checklist (HR Joining Kit)",
        "checklist_version": "2026.1",
        "requirements": [
            {
                "id": "req-emp-id",
                "requirement_name": "Identity Proof",
                "requirement_description": "Valid photo identification proof.",
                "accepted_document_types": ["Identity Proof"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-emp-deg",
                "requirement_name": "Degree / Academic Qualification",
                "requirement_description": "University degree certificate or final marksheet.",
                "accepted_document_types": ["Degree Certificate", "Academic Marksheet"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-emp-exp",
                "requirement_name": "Previous Experience / Internship Proof",
                "requirement_description": "Experience letter or internship completion certificate.",
                "accepted_document_types": ["Experience Certificate", "Internship Completion Certificate"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-emp-pay",
                "requirement_name": "Recent Salary Slip / Form 16",
                "requirement_description": "Previous payslip or tax summary.",
                "accepted_document_types": ["Salary Slip", "Tax / Form 16 Document"],
                "required_or_optional": "optional",
                "validity_requirement": "any",
            },
            {
                "id": "req-emp-bank",
                "requirement_name": "Bank Account Statement",
                "requirement_description": "Bank details for salary account setup.",
                "accepted_document_types": ["Bank Statement / Passbook"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
        ],
    },
    {
        "id": "task-insurance-reimbursement",
        "task_name": "Insurance Reimbursement",
        "task_description": "Compile medical bills, lab reports, and policy records for a health insurance claim reimbursement.",
        "translated_labels": {
            "en": "Insurance Reimbursement",
            "te": "బీమా రీయింబర్స్‌మెంట్",
            "hi": "बीमा प्रतिपूर्ति दावा",
        },
        "source_reference": "Fictional Demonstration Checklist (Health Claim Desk)",
        "checklist_version": "2026.1",
        "requirements": [
            {
                "id": "req-ins-policy",
                "requirement_name": "Active Health Insurance Policy",
                "requirement_description": "Current policy schedule showing active coverage.",
                "accepted_document_types": ["Insurance Policy"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-ins-bill",
                "requirement_name": "Itemized Hospital / Medical Bill",
                "requirement_description": "Hospital consultation or inpatient billing invoice.",
                "accepted_document_types": ["Hospital / Medical Bill"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-ins-lab",
                "requirement_name": "Diagnostic / Lab Report",
                "requirement_description": "Supporting pathology or diagnostic reports.",
                "accepted_document_types": ["Vaccination / Lab Report"],
                "required_or_optional": "optional",
                "validity_requirement": "any",
            },
            {
                "id": "req-ins-bank",
                "requirement_name": "Bank Account Proof for Payout",
                "requirement_description": "Bank statement with IFSC for claim settlement.",
                "accepted_document_types": ["Bank Statement / Passbook"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
        ],
    },
    {
        "id": "task-hostel-admission",
        "task_name": "Hostel Admission",
        "task_description": "Required student records for campus hostel room allotment.",
        "translated_labels": {
            "en": "Hostel Admission",
            "te": "హాస్టల్ ప్రవేశం",
            "hi": "छात्रावास प्रवेश",
        },
        "source_reference": "Fictional Demonstration Checklist (Student Hostel Office)",
        "checklist_version": "2026.1",
        "requirements": [
            {
                "id": "req-hos-adm",
                "requirement_name": "College Admission / Bonafide",
                "requirement_description": "Proof of current academic enrollment.",
                "accepted_document_types": ["College Admission Letter", "Bonafide Certificate"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-hos-id",
                "requirement_name": "Identity Proof",
                "requirement_description": "Valid student or citizen identity card.",
                "accepted_document_types": ["Identity Proof"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-hos-med",
                "requirement_name": "Vaccination / Medical Fitness Record",
                "requirement_description": "Immunization or basic health clearance report.",
                "accepted_document_types": ["Vaccination / Lab Report"],
                "required_or_optional": "optional",
                "validity_requirement": "any",
            },
        ],
    },
    {
        "id": "task-vehicle-renewal",
        "task_name": "Vehicle Insurance Renewal",
        "task_description": "Documents required to renew motor vehicle insurance and verify compliance.",
        "translated_labels": {
            "en": "Vehicle Insurance Renewal",
            "te": "వాహన బీమా పునరుద్ధరణ",
            "hi": "वाहन बीमा नवीनीकरण",
        },
        "source_reference": "Fictional Demonstration Checklist (Motor Renewal)",
        "checklist_version": "2026.1",
        "requirements": [
            {
                "id": "req-veh-rc",
                "requirement_name": "Vehicle Registration Certificate (RC)",
                "requirement_description": "Registration certificate showing chassis and engine details.",
                "accepted_document_types": ["Vehicle Registration / PUC"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-veh-pol",
                "requirement_name": "Previous Vehicle Insurance Policy",
                "requirement_description": "Expiring or active vehicle insurance policy schedule.",
                "accepted_document_types": ["Insurance Policy"],
                "required_or_optional": "required",
                "validity_requirement": "any",
            },
            {
                "id": "req-veh-puc",
                "requirement_name": "Valid PUC Certificate",
                "requirement_description": "Pollution Under Control emission check certificate.",
                "accepted_document_types": ["Vehicle Registration / PUC"],
                "required_or_optional": "optional",
                "validity_requirement": "must_not_be_expired",
            },
        ],
    },
    {
        "id": "task-rental-docs",
        "task_name": "Rental Documentation",
        "task_description": "Tenant verification and lease folder for renting an apartment.",
        "translated_labels": {
            "en": "Rental Documentation",
            "te": "అద్దె పత్రాల తయారీ",
            "hi": "किराया दस्तावेज़ीकरण",
        },
        "source_reference": "Fictional Demonstration Checklist (Tenant Verification)",
        "checklist_version": "2026.1",
        "requirements": [
            {
                "id": "req-ren-id",
                "requirement_name": "Tenant Identity Proof",
                "requirement_description": "Valid government or work photo identification.",
                "accepted_document_types": ["Identity Proof"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-ren-agr",
                "requirement_name": "Rental Lease Agreement",
                "requirement_description": "Signed residential rental agreement.",
                "accepted_document_types": ["Rental Agreement"],
                "required_or_optional": "required",
                "validity_requirement": "must_not_be_expired",
            },
            {
                "id": "req-ren-emp",
                "requirement_name": "Employment / Income Proof",
                "requirement_description": "Salary slip or employment offer letter.",
                "accepted_document_types": ["Salary Slip", "Internship Offer Letter", "Experience Certificate"],
                "required_or_optional": "optional",
                "validity_requirement": "any",
            },
            {
                "id": "req-ren-rec",
                "requirement_name": "Recent Rent Receipt",
                "requirement_description": "Latest rent or security deposit payment receipt.",
                "accepted_document_types": ["Rent Payment Receipt"],
                "required_or_optional": "optional",
                "validity_requirement": "any",
            },
        ],
    },
]


def seed_reference_data(db: Session) -> None:
    """Idempotently seed categories, checklists, and default user preferences."""
    if not db.query(UserPreference).filter(UserPreference.id == 1).first():
        db.add(UserPreference(id=1, language="en", theme="light"))

    for cat in CATEGORIES_SEED:
        existing = db.query(DocumentCategory).filter(DocumentCategory.id == cat["id"]).first()
        if not existing:
            db.add(DocumentCategory(**cat))
        else:
            existing.name = cat["name"]
            existing.description = cat["description"]
            existing.translated_labels = cat["translated_labels"]
            existing.example_phrases = cat["example_phrases"]
            existing.icon = cat["icon"]

    for task_def in CHECKLISTS_SEED:
        existing_task = db.query(Task).filter(Task.id == task_def["id"]).first()
        if not existing_task:
            task = Task(
                id=task_def["id"],
                task_name=task_def["task_name"],
                task_description=task_def["task_description"],
                translated_labels=task_def["translated_labels"],
                source_reference=task_def["source_reference"],
                checklist_version=task_def["checklist_version"],
                is_custom=False,
            )
            db.add(task)
            db.flush()
            for req in task_def["requirements"]:
                db.add(
                    ChecklistRequirement(
                        id=req["id"],
                        task_id=task.id,
                        requirement_name=req["requirement_name"],
                        requirement_description=req["requirement_description"],
                        accepted_document_types=req["accepted_document_types"],
                        required_or_optional=req["required_or_optional"],
                        validity_requirement=req["validity_requirement"],
                        source_reference=task_def["source_reference"],
                    )
                )

    db.commit()


def seed_demo_documents(db: Session, grant_consent: bool = False, reset: bool = False) -> Dict[str, Any]:
    """Idempotently load synthetic demonstration documents through the real ingest pipeline."""
    settings = get_settings()
    seed_reference_data(db)

    if reset:
        demo_docs = db.query(Document).filter(Document.is_demo.is_(True)).all()
        for d in demo_docs:
            delete_document_embeddings(db, d.id, [c.id for c in d.chunks])
            try:
                p = safe_resolve_under(settings.documents_dir, d.stored_filename)
                if p.exists():
                    p.unlink()
            except ValueError:
                pass
            db.delete(d)
        db.commit()

    manifest_path = settings.synthetic_docs_dir / "manifest.json"
    if not manifest_path.exists():
        return {"loaded": 0, "skipped": 0, "message": "manifest.json not found. Run generate_demo_documents.py first."}

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    loaded = 0
    skipped = 0
    today = today_kolkata()

    for entry in manifest:
        doc_id = entry["doc_id"]
        if db.query(Document).filter(Document.id == doc_id).first():
            skipped += 1
            continue

        file_path = settings.synthetic_docs_dir / entry["relative_path"]
        if not file_path.exists():
            continue

        content = file_path.read_bytes()
        doc, _pii, _dup = ingest_document_bytes(
            db,
            entry["filename"],
            content,
            display_name=entry["display_name"],
            document_category=entry["category"],
            document_type=entry["document_type"],
            local_only=False,
            grant_consent=grant_consent,
            is_demo=True,
            document_id=doc_id,
        )
        # Apply structured synthetic metadata overrides cleanly (never upload date!)
        if entry.get("issue_date"):
            doc.issue_date = dt.date.fromisoformat(entry["issue_date"])
        if entry.get("expiry_date"):
            doc.expiry_date = dt.date.fromisoformat(entry["expiry_date"])
        if entry.get("issuer"):
            doc.issuer = entry["issuer"]
        if entry.get("owner_label"):
            doc.owner_label = entry["owner_label"]
        db.commit()

        # Auto-seed reminder for documents expiring within 45 days
        if doc.expiry_date and (doc.expiry_date - today).days <= 45:
            rem_date = max(today, doc.expiry_date - dt.timedelta(days=7))
            db.add(
                Reminder(
                    document_id=doc.id,
                    reminder_date=rem_date,
                    reminder_type="expiry_7d" if (doc.expiry_date - today).days <= 7 else "expiry_30d",
                    status="pending",
                    notes=f"Renewal check for {doc.display_name} (expires {doc.expiry_date.isoformat()}).",
                )
            )
            db.commit()
        loaded += 1

    # Seed a starter collection if empty
    if db.query(Collection).count() == 0:
        internship_docs = (
            db.query(Document)
            .filter(Document.id.in_(["DOC001", "DOC002", "DOC003"]))
            .all()
        )
        if internship_docs:
            col = Collection(
                collection_name="Summer 2025 Internship Dossier",
                description="Offer letter, completion certificate, and final project report.",
            )
            db.add(col)
            db.flush()
            for d in internship_docs:
                db.add(CollectionDocument(collection_id=col.id, document_id=d.id))
            db.commit()

    return {"loaded": loaded, "skipped": skipped, "total_in_manifest": len(manifest)}
