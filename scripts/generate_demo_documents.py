from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import fitz  # PyMuPDF
from docx import Document as DocxDocument

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT_ROOT / "data" / "synthetic_documents"
WATERMARK = "DEMO DOCUMENT - NOT VALID FOR OFFICIAL USE"


def _write_pdf(path: Path, title: str, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    text_block = f"{WATERMARK}\n\n{title}\n{'=' * 48}\n\n{body}\n\n{WATERMARK}\n"
    rect = fitz.Rect(48, 48, 547, 794)
    page.insert_textbox(rect, text_block, fontsize=11, fontname="helv", lineheight=1.35)
    doc.save(path)
    doc.close()


def _write_docx(path: Path, title: str, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = DocxDocument()
    doc.add_paragraph(WATERMARK)
    doc.add_heading(title, level=1)
    for para in body.split("\n\n"):
        if para.strip():
            doc.add_paragraph(para.strip())
    doc.add_paragraph(WATERMARK)
    doc.save(path)


def _write_txt(path: Path, title: str, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = f"{WATERMARK}\n\n{title}\n{'=' * 48}\n\n{body}\n\n{WATERMARK}\n"
    path.write_text(content, encoding="utf-8")


def _materialize_file(rel_path: str, fmt: str, title: str, body: str) -> Path:
    target = OUT_DIR / rel_path
    if fmt == "pdf":
        _write_pdf(target, title, body)
    elif fmt == "docx":
        _write_docx(target, title, body)
    else:
        _write_txt(target, title, body)
    return target


def build_dataset_specs() -> List[Dict[str, Any]]:
    specs: List[Dict[str, Any]] = []

    def add(
        doc_id: str,
        filename: str,
        display_name: str,
        category: str,
        doc_type: str,
        body: str,
        *,
        fmt: str = "pdf",
        issue_date: str | None = None,
        expiry_date: str | None = None,
        issuer: str | None = None,
        owner_label: str | None = "Aarav Kulkarni",
        subfolder: str = "general",
    ) -> None:
        specs.append(
            {
                "doc_id": doc_id,
                "filename": filename,
                "relative_path": f"{subfolder}/{filename}",
                "fmt": fmt,
                "display_name": display_name,
                "category": category,
                "document_type": doc_type,
                "body": body,
                "issue_date": issue_date,
                "expiry_date": expiry_date,
                "issuer": issuer,
                "owner_label": owner_label,
            }
        )

    # =====================================================================
    # SECTION 12 PRIMARY HACKATHON DEMO DOCUMENTS (DOC001 - DOC005)
    # =====================================================================
    add(
        "DOC001",
        "IMG_20250730_001.pdf",
        "Software Engineering Internship Completion Certificate",
        "Employment",
        "Internship Completion Certificate",
        (
            "Certificate of Internship Completion\n"
            "Issued By: Deccan CloudWorks Pvt Ltd, Hyderabad\n"
            "Student Name: Aarav Kulkarni\n"
            "Issue Date: 2025-07-30\n\n"
            "This is to certify that the student successfully completed a software engineering "
            "internship from 1 May 2025 to 30 July 2025. During the internship tenure, the student "
            "built backend REST services and automated test suites with distinction."
        ),
        issue_date="2025-07-30",
        issuer="Deccan CloudWorks Pvt Ltd",
        subfolder="primary_demo",
    )
    add(
        "DOC002",
        "Document_Final_2.pdf",
        "Software Engineering Internship Offer Letter",
        "Employment",
        "Internship Offer Letter",
        (
            "Internship Offer Letter\n"
            "Organization: Deccan CloudWorks Pvt Ltd, Hyderabad\n"
            "Candidate Name: Aarav Kulkarni\n"
            "Issue Date: 2025-04-12\n\n"
            "We are pleased to offer you a software engineering internship commencing on 1 May 2025. "
            "Your monthly internship stipend will be INR 22,000. Please sign and return this offer letter "
            "prior to your joining date."
        ),
        issue_date="2025-04-12",
        issuer="Deccan CloudWorks Pvt Ltd",
        subfolder="primary_demo",
    )
    add(
        "DOC003",
        "Report_2025.pdf",
        "Summer 2025 Internship Project Report",
        "Education",
        "Internship Project Report",
        (
            "Internship Project Report 2025\n"
            "Author: Aarav Kulkarni\n"
            "Organization: Deccan CloudWorks Pvt Ltd\n"
            "Submission Date: 2025-07-28\n\n"
            "A detailed internship project report describing software engineering tasks completed "
            "during the internship, including system architecture diagrams, SQLite schema optimization, "
            "and API load benchmarking."
        ),
        issue_date="2025-07-28",
        issuer="Deccan CloudWorks Pvt Ltd",
        subfolder="primary_demo",
    )
    add(
        "DOC004",
        "Certificate_Updated.pdf",
        "Online Python Programming Course Certificate",
        "Education",
        "Course Completion Certificate",
        (
            "Course Completion Certificate\n"
            "Platform: Bharati OpenSkills Academy\n"
            "Learner Name: Aarav Kulkarni\n"
            "Issue Date: 2025-03-18\n\n"
            "Certificate of successful completion of an online Python programming course covering "
            "data structures, FastAPI fundamentals, and testing."
        ),
        issue_date="2025-03-18",
        issuer="Bharati OpenSkills Academy",
        subfolder="primary_demo",
    )
    add(
        "DOC005",
        "Academic_Doc_01.pdf",
        "Final Semester University Marksheet",
        "Education",
        "Academic Marksheet",
        (
            "Semester VIII Examination Marksheet\n"
            "University: Sahyadri Institute of Technology\n"
            "Student Name: Aarav Kulkarni\n"
            "Issue Date: 2025-06-15\n\n"
            "University semester examination results and academic marksheet. "
            "Subjects: Distributed Systems (A+), Machine Learning Foundations (A), "
            "Information Retrieval (A+), Cloud Computing (A). SGPA: 9.25 / 10.0."
        ),
        issue_date="2025-06-15",
        issuer="Sahyadri Institute of Technology",
        subfolder="primary_demo",
    )

    # =====================================================================
    # EDUCATION (Remaining 17 -> Total 20 with DOC003, DOC004, DOC005)
    # =====================================================================
    edu_items = [
        ("DOC006", "Scan_Final_06.pdf", "B.Tech Provisional Degree Certificate", "Degree Certificate", "pdf", "2025-08-20", None, "Sahyadri Institute of Technology",
         "Conferred the Degree of Bachelor of Technology in Computer Science and Engineering with First Class Distinction."),
        ("DOC007", "WhatsApp_Doc_07.pdf", "College Bonafide Student Certificate 2026", "Bonafide Certificate", "pdf", "2026-08-10", "2027-05-31", "Sahyadri Institute of Technology",
         "This is to certify that Aarav Kulkarni is a bonafide student enrolled in the Postgraduate Diploma program for academic year 2026-27."),
        ("DOC008", "Allotment_Letter_08.pdf", "University Provisional Admission Letter", "College Admission Letter", "pdf", "2026-07-05", None, "Sahyadri Institute of Technology",
         "Provisional Admission Letter: Seat allotted in M.Tech Data Engineering based on entrance merit rank 142."),
        ("DOC009", "Sem7_GradeCard.pdf", "Semester VII Examination Marksheet", "Academic Marksheet", "pdf", "2025-01-14", None, "Sahyadri Institute of Technology",
         "Semester VII Academic Marksheet. Subjects: Compiler Design (A), Database Internals (A+), Software Testing (A). SGPA: 9.05."),
        ("DOC010", "Sem6_GradeCard.pdf", "Semester VI Examination Marksheet", "Academic Marksheet", "pdf", "2024-06-22", None, "Sahyadri Institute of Technology",
         "Semester VI Academic Marksheet. Operating Systems (A), Computer Networks (A+), Theory of Computation (A). SGPA: 8.95."),
        ("DOC011", "Course_SQL_11.pdf", "Database Systems Online Course Certificate", "Course Completion Certificate", "pdf", "2024-11-11", None, "NPTEL Sample Portal",
         "Certificate of successful completion of an online SQL and Relational Database Systems course."),
        ("DOC012", "Course_TS_12.pdf", "Full-Stack TypeScript Bootcamp Certificate", "Course Completion Certificate", "pdf", "2025-02-02", None, "Bharati OpenSkills Academy",
         "Certificate of successful completion of an online React and TypeScript web engineering course."),
        ("DOC013", "Scholarship_Recommendation.docx", "Faculty Recommendation Letter for Scholarship", "Personal documents", "docx", "2026-08-14", None, "Sahyadri Institute of Technology",
         "Letter of recommendation praising Aarav Kulkarni's academic consistency and research work for scholarship consideration."),
        ("DOC014", "TE_Marksheet_01.docx", "తెలుగు సెమిస్టర్ మార్కుల జాబితా", "Academic Marksheet", "docx", "2025-06-18", None, "కాకతీయ సాంకేతిక విశ్వవిద్యాలయం",
         "విద్యార్థి పేరు: సాయి కిరణ్ రెడ్డి\nజారీ తేదీ: 2025-06-18\nచివరి సెమిస్టర్ పరీక్ష ఫలితాలు మరియు మార్కుల జాబితా. కంప్యూటర్ సైన్స్ విభాగంలో 9.1 CGPA సాధించారు."),
        ("DOC015", "HI_Course_01.docx", "ऑनलाइन डेटा एनालिटिक्स पाठ्यक्रम प्रमाण पत्र", "Course Completion Certificate", "docx", "2025-04-08", None, "राष्ट्रीय कौशल अकादमी",
         "छात्र का नाम: अनन्या वर्मा\nजारी करने की तिथि: 2025-04-08\nयह प्रमाणित किया जाता है कि अनन्या वर्मा ने ऑनलाइन डेटा एनालिटिक्स और पायथन पाठ्यक्रम सफलतापूर्वक पूरा किया है।"),
        ("DOC016", "Expired_Bonafide_2024.pdf", "Old College Bonafide Certificate 2024 (Expired)", "Bonafide Certificate", "pdf", "2024-08-01", "2025-05-30", "Sahyadri Institute of Technology",
         "Bonafide certificate for academic session 2024-25. Valid only until 30 May 2025."),
        ("DOC017", "Transfer_Cert_17.pdf", "College Transfer and Conduct Certificate", "Degree Certificate", "pdf", "2025-08-25", None, "Sahyadri Institute of Technology",
         "Transfer Certificate confirming completion of undergraduate studies with good conduct and zero pending dues."),
        ("DOC018", "Workshop_AI_18.txt", "IIT Bombay Techfest Workshop Participation", "Course Completion Certificate", "txt", "2025-12-20", None, "Techfest Workshop Cell",
         "Certificate of participation in the Multilingual Information Retrieval and Vector Search workshop held in December 2025."),
        ("DOC019", "Lab_Clearance_19.txt", "Department Laboratory No-Dues Clearance", "Bonafide Certificate", "txt", "2025-07-02", None, "Sahyadri Institute of Technology",
         "No dues clearance certificate from Computer Science computing laboratory and central library."),
        ("DOC020", "Sem5_GradeCard.pdf", "Semester V Examination Marksheet", "Academic Marksheet", "pdf", "2024-01-19", None, "Sahyadri Institute of Technology",
         "Semester V Academic Marksheet. Algorithms (A+), Software Engineering (A), Microprocessors (B+). SGPA: 8.85."),
        ("DOC021", "HighSchool_Marksheet.pdf", "Class XII Senior Secondary Marksheet", "Academic Marksheet", "pdf", "2021-07-30", None, "Central Board Demo Council",
         "Senior Secondary School Examination Marksheet. Mathematics 96, Physics 94, Chemistry 91, English 93."),
        ("DOC022", "Entrance_Scorecard.pdf", "Postgraduate Engineering Entrance Scorecard", "Academic Marksheet", "pdf", "2026-03-19", None, "National Testing Demo Authority",
         "Entrance Test 2026 Scorecard. All India Rank: 142, Percentile: 99.18."),
    ]
    for did, fn, dn, dt_type, fmt, iss_d, exp_d, issr, body in edu_items:
        cat = "Education" if dt_type != "Personal documents" else "Personal documents"
        add(did, fn, dn, cat, dt_type, body, fmt=fmt, issue_date=iss_d, expiry_date=exp_d, issuer=issr, subfolder="education")

    # =====================================================================
    # EMPLOYMENT (Remaining 13 -> Total 15 with DOC001, DOC002)
    # =====================================================================
    emp_items = [
        ("DOC023", "Prev_Job_Exp_23.pdf", "Previous Employment Experience Certificate", "Experience Certificate", "pdf", "2025-04-28", None, "Kaveri Digital Systems",
         "Experience Certificate: This is to certify that Aarav Kulkarni worked with Kaveri Digital Systems as a Junior Backend Trainee from 1 June 2024 to 15 April 2025."),
        ("DOC024", "Relieving_Letter_24.pdf", "Relieving Letter - Kaveri Digital Systems", "Experience Certificate", "pdf", "2025-04-28", None, "Kaveri Digital Systems",
         "Relieving Letter accepting resignation and relieving Aarav Kulkarni from duties effective 15 April 2025."),
        ("DOC025", "Salary_Slip_Jun2025.pdf", "Internship Stipend Slip June 2025", "Salary Slip", "pdf", "2025-06-30", None, "Deccan CloudWorks Pvt Ltd",
         "Salary Slip / Stipend Statement for June 2025. Basic Stipend: INR 22,000. Net Pay: INR 22,000."),
        ("DOC026", "Salary_Slip_Jul2025.pdf", "Internship Stipend Slip July 2025", "Salary Slip", "pdf", "2025-07-31", None, "Deccan CloudWorks Pvt Ltd",
         "Salary Slip / Stipend Statement for July 2025. Basic Stipend: INR 22,000. Net Pay: INR 22,000."),
        ("DOC027", "Salary_Slip_Mar2025.pdf", "March 2025 Employment Salary Slip", "Salary Slip", "pdf", "2025-03-31", None, "Kaveri Digital Systems",
         "Monthly Salary Slip for March 2025. Basic Pay: 28,000, HRA: 8,000, Deductions: 1,800, Net Pay: INR 34,200."),
        ("DOC028", "FullTime_Offer_2026.pdf", "Software Engineer Full-Time Offer Letter 2026", "Internship Offer Letter", "pdf", "2026-09-05", None, "IndusGrid Tech Solutions",
         "We are pleased to offer you the position of Software Engineer commencing 4 January 2027 with annual compensation INR 11,50,000."),
        ("DOC029", "Internship_Eval_29.pdf", "Internship Performance Evaluation Letter", "Internship Evaluation Letter", "pdf", "2025-07-30", None, "Deccan CloudWorks Pvt Ltd",
         "Manager evaluation summary for summer internship: Rated Exceeds Expectations in API reliability and documentation."),
        ("DOC030", "TE_Experience_30.docx", "తెలుగు ఉద్యోగ అనుభవ ధృవపత్రం", "Experience Certificate", "docx", "2025-05-10", None, "గోదావరి సాఫ్ట్‌వేర్ సొల్యూషన్స్",
         "ఉద్యోగి పేరు: సాయి కిరణ్ రెడ్డి\nజారీ తేదీ: 2025-05-10\nసాయి కిరణ్ రెడ్డి మా సంస్థలో సాఫ్ట్‌వేర్ డెవలపర్‌గా జూన్ 2024 నుండి ఏప్రిల్ 2025 వరకు పనిచేసినట్లు అనుభవ ధృవపత్రం జారీ చేస్తున్నాము."),
        ("DOC031", "HI_Experience_31.docx", "हिंदी कार्य अनुभव प्रमाण पत्र", "Experience Certificate", "docx", "2025-04-20", None, "नर्मदा डिजिटल सर्विसेज",
         "कर्मचारी का नाम: अनन्या वर्मा\nजारी करने की तिथि: 2025-04-20\nयह प्रमाणित किया जाता है कि अनन्या वर्मा ने हमारी कंपनी में जून 2024 से मार्च 2025 तक सॉफ्टवेयर विश्लेषक के रूप में कार्य किया। यह उनका कार्य अनुभव प्रमाण पत्र है।"),
        ("DOC032", "HI_Salary_Slip_32.txt", "वेतन पर्ची मई 2025", "Salary Slip", "txt", "2025-05-31", None, "नर्मदा डिजिटल सर्विसेज",
         "मासिक वेतन पर्ची - मई 2025\nकर्मचारी: अनन्या वर्मा\nमूल वेतन: 35,000 रुपये\nकुल शुद्ध भुगतान: 38,500 रुपये।"),
        ("DOC033", "Appreciation_33.txt", "Spot Award Appreciation Certificate", "Experience Certificate", "txt", "2025-02-14", None, "Kaveri Digital Systems",
         "Awarded Spot Recognition for resolving production database query bottleneck."),
        ("DOC034", "NDA_Signed_34.txt", "Confidentiality Agreement Acknowledgement", "Experience Certificate", "txt", "2025-05-01", None, "Deccan CloudWorks Pvt Ltd",
         "Standard employee non-disclosure and intellectual property onboarding acknowledgement."),
        ("DOC035", "Other_Owner_Internship_35.pdf", "Internship Completion Certificate (Rohan Mehta)", "Internship Completion Certificate", "pdf", "2025-07-30", None, "Deccan CloudWorks Pvt Ltd",
         "This is to certify that Rohan Mehta successfully completed a software engineering internship from 1 May 2025 to 30 July 2025.", "Rohan Mehta"),
    ]
    for item in emp_items:
        did, fn, dn, dt_type, fmt, iss_d, exp_d, issr, body = item[:9]
        owner = item[9] if len(item) > 9 else "Aarav Kulkarni"
        add(did, fn, dn, "Employment", dt_type, body, fmt=fmt, issue_date=iss_d, expiry_date=exp_d, issuer=issr, owner_label=owner, subfolder="employment")

    # =====================================================================
    # FINANCIAL (10 documents: DOC036 - DOC045)
    # =====================================================================
    fin_items = [
        ("DOC036", "Bank_Stmt_2026_Q3.pdf", "Savings Bank Account Statement Q3 2026", "Bank Statement / Passbook", "pdf", "2026-10-05", None, "Bharat Cooperative Demo Bank",
         "Bank Statement for Account No: 998877665544, IFSC: BCDB0001024. Opening Balance: INR 48,200. Closing Balance: INR 64,950."),
        ("DOC037", "Passbook_Front_37.pdf", "Student Savings Passbook Summary", "Bank Statement / Passbook", "pdf", "2026-06-12", None, "Bharat Cooperative Demo Bank",
         "Passbook holder: Aarav Kulkarni. Branch: Shivajinagar Demo Branch. Active savings account for scholarship DBT."),
        ("DOC038", "Form16_FY2025.pdf", "Form 16 Annual Tax Deduction Summary FY24-25", "Tax / Form 16 Document", "pdf", "2025-06-10", None, "Kaveri Digital Systems",
         "Form 16 Certificate under Section 203 for Income Tax deducted at source during Assessment Year 2025-26."),
        ("DOC039", "Tuition_Fee_Challan.pdf", "Semester Tuition Fee Bank Payment Receipt", "Bank Statement / Passbook", "pdf", "2026-07-18", None, "Sahyadri Institute of Technology",
         "Bank Challan & Tuition Fee Receipt of INR 62,500 paid for M.Tech Semester I enrollment."),
        ("DOC040", "ITR_Ack_2025.pdf", "Income Tax Return Acknowledgement AY 2025-26", "Tax / Form 16 Document", "pdf", "2025-07-24", None, "Demo Tax Portal",
         "E-Verified Income Tax Return Acknowledgement. Gross Total Income: INR 4,10,000."),
        ("DOC041", "Education_Loan_Sanction.pdf", "Education Loan Sanction Letter", "Bank Statement / Passbook", "pdf", "2026-07-09", None, "Bharat Cooperative Demo Bank",
         "Sanction of student education loan facility up to INR 4,00,000 for postgraduate tuition."),
        ("DOC042", "Credit_Card_Stmt_Oct26.txt", "October 2026 Card Billing Statement", "Bank Statement / Passbook", "txt", "2026-10-28", None, "Bharat Cooperative Demo Bank",
         "Monthly statement summary. Total Amount Due: INR 5,420. Minimum Due: INR 275."),
        ("DOC043", "TE_Bank_Passbook_43.docx", "తెలుగు బ్యాంక్ ఖాతా స్టేట్‌మెంట్", "Bank Statement / Passbook", "docx", "2026-09-30", None, "తెలంగాణ గ్రామీణ డెమో బ్యాంక్",
         "ఖాతాదారు పేరు: సాయి కిరణ్ రెడ్డి\nతేదీ: 2026-09-30\nపొదుపు ఖాతా నిల్వ: రూ. 52,400. స్కాలర్‌షిప్ జమ కొరకు బ్యాంక్ ఖాతా వివరాలు."),
        ("DOC044", "HI_Fee_Receipt_44.docx", "कॉलेज शुल्क भुगतान रसीद 2026", "Bank Statement / Passbook", "docx", "2026-07-20", None, "सेंट्रल डेमो यूनिवर्सिटी",
         "छात्र: अनन्या वर्मा\nतिथि: 2026-07-20\nशैक्षणिक सत्र 2026-27 के लिए 58,000 रुपये की ट्यूशन शुल्क भुगतान रसीद।"),
        ("DOC045", "FD_Advice_45.txt", "Fixed Deposit Renewal Advice", "Bank Statement / Passbook", "txt", "2026-05-15", "2027-05-15", "Bharat Cooperative Demo Bank",
         "Term Deposit Receipt INR 1,00,000 at 7.10% p.a. Maturity Date: 2027-05-15."),
    ]
    for did, fn, dn, dt_type, fmt, iss_d, exp_d, issr, body in fin_items:
        add(did, fn, dn, "Financial", dt_type, body, fmt=fmt, issue_date=iss_d, expiry_date=exp_d, issuer=issr, subfolder="financial")

    # =====================================================================
    # HEALTHCARE (10 documents: DOC046 - DOC055)
    # =====================================================================
    hc_items = [
        ("DOC046", "Hospital_Bill_2025.pdf", "Narmada Hospital Inpatient & Consultation Bill 2025", "Hospital / Medical Bill", "pdf", "2025-11-14", None, "Narmada Memorial Hospital",
         "Hospital Bill & Discharge Invoice\nPatient Name: Aarav Kulkarni\nDate: 2025-11-14\nEmergency consultation, fever panel diagnostics, and 2-day ward observation. Total Billed: INR 18,450 (Paid)."),
        ("DOC047", "Lab_Blood_2026.pdf", "Complete Blood Count & Vitamin D Lab Report", "Vaccination / Lab Report", "pdf", "2026-08-22", None, "Deccan Diagnostics Lab",
         "Pathology Lab Report. Hemoglobin 14.2 g/dL, Vitamin D 31 ng/mL, Fasting Glucose 90 mg/dL. All parameters normal."),
        ("DOC048", "Dental_Receipt_48.pdf", "Dental Root Canal Treatment Receipt", "Hospital / Medical Bill", "pdf", "2026-04-11", None, "SmileCare Clinic",
         "Medical receipt for dental consultation and root canal procedure. Amount Paid: INR 4,800."),
        ("DOC049", "Vaccination_Record_49.pdf", "Adult Immunization & Vaccination Certificate", "Vaccination / Lab Report", "pdf", "2025-09-03", None, "Narmada Memorial Hospital",
         "Vaccination record confirming Hepatitis B booster and Tetanus immunization administered."),
        ("DOC050", "Pharmacy_Bill_50.txt", "Outpatient Pharmacy Medication Bill", "Hospital / Medical Bill", "txt", "2025-11-15", None, "Narmada Hospital Pharmacy",
         "Pharmacy receipt for prescribed antibiotics and antipyretics. Total: INR 1,120."),
        ("DOC051", "Eye_Checkup_51.pdf", "Ophthalmology Vision Prescription", "Vaccination / Lab Report", "pdf", "2026-02-19", None, "ClearView Eye Institute",
         "Spectacle prescription and annual eye examination report. Right Eye -0.75D, Left Eye -0.50D."),
        ("DOC052", "Discharge_Summary_52.pdf", "Hospital Discharge Summary Nov 2025", "Hospital / Medical Bill", "pdf", "2025-11-14", None, "Narmada Memorial Hospital",
         "Discharge Summary: Admitted for acute viral gastroenteritis on 12 Nov 2025, discharged in stable condition on 14 Nov 2025."),
        ("DOC053", "TE_Hospital_Bill_53.docx", "తెలుగు ఆసుపత్రి వైద్య బిల్లు 2025", "Hospital / Medical Bill", "docx", "2025-10-19", None, "అమరావతి మల్టీస్పెషాలిటీ ఆసుపత్రి",
         "రోగి పేరు: సాయి కిరణ్ రెడ్డి\nతేదీ: 2025-10-19\nగత సంవత్సరం ఆసుపత్రి చికిత్స మరియు వైద్య పరీక్షల బిల్లు. మొత్తం చెల్లించిన రుసుము: రూ. 12,600."),
        ("DOC054", "HI_Hospital_Bill_54.docx", "अस्पताल चिकित्सा बिल 2025", "Hospital / Medical Bill", "docx", "2025-09-25", None, "आरोग्य सेवा अस्पताल",
         "रोगी का नाम: अनन्या वर्मा\nतिथि: 2025-09-25\nपिछले वर्ष अस्पताल परामर्श, एक्स-रे और दवा का कुल चिकित्सा बिल 9,400 रुपये भुगतान किया गया।"),
        ("DOC055", "Health_Check_55.txt", "Annual Preventive Health Checkup Summary", "Vaccination / Lab Report", "txt", "2026-10-01", None, "Deccan Diagnostics Lab",
         "Annual wellness screening report: Lipid profile, liver function test, and ECG within healthy range."),
    ]
    for did, fn, dn, dt_type, fmt, iss_d, exp_d, issr, body in hc_items:
        add(did, fn, dn, "Healthcare", dt_type, body, fmt=fmt, issue_date=iss_d, expiry_date=exp_d, issuer=issr, subfolder="healthcare")

    # =====================================================================
    # INSURANCE & IDENTITY (10 Insurance: DOC056-DOC065 + 3 Identity DOC066-DOC068)
    # =====================================================================
    ins_items = [
        ("DOC056", "Health_Policy_2026.pdf", "Family Floater Health Insurance Policy 2026", "Insurance Policy", "pdf", "2026-01-10", "2027-01-09", "Vindhya General Insurance",
         "Policy Number: VGI-HL-88210. Coverage Period: 10 Jan 2026 to 09 Jan 2027. Sum Insured: INR 5,00,000."),
        ("DOC057", "Health_Premium_Receipt_2026.pdf", "Health Insurance Premium Payment Receipt", "Insurance Premium Receipt", "pdf", "2026-01-10", None, "Vindhya General Insurance",
         "Premium Receipt for Policy VGI-HL-88210. Annual premium of INR 11,800 received in full."),
        ("DOC058", "Health_Policy_2025_Expired.pdf", "Health Insurance Policy 2025 (Expired)", "Insurance Policy", "pdf", "2025-01-10", "2026-01-09", "Vindhya General Insurance",
         "Previous Year Policy Number: VGI-HL-77104. Expired on 09 Jan 2026. Sum Insured: INR 5,00,000."),
        ("DOC059", "Motor_Policy_ExpiringSoon.pdf", "Two-Wheeler Insurance Policy (Expiring Soon)", "Insurance Policy", "pdf", "2025-12-23", "2026-12-22", "Vindhya General Insurance",
         "Motor Comprehensive Insurance Policy VGI-MV-44912. Expiry Date: 2026-12-22. Vehicle Reg: TS09DM1024."),
        ("DOC060", "Motor_Premium_Receipt.pdf", "Vehicle Insurance Premium Receipt", "Insurance Premium Receipt", "pdf", "2025-12-23", None, "Vindhya General Insurance",
         "Receipt for Motor Vehicle Insurance Policy VGI-MV-44912. Premium Paid: INR 2,450."),
        ("DOC061", "Travel_Insurance_61.pdf", "Domestic Flight Travel Insurance Certificate", "Insurance Policy", "pdf", "2026-11-01", "2026-11-10", "Vindhya General Insurance",
         "Short-term travel insurance policy covering flight delay and baggage loss (expired Nov 2026)."),
        ("DOC062", "Term_Life_Policy_62.pdf", "Term Life Protection Policy Schedule", "Insurance Policy", "pdf", "2026-03-01", "2036-03-01", "Suraksha Life Demo Corp",
         "Term Life Insurance Policy SL-90112. Sum Assured: INR 50,00,000. Valid until 2036-03-01."),
        ("DOC063", "Term_Life_Receipt_63.txt", "Term Life Annual Premium Receipt", "Insurance Premium Receipt", "txt", "2026-03-01", None, "Suraksha Life Demo Corp",
         "Annual renewal premium receipt INR 8,900 for Policy SL-90112."),
        ("DOC064", "Accident_Cover_64.txt", "Student Group Personal Accident Policy", "Insurance Policy", "txt", "2026-07-01", "2027-06-30", "Vindhya General Insurance",
         "Student campus accident coverage certificate valid through June 2027."),
        ("DOC065", "Claim_Form_Ack_65.txt", "Insurance Reimbursement Claim Submission Receipt", "Insurance Premium Receipt", "txt", "2025-11-20", None, "Vindhya General Insurance",
         "Acknowledgement of reimbursement claim submission CLM-2025-991 for hospitalization."),
        # Identity documents (placed here so total stays balanced)
        ("DOC066", "Student_ID_Card_66.pdf", "University Photo Identity Card", "Identity Proof", "pdf", "2026-07-15", "2028-06-30", "Sahyadri Institute of Technology",
         "Student Identity Card. Name: Aarav Kulkarni. Enrollment: SIT2026PG042. Valid until 2028-06-30."),
        ("DOC067", "Demo_Citizen_ID_67.pdf", "Fictional Demo Citizen Identity Card", "Identity Proof", "pdf", "2023-05-12", "2033-05-11", "Demo Identity Authority",
         "Fictional Identity Verification Card. Holder: Aarav Kulkarni. ID Ref: DEMO-ID-7788-9900."),
        ("DOC068", "Expired_Campus_Badge_68.pdf", "Expired Undergraduate Library ID Badge", "Identity Proof", "pdf", "2021-08-01", "2025-06-30", "Sahyadri Institute of Technology",
         "Undergraduate Library Identity Card. Expired on 2025-06-30."),
    ]
    for did, fn, dn, dt_type, fmt, iss_d, exp_d, issr, body in ins_items:
        cat = "Identity" if dt_type == "Identity Proof" else "Insurance"
        add(did, fn, dn, cat, dt_type, body, fmt=fmt, issue_date=iss_d, expiry_date=exp_d, issuer=issr, subfolder="insurance_identity")

    # =====================================================================
    # SHOPPING INVOICES (10 documents: DOC069 - DOC078)
    # =====================================================================
    shop_items = [
        ("DOC069", "Bill_Scan_901.pdf", "Laptop Purchase Tax Invoice", "Purchase Invoice", "pdf", "2025-08-14", None, "Horizon Electronics Hub",
         "Tax Invoice No: HEH/2025/8841\nCustomer: Aarav Kulkarni\nDate: 2025-08-14\nItem: ProBook 14 Developer Laptop (16GB RAM, 512GB SSD). Grand Total Paid: INR 68,990 including 18% GST."),
        ("DOC070", "Warranty_Laptop_70.pdf", "Laptop Manufacturer 2-Year Warranty Card", "Warranty Card", "pdf", "2025-08-14", "2027-08-13", "ProBook India Care",
         "Authorized Warranty Card. Product: ProBook 14 Laptop. Serial Number: PB14-DEMO-9912. Warranty valid until 2027-08-13."),
        ("DOC071", "Unpaid_Monitor_Quote_71.pdf", "Unpaid Proforma Invoice for External Monitor", "Purchase Invoice", "pdf", "2026-10-12", None, "Horizon Electronics Hub",
         "Proforma Quotation (Unpaid) for 27-inch IPS Monitor. Status: Payment Pending — Not a Paid Receipt."),
        ("DOC072", "Monitor_Paid_Receipt_72.pdf", "External Monitor Paid Purchase Receipt", "Purchase Invoice", "pdf", "2026-10-15", None, "Horizon Electronics Hub",
         "Payment Receipt confirming INR 18,500 paid via UPI for 27-inch IPS Monitor."),
        ("DOC073", "Phone_Invoice_73.pdf", "Smartphone Purchase Invoice", "Purchase Invoice", "pdf", "2024-10-20", None, "Deccan Mobile Mart",
         "GST Tax Invoice for NovaPhone 5G 256GB. Paid INR 32,999."),
        ("DOC074", "Phone_Warranty_74.pdf", "Smartphone Warranty Registration Card", "Warranty Card", "pdf", "2024-10-20", "2025-10-19", "NovaPhone Care",
         "1-Year Standard Manufacturer Warranty Card (expired Oct 2025)."),
        ("DOC075", "Headphones_Bill_75.txt", "Noise-Cancelling Headphones Receipt", "Purchase Invoice", "txt", "2026-01-22", None, "AudioWorld Store",
         "Retail invoice for wireless study headphones. Paid INR 4,999."),
        ("DOC076", "Book_Order_76.txt", "Technical Textbooks Order Invoice", "Purchase Invoice", "txt", "2026-07-28", None, "Vidya Book House",
         "Invoice for Designing Data-Intensive Applications and Information Retrieval textbooks. Paid INR 2,340."),
        ("DOC077", "TE_Laptop_Bill_77.docx", "ల్యాప్‌టాప్ కొనుగోలు బిల్లు (తెలుగు)", "Purchase Invoice", "docx", "2025-09-02", None, "భాగ్యనగర్ కంప్యూటర్స్",
         "కస్టమర్ పేరు: సాయి కిరణ్ రెడ్డి\nతేదీ: 2025-09-02\nల్యాప్‌టాప్ కొనుగోలు పన్ను రసీదు / బిల్లు. మొత్తం చెల్లించిన ధర: రూ. 64,500."),
        ("DOC078", "HI_Laptop_Receipt_78.docx", "लैपटॉप खरीद की रसीद (हिंदी)", "Purchase Invoice", "docx", "2025-08-29", None, "राजधानी डिजिटल स्टोर्स",
         "ग्राहक: अनन्या वर्मा\nतिथि: 2025-08-29\nलैपटॉप खरीद की आधिकारिक रसीद एवं जीएसटी इनवॉइस। कुल भुगतान राशि: 66,000 रुपये।"),
    ]
    for did, fn, dn, dt_type, fmt, iss_d, exp_d, issr, body in shop_items:
        add(did, fn, dn, "Shopping invoices", dt_type, body, fmt=fmt, issue_date=iss_d, expiry_date=exp_d, issuer=issr, subfolder="shopping")

    # =====================================================================
    # VEHICLE (5: DOC079-DOC083) & PROPERTY/RENTAL (5: DOC084-DOC088)
    # =====================================================================
    vp_items = [
        ("DOC079", "Vehicle_RC_79.pdf", "Two-Wheeler Registration Certificate (RC)", "Vehicle Registration / PUC", "pdf", "2022-04-18", "2037-04-17", "Regional Transport Demo Office",
         "Registration Certificate. Reg No: TS09DM1024. Owner: Aarav Kulkarni. Chassis: DEMO-CH-5541. Valid till 2037."),
        ("DOC080", "PUC_Valid_2026.pdf", "Pollution Under Control (PUC) Certificate", "Vehicle Registration / PUC", "pdf", "2026-07-05", "2027-01-04", "GreenCheck Emission Station",
         "PUC Emission Test Certificate for TS09DM1024. Result: PASS. Valid until 2027-01-04 (Expiring within 30 days)."),
        ("DOC081", "PUC_Expired_2025.pdf", "Old PUC Certificate 2025 (Expired)", "Vehicle Registration / PUC", "pdf", "2025-07-01", "2025-12-31", "GreenCheck Emission Station",
         "Previous Pollution Under Control Certificate for TS09DM1024. Expired on 2025-12-31."),
        ("DOC082", "Driving_Permit_82.pdf", "Two-Wheeler & Car Driving Licence Record", "Vehicle Registration / PUC", "pdf", "2021-09-12", "2041-09-11", "Regional Transport Demo Office",
         "Driving Licence Demo Record for Aarav Kulkarni. Vehicle Classes: MCWG, LMV."),
        ("DOC083", "Vehicle_Service_83.txt", "Periodic Two-Wheeler Service Invoice", "Vehicle Registration / PUC", "txt", "2026-09-14", None, "Deccan Motors Service",
         "Annual oil change, brake inspection, and tune-up bill. Paid INR 1,650."),
        ("DOC084", "Rental_Agreement_2026.pdf", "11-Month Residential Rental Agreement 2026", "Rental Agreement", "pdf", "2026-07-01", "2027-05-31", "Sri Lakshmi Residency",
         "Residential Rental Lease Agreement between Landlord Mahesh Rao and Tenant Aarav Kulkarni. Monthly Rent: INR 14,000. Security Deposit: INR 28,000. Valid till 31 May 2027."),
        ("DOC085", "Rent_Receipt_Oct26.pdf", "October 2026 Rent Payment Receipt", "Rent Payment Receipt", "pdf", "2026-10-03", None, "Mahesh Rao (Landlord)",
         "Received INR 14,000 towards monthly house rent for October 2026 from Aarav Kulkarni."),
        ("DOC086", "Rent_Receipt_Nov26.pdf", "November 2026 Rent Payment Receipt", "Rent Payment Receipt", "pdf", "2026-11-03", None, "Mahesh Rao (Landlord)",
         "Received INR 14,000 towards monthly house rent for November 2026 from Aarav Kulkarni."),
        ("DOC087", "Hostel_Allotment_87.pdf", "Campus Hostel Room Allotment Letter 2024", "Rental Agreement", "pdf", "2024-07-20", "2025-05-30", "Sahyadri Hostel Office",
         "Allotment of Hostel Block C Room 214 for academic session 2024-25."),
        ("DOC088", "Rent_Agreement_2025_Expired.pdf", "Previous Rental Agreement 2025 (Expired)", "Rental Agreement", "pdf", "2025-07-01", "2026-05-31", "Sri Lakshmi Residency",
         "Previous 11-month residential lease deed expired on 31 May 2026."),
    ]
    for did, fn, dn, dt_type, fmt, iss_d, exp_d, issr, body in vp_items:
        cat = "Vehicle documents" if "Vehicle" in dt_type else "Property"
        add(did, fn, dn, cat, dt_type, body, fmt=fmt, issue_date=iss_d, expiry_date=exp_d, issuer=issr, subfolder="vehicle_property")

    # =====================================================================
    # GOVERNMENT CERTIFICATES (5: DOC089 - DOC093 — includes 2023/2024/2026 version chain)
    # =====================================================================
    gov_items = [
        ("DOC089", "Income_Cert_2023.pdf", "Annual Income Certificate 2023 (Expired)", "Income Certificate", "pdf", "2023-06-15", "2024-03-31", "Revenue Demo Tehsildar Office",
         "Annual Family Income Certificate\nApplicant: Aarav Kulkarni\nIssue Date: 2023-06-15\nExpiry Date: 2024-03-31\nCertified annual family income from all sources is INR 3,60,000 for FY 2023-24."),
        ("DOC090", "Income_Cert_2024.pdf", "Annual Income Certificate 2024 (Expired)", "Income Certificate", "pdf", "2024-06-18", "2025-03-31", "Revenue Demo Tehsildar Office",
         "Annual Family Income Certificate\nApplicant: Aarav Kulkarni\nIssue Date: 2024-06-18\nExpiry Date: 2025-03-31\nCertified annual family income from all sources is INR 3,85,000 for FY 2024-25."),
        ("DOC091", "Income_Cert_2026.pdf", "Annual Income Certificate 2026 (Current)", "Income Certificate", "pdf", "2026-06-20", "2027-03-31", "Revenue Demo Tehsildar Office",
         "Annual Family Income Certificate\nApplicant: Aarav Kulkarni\nIssue Date: 2026-06-20\nExpiry Date: 2027-03-31\nCertified annual family income from all sources is INR 4,10,000 for FY 2026-27."),
        ("DOC092", "Domicile_Cert_92.pdf", "State Domicile / Residence Certificate", "Domicile / Residence Certificate", "pdf", "2022-08-10", None, "Revenue Demo Tehsildar Office",
         "Domicile Certificate confirming permanent residence in Telangana for educational eligibility."),
        ("DOC093", "HI_Income_Cert_93.docx", "वार्षिक आय प्रमाण पत्र 2026 (हिंदी)", "Income Certificate", "docx", "2026-07-02", "2027-03-31", "तहसीलदार डेमो कार्यालय",
         "आवेदक का नाम: अनन्या वर्मा\nजारी तिथि: 2026-07-02\nवैधता: 2027-03-31\nयह प्रमाणित किया जाता है कि परिवार की कुल वार्षिक आय 3,90,000 रुपये है। यह वार्षिक आय प्रमाण पत्र छात्रवृत्ति हेतु मान्य है।"),
    ]
    for did, fn, dn, dt_type, fmt, iss_d, exp_d, issr, body in gov_items:
        add(did, fn, dn, "Government certificates", dt_type, body, fmt=fmt, issue_date=iss_d, expiry_date=exp_d, issuer=issr,
            owner_label="Ananya Verma" if did == "DOC093" else "Aarav Kulkarni", subfolder="government")

    # =====================================================================
    # OTHER ADMINISTRATIVE & DUPLICATE TEST CASES (7: DOC094 - DOC100 -> 100 TOTAL)
    # =====================================================================
    other_items = [
        ("DOC094", "Elec_Bill_Oct26.pdf", "Monthly Electricity Consumption Bill Oct 2026", "Utility Bill", "pdf", "2026-10-08", "2026-10-25", "Southern Power Demo Discom",
         "Monthly Electricity Consumption Bill. Meter No: MTR-4421. Units Consumed: 218 kWh. Amount: INR 1,480."),
        ("DOC095", "Elec_Bill_Nov26.pdf", "Monthly Electricity Consumption Bill Nov 2026", "Utility Bill", "pdf", "2026-11-08", "2026-11-25", "Southern Power Demo Discom",
         "Monthly Electricity Consumption Bill. Meter No: MTR-4421. Units Consumed: 194 kWh. Amount: INR 1,290."),
        ("DOC096", "Broadband_Bill_96.txt", "Fiber Broadband Internet Bill Nov 2026", "Utility Bill", "txt", "2026-11-05", "2026-11-20", "DeccanFiber Broadband",
         "Monthly internet fiber plan bill (150 Mbps). Total Paid: INR 943."),
        ("DOC097", "TE_Electricity_Bill_97.docx", "నెలవారీ విద్యుత్ వినియోగ బిల్లు", "Utility Bill", "docx", "2026-10-10", None, "తెలంగాణ విద్యుత్ సంస్థ డెమో",
         "వినియోగదారు: సాయి కిరణ్ రెడ్డి\nతేదీ: 2026-10-10\nనెలవారీ విద్యుత్ వినియోగ బిల్లు. వాడిన యూనిట్లు: 180 kWh. మొత్తం బిల్లు: రూ. 1,190."),
        # Equivalent text duplicate (different filename/format, identical normalized text as DOC001)
        ("DOC098", "Copy_of_Internship_Cert.txt", "Software Engineering Internship Completion Certificate", "Employment", "txt", "2025-07-30", None, "Deccan CloudWorks Pvt Ltd",
         "Certificate of Internship Completion\nIssued By: Deccan CloudWorks Pvt Ltd, Hyderabad\nStudent Name: Aarav Kulkarni\nIssue Date: 2025-07-30\n\nThis is to certify that the student successfully completed a software engineering internship from 1 May 2025 to 30 July 2025. During the internship tenure, the student built backend REST services and automated test suites with distinction."),
        # Irrelevant distractors
        ("DOC099", "Gym_Membership_99.txt", "Fitness Club Annual Membership Receipt", "Personal documents", "txt", "2026-04-01", "2027-03-31", "IronPulse Fitness Demo",
         "Annual gym membership receipt. Member: Aarav Kulkarni. Valid until 31 March 2027."),
        # Exact file duplicate of DOC004 (created as byte-identical copy in main loop!)
        ("DOC100", "Certificate_Updated_Backup.pdf", "Online Python Course Certificate (Backup Copy)", "Education", "pdf", "2025-03-18", None, "Bharati OpenSkills Academy",
         ""),
    ]
    for did, fn, dn, dt_type, fmt, iss_d, exp_d, issr, body in other_items:
        cat = "Employment" if did == "DOC098" else ("Education" if did == "DOC100" else ("Personal documents" if did == "DOC099" else "Other"))
        add(did, fn, dn, cat, dt_type, body, fmt=fmt, issue_date=iss_d, expiry_date=exp_d, issuer=issr, subfolder="other")

    return specs


def generate_all() -> List[Dict[str, Any]]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = build_dataset_specs()
    manifest: List[Dict[str, Any]] = []

    for spec in specs:
        if spec["doc_id"] == "DOC100":
            # Make DOC100 an exact byte-for-byte duplicate of DOC004
            src = OUT_DIR / "primary_demo" / "Certificate_Updated.pdf"
            dst = OUT_DIR / spec["relative_path"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
        else:
            _materialize_file(spec["relative_path"], spec["fmt"], spec["display_name"], spec["body"])

        entry = {k: v for k, v in spec.items() if k != "body"}
        manifest.append(entry)

    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    items = generate_all()
    print(f"Generated {len(items)} synthetic documents in {OUT_DIR}")
