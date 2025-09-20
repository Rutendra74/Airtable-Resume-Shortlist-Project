import os
import json
from pyairtable import Api
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("AIRTABLE_API_KEY")
BASE_ID = os.getenv("AIRTABLE_BASE_ID")

api = Api(API_KEY)

# Tables
applicants_table = api.table(BASE_ID, "Applicants")
personal_details_table = api.table(BASE_ID, "Personal Details")
work_experience_table = api.table(BASE_ID, "Work Experience")
salary_prefs_table = api.table(BASE_ID, "Salary Preferences")

LINK_FIELD = "Applicant"  # Name of the link field in child tables

def get_linked_records(child_table, parent_id, link_field=LINK_FIELD):
    """Fetch only child records linked to parent_id"""
    linked_records = []
    for record in child_table.all():
        linked_ids = record['fields'].get(link_field)
        if linked_ids:
            if isinstance(linked_ids, str):
                linked_ids = [linked_ids]
            if parent_id in linked_ids:
                linked_records.append(record)
    return linked_records

def compress_applicant(app_record):
    app_id = app_record['id']
    print(f"\nProcessing Applicant ID: {app_id}")

    # Get linked child records
    pd_records = get_linked_records(personal_details_table, app_id)
    we_records = get_linked_records(work_experience_table, app_id)
    sp_records = get_linked_records(salary_prefs_table, app_id)

    print(f"Personal Details found: {len(pd_records)}")
    print(f"Work Experience found: {len(we_records)}")
    print(f"Salary Preferences found: {len(sp_records)}")

    # Map fields to clean JSON
    personal_json = {}
    if pd_records:
        pd = pd_records[0]['fields']
        personal_json = {
            "name": pd.get("Name"),
            "location": pd.get("Location")
        }

    experience_json = []
    for we in we_records:
        w = we['fields']
        experience_json.append({
            "company": w.get("Company"),
            "title": w.get("Title")
        })

    salary_json = {}
    if sp_records:
        sp = sp_records[0]['fields']
        salary_json = {
            "rate": sp.get("Preferred Rate"),
            "currency": sp.get("Currency"),
            "availability": sp.get("Availability (hrs/week)")
        }

    # Final compressed JSON
    data = {
        "personal": personal_json,
        "experience": experience_json,
        "salary": salary_json
    }

    # Update Airtable
    applicants_table.update(app_id, {"Compressed JSON": json.dumps(data, indent=2)})
    print(f"Compressed JSON updated for Applicant ID: {app_id}")
    return data

def compress_all_applicants():
    for app in applicants_table.all():
        compress_applicant(app)

if __name__ == "__main__":
    compress_all_applicants()
    print("\nAll applicants compressed successfully.")
