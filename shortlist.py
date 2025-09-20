import os
import json
from pyairtable import Api
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("AIRTABLE_API_KEY")
BASE_ID = os.getenv("AIRTABLE_BASE_ID")

# Initialize Airtable API
api = Api(API_KEY)
applicants_table = api.table(BASE_ID, "Applicants")
shortlisted_table = api.table(BASE_ID, "Shortlisted Leads")

TIER1_COMPANIES = ['Google', 'Meta', 'OpenAI', 'Apple', 'Microsoft']
ALLOWED_LOCATIONS = ['US', 'Canada', 'UK', 'Germany', 'India']
LLM_SCORE_THRESHOLD = 6  # optional threshold for scoring

def should_shortlist(applicant_json, llm_score):
    """Return True if applicant meets all shortlisting criteria."""
    data = applicant_json

    # Experience
    exp_years = sum([w.get('years', 0) for w in data.get('experience', [])])
    worked_tier1 = any(w.get('company') in TIER1_COMPANIES for w in data.get('experience', []))
    experience_ok = exp_years >= 4 or worked_tier1

    # Compensation
    salary = data.get('salary', {})
    rate_ok = salary.get('rate', 0) <= 100
    availability_ok = salary.get('availability', 0) >= 20

    # Location
    location = data.get('personal', {}).get('location', '')
    # Simplify location check if city,state format
    if ',' in location:
        location = location.split(',')[-1].strip()
    location_ok = location in ALLOWED_LOCATIONS

    # LLM Score
    llm_ok = llm_score >= LLM_SCORE_THRESHOLD

    return experience_ok and rate_ok and availability_ok and location_ok and llm_ok

def auto_shortlist_applicants():
    all_applicants = applicants_table.all()
    for record in all_applicants:
        applicant_id = record['id']
        compressed_json_str = record['fields'].get('Compressed JSON', '{}')
        llm_score = record['fields'].get('LLM Score', 0)

        try:
            applicant_data = json.loads(compressed_json_str)
        except json.JSONDecodeError:
            print(f"Invalid JSON for applicant {applicant_id}")
            continue

        if should_shortlist(applicant_data, llm_score):
            # Create a new record in Shortlisted Leads table
            shortlisted_table.create({
                "Applicant": [applicant_id],
                "Compressed JSON": json.dumps(applicant_data, indent=2),
                "Score Reason": f"LLM Score: {llm_score}, Criteria matched"
            })
            print(f"Applicant {applicant_id} short-listed!")
        else:
            print(f"Applicant {applicant_id} did not meet criteria.")

if __name__ == "__main__":
    auto_shortlist_applicants()
    print("Shortlisting completed.")
