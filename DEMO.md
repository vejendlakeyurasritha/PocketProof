# PocketProof — Judge Demonstration Guide

**Tagline:** *Remember the meaning. Find the document.*  
**Time Required:** ~3 minutes (no live presentation needed)

## 1. Launch Application
1. Run `.\start.ps1` from the project root (or start backend + frontend manually as shown in `README.md`).
2. Open **http://127.0.0.1:5173** in your browser.
3. Notice the **100 synthetic demo documents** (`DEMO DOCUMENT - NOT VALID FOR OFFICIAL USE`) pre-loaded with meaningless filenames such as `IMG_20250730_001.pdf`, `Document_Final_2.pdf`, `Report_2025.pdf`, `Certificate_Updated.pdf`, and `Academic_Doc_01.pdf`.

## 2. Primary Demo: Multilingual Cross-Language Search (Telugu → English)
1. On the **Home** page, click the first Telugu sample query (or type it yourself):
   > `గత సంవత్సరం నేను ఇంటర్న్‌షిప్ పూర్తి చేసిన సర్టిఫికెట్ ఎక్కడ ఉంది?`
   *(Meaning: "Where is the certificate showing I completed my internship last year?")*
2. Observe how PocketProof retrieves **`IMG_20250730_001.pdf` (Software Engineering Internship Completion Certificate)** ahead of the Internship Offer Letter (`Document_Final_2.pdf`), Internship Project Report (`Report_2025.pdf`), Python Course Certificate (`Certificate_Updated.pdf`), and Academic Marksheet (`Academic_Doc_01.pdf`).
3. Inspect the **transparent matching passage** and **similarity score**, then click **Preview** to open the actual PDF and check **Related Documents** in the side panel (clicking **Compare** for side-by-side comparison).
4. Try switching the UI language selector in the top bar between **English**, **తెలుగు (Telugu)**, and **हिन्दी (Hindi)** — notice the interface translates immediately while search queries remain independent of UI language.

## 3. Purpose-Based Task Readiness & ZIP Bundle
1. Open **Task Readiness** from the left sidebar.
2. Enter `"I want to apply for a scholarship"` (or `"నాకు స్కాలర్‌షిప్ అప్లై చేయాలి"`) and click **Match Task**.
3. Review the **Scholarship Application** checklist:
   - Confirmed documents vs **Expired** (`Income Certificate 2023/2024` vs current `2026`), or missing items (`Not Found in Indexed Docs`).
   - Use the dropdown to manually confirm/replace a document, then click **Download Confirmed Bundle** to export a path-safe ZIP archive.

## 4. Duplicate & Version Review + Document Health
1. Open **Duplicates** to inspect:
   - Exact SHA-256 duplicates (`Certificate_Updated.pdf` vs `Certificate_Updated_Backup.pdf`).
   - Equivalent text duplicates (`IMG_20250730_001.pdf` vs `Copy_of_Internship_Cert.txt`).
   - Dated document versions (`Income_Cert_2023.pdf`, `Income_Cert_2024.pdf`, `Income_Cert_2026.pdf`).
   - Different-owner safety separation (`Aarav Kulkarni` vs `Rohan Mehta`).
2. Open **Document Health** to view expiry buckets (`Asia/Kolkata`) and export an `.ics` calendar reminder.

## 5. Privacy-First Upload & Evaluation Benchmarks
1. Open **Upload** to drop any PDF/DOCX/TXT/CSV or image, inspect automatic regex PII masking, edit the preview text, or choose **Local-only storage**.
2. Open **Evaluation** to inspect measured benchmark results across Model A (Filename), Model B (BM25), Model C, and Model D.
