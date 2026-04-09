import os
import uuid
import anthropic
from django.shortcuts import render
from django.http import HttpResponse
from django.views.decorators.http import require_http_methods

# In-memory store: { plan_id: { ...patient_data..., "plan": "..." } }
care_plans = {}

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))


def build_prompt(data):
    return f"""You are a clinical pharmacist. Generate a structured care plan for the following patient.

Patient Information:
- Name: {data['first_name']} {data['last_name']}
- MRN: {data['mrn']}
- Referring Provider: {data['provider']} (NPI: {data['provider_npi']})
- Primary Diagnosis: {data['primary_diagnosis']}
- Additional Diagnoses: {data['additional_diagnoses'] or 'None'}
- Medication: {data['medication_name']}
- Medication History: {data['medication_history'] or 'None'}
- Patient Records / Clinical Notes:
{data['patient_records']}

Generate a care plan with exactly these four sections:

## 1. Problem List / Drug Therapy Problems (DTPs)
List the identified clinical issues and risks based on the diagnosis, medication, and patient history.

## 2. Goals (SMART)
List the primary therapeutic goal, safety goals, and process goals in SMART format.

## 3. Pharmacist Interventions / Plan
Cover dosing & administration, premedication, infusion rates (if applicable), hydration/renal protection, monitoring, and adverse event management.

## 4. Monitoring Plan & Lab Schedule
List pre-treatment labs, intra-treatment vitals schedule, and post-treatment follow-up labs.

Present this as a DRAFT for pharmacist review — not a finalized order.
"""


@require_http_methods(["GET"])
def form(request):
    return render(request, "careplan/form.html")


@require_http_methods(["POST"])
def generate(request):
    data = {
        "first_name": request.POST.get("first_name", ""),
        "last_name": request.POST.get("last_name", ""),
        "mrn": request.POST.get("mrn", ""),
        "provider": request.POST.get("provider", ""),
        "provider_npi": request.POST.get("provider_npi", ""),
        "primary_diagnosis": request.POST.get("primary_diagnosis", ""),
        "additional_diagnoses": request.POST.get("additional_diagnoses", ""),
        "medication_name": request.POST.get("medication_name", ""),
        "medication_history": request.POST.get("medication_history", ""),
        "patient_records": request.POST.get("patient_records", ""),
    }

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": build_prompt(data)}],
    )
    generated_plan = response.content[0].text

    plan_id = str(uuid.uuid4())
    care_plans[plan_id] = {**data, "plan": generated_plan}

    return render(request, "careplan/result.html", {
        "data": data,
        "plan": generated_plan,
        "plan_id": plan_id,
    })


@require_http_methods(["GET"])
def download(request, plan_id):
    entry = care_plans.get(plan_id)
    content = (
        f"CARE PLAN (DRAFT)\n"
        f"Patient: {entry['first_name']} {entry['last_name']} | MRN: {entry['mrn']}\n"
        f"Medication: {entry['medication_name']} | Primary Dx: {entry['primary_diagnosis']}\n"
        f"{'=' * 60}\n\n"
        f"{entry['plan']}"
    )
    response = HttpResponse(content, content_type="text/plain")
    response["Content-Disposition"] = f'attachment; filename="careplan_{entry["mrn"]}.txt"'
    return response
