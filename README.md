# MedicalCarePlan
# Care Plan Generator — Design Document

## 1. Overview

### 1.1 Problem Statement

A specialty pharmacy requires pharmacists to manually create individualized care plans for each patient based on clinical records. This process currently takes **20–40 minutes per patient**, is required for **Medicare reimbursement and pharmaceutical compliance**, and the team is critically short-staffed, resulting in a growing backlog.

### 1.2 Proposed Solution

A web-based application that allows medical assistants to input patient data through a validated form and leverage an LLM to automatically generate a structured, downloadable care plan — reducing pharmacist time per patient from 20–40 minutes to review-and-approve in under 5 minutes.

### 1.3 Key Stakeholders

| Role | Responsibility |
|---|---|
| Medical Assistant | Primary user; enters patient data, triggers care plan generation |
| Pharmacist | Reviews and approves generated care plans |
| Pharmacy Management | Exports data for compliance reporting to pharma/Medicare |

---

## 2. Functional Requirements


### 2.1 Data Input — Web Form

The form collects the following fields:

| Field | Type | Validation Rules |
|---|---|---|
| Patient First Name | string | Required, alpha characters only |
| Patient Last Name | string | Required, alpha characters only |
| Referring Provider | string (auto-complete from stored providers) | Required |
| Referring Provider NPI | 10-digit number | Required, exactly 10 digits, Luhn check |
| Patient MRN | 6-digit unique ID | Required, exactly 6 digits, unique across system |
| Primary Diagnosis | ICD-10 code | Required, validated against ICD-10 code set |
| Medication Name | string | Required |
| Additional Diagnoses | list of ICD-10 codes | Optional, each validated against ICD-10 code set |
| Medication History | list of strings | Optional |
| Patient Records | text input OR PDF upload | At least one required |

### 2.2 Validation & Integrity Rules

- **Duplicate Patient Warning**: If a patient with the same First Name + Last Name + DOB (or same MRN) already exists, surface a warning before allowing submission.
- **Duplicate Order Warning**: If a care plan for the same patient + same medication has been generated within a configurable window (e.g., 30 days), surface a warning.
- **Provider Deduplication**: Providers are stored as a master entity (Name + NPI). Once entered, they are reused via auto-complete. NPI serves as the unique key.
- **ICD-10 Validation**: All diagnosis codes are validated against an ICD-10 reference dataset.

### 2.3 Care Plan Generation (LLM)

Upon successful form submission, the system sends a structured prompt to an LLM containing all patient inputs. The LLM generates a care plan with the following sections:

1. **Problem List / Drug Therapy Problems (DTPs)** — Identified clinical issues and risks based on diagnosis, medication, and patient history.
2. **Goals (SMART)** — Primary therapeutic goal, safety goals, and process goals.
3. **Pharmacist Interventions / Plan** — Dosing & administration, premedication, infusion rates, hydration/renal protection, monitoring, adverse event management.
4. **Monitoring Plan & Lab Schedule** — Pre-treatment labs, intra-treatment vitals schedule, post-treatment follow-up labs.

### 2.4 Output & Export

- **Care Plan Download**: Generated care plan available as a downloadable `.txt` or `.pdf` file.
- **Reporting Export**: Bulk export of care plan records (CSV or Excel) filtered by date range, provider, medication, or diagnosis — for pharma and Medicare compliance reporting.

---

## 3. Non-Functional / Production-Ready Requirements

| Category | Requirement |
|---|---|
| Input Validation | Every field validated on both client and server side |
| Data Integrity | Duplicate detection for patients and orders; provider uniqueness enforced |
| Error Handling | All errors are caught, surfaced with clear user-facing messages, and do not crash the app |
| Modularity | Codebase organized into discrete modules (form, validation, LLM service, export, data layer) |
| Test Coverage | Automated tests cover all critical logic: validation, duplicate detection, LLM prompt construction, export formatting |
| Runs Out-of-the-Box | Single command to install dependencies and start the application |

---

## 4. Architecture

### 4.1 High-Level Components

```
┌─────────────────────────────────────────────────┐
│                  Frontend (React)                │
│  ┌───────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ Patient    │  │ Provider │  │ Care Plan    │  │
│  │ Input Form │  │ Lookup   │  │ Viewer/DL    │  │
│  └─────┬─────┘  └────┬─────┘  └──────┬───────┘  │
└────────┼──────────────┼───────────────┼──────────┘
         │              │               │
         ▼              ▼               ▼
┌─────────────────────────────────────────────────┐
│               Backend API (Node/Python)          │
│  ┌────────────┐ ┌────────────┐ ┌─────────────┐  │
│  │ Validation │ │ Duplicate  │ │ LLM Service │  │
│  │ Engine     │ │ Detection  │ │ (Anthropic) │  │
│  └────────────┘ └────────────┘ └─────────────┘  │
│  ┌────────────┐ ┌────────────┐                   │
│  │ Provider   │ │ Export     │                   │
│  │ Registry   │ │ Service    │                   │
│  └────────────┘ └────────────┘                   │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
              ┌─────────────────┐
              │    Database      │
              │  (SQLite/Postgres)│
              └─────────────────┘
```

### 4.2 Data Model (Core Entities)

**Provider**
- `npi` (PK, 10-digit string)
- `name` (string)
- `created_at` (timestamp)

**Patient**
- `mrn` (PK, 6-digit string)
- `first_name`, `last_name` (string)
- `dob` (date, if collected)
- `created_at` (timestamp)

**CarePlan**
- `id` (PK, auto-increment)
- `patient_mrn` (FK → Patient)
- `provider_npi` (FK → Provider)
- `primary_diagnosis` (ICD-10 code)
- `additional_diagnoses` (JSON array)
- `medication_name` (string)
- `medication_history` (JSON array)
- `patient_records` (text or file reference)
- `generated_plan` (text)
- `status` (enum: draft, reviewed, approved)
- `created_at` (timestamp)

### 4.3 LLM Integration

- **Model**: Anthropic Claude (via `/v1/messages` API)
- **Prompt Strategy**: A system prompt encodes the care plan template and clinical reasoning expectations. The user message contains the structured patient data. The model returns the care plan in a defined format.
- **Safety**: The generated plan is always presented as a **draft for pharmacist review** — never auto-finalized.

---

## 5. Sample Data

### 5.1 Input Example

| Field | Value |
|---|---|
| Patient Name | A.B. (Fictional) |
| MRN | 000123 |
| DOB | 1979-06-08 (Age 46) |
| Sex | Female |
| Weight | 72 kg |
| Allergies | None known |
| Medication | IVIG |
| Primary Dx | G70.00 — Generalized myasthenia gravis (AChR Ab+), MGFA IIb |
| Secondary Dx | I10 — Hypertension; K21.0 — GERD |
| Home Meds | Pyridostigmine 60 mg PO q6h PRN, Prednisone 10 mg PO daily, Lisinopril 10 mg PO daily, Omeprazole 20 mg PO daily |
| Recent History | Progressive proximal muscle weakness and ptosis over 2 weeks; neurology recommends IVIG for rapid symptomatic control |

### 5.2 Expected Output (Care Plan)

**Problem List / DTPs**: Need for rapid immunomodulation; infusion-related reaction risk; renal dysfunction / volume overload risk; thromboembolic event risk; potential DDIs; patient education gap.

**Goals (SMART)**: Clinically meaningful improvement in muscle strength within 2 weeks; no severe infusion reaction or AKI; complete full 2 g/kg course with documented monitoring.

**Pharmacist Interventions**: Dosing & administration plan, premedication orders, infusion rate titration schedule, hydration & renal protection protocol, intra-infusion monitoring, adverse event management plan.

**Monitoring Plan**: Pre-infusion (CBC, BMP, baseline vitals), during infusion (vitals q15–30 min), post-course day 3–7 (BMP for renal function).

---

## 6. Project Milestones

| Phase | Scope | Est. Effort |
|---|---|---|
| **Phase 1 — MVP** | Web form with full validation, duplicate warnings, LLM-generated care plan (text download) | ~2–3 weeks |
| **Phase 2 — Data Layer** | Persistent storage (providers, patients, care plans), provider auto-complete, duplicate detection from DB | ~1–2 weeks |
| **Phase 3 — Export & Reporting** | Bulk CSV/Excel export with filters for pharma/Medicare compliance | ~1 week |
| **Phase 4 — Polish** | PDF export, status workflow (draft → reviewed → approved), audit log | ~1–2 weeks |

---

## 7. Open Questions

1. **Authentication**: Is user login / role-based access (MA vs. Pharmacist) required at launch?
2. **EHR Integration**: Will patient records always be manually entered, or is there a future need to pull from an EHR system (e.g., via HL7/FHIR)?
3. **Care Plan Template Customization**: Should different medications or diagnosis categories trigger different care plan templates?
4. **Retention Policy**: How long must care plans be retained for compliance purposes?
5. **PHI / HIPAA**: What deployment environment is required (on-prem, HIPAA-compliant cloud, BAA with LLM provider)?