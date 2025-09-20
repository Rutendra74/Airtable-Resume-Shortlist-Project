import os
import json
from pyairtable import Api
from dotenv import load_dotenv
import ollama

load_dotenv()

# ---------------------------
# Airtable setup
# ---------------------------
API_KEY = os.getenv("AIRTABLE_API_KEY")
BASE_ID = os.getenv("AIRTABLE_BASE_ID")

api = Api(API_KEY)
applicants_table = api.table(BASE_ID, "Applicants")

# ---------------------------
# Ollama setup
# ---------------------------
client=ollama.Client()

# ---------------------------
# Helper parser
# ---------------------------
def parse_ollama_response(response_text):
    """Parse Ollama output into summary, score, and follow-ups."""
    summary = ""
    score = 0
    followups = ""

    lines = [line.strip() for line in response_text.splitlines()]

    in_followups = False
    for line in lines:
        if line.startswith("Summary:"):
            summary = line.replace("Summary:", "").strip()
            in_followups = False
        elif line.startswith("Score:"):
            try:
                score = int(line.replace("Score:", "").strip())
            except:
                score = 0
            in_followups = False
        elif line.startswith("Follow-Ups:"):
            in_followups = True
        elif in_followups and line.startswith("•"):
            followups += line + "\n"

    return summary, score, followups.strip()

# ---------------------------
# Main evaluation
# ---------------------------
def evaluate_applicant(app_record):
    # Get compressed JSON
    compressed_json = app_record['fields'].get('Compressed JSON')
    if not compressed_json:
        print(f"No compressed JSON for Applicant ID: {app_record['id']}")
        return

    # Parse JSON
    data = json.loads(compressed_json)

    # Generate prompt
    prompt = f"""
You are a recruiting analyst. Given this JSON applicant profile, do four things:
1. Provide a concise 75-word summary.
2. Rate overall candidate quality from **from 1 to 10** based on experience, skills, and salary fit. Do not return 0 unless absolutely no info is provided.
3. Suggest up to three follow-up questions to clarify gaps.

Return exactly:
Summary: <text>
Score: <integer>
Follow-Ups: <bullet list>

Applicant JSON:
{json.dumps(data, indent=2)}
"""

    # Call Ollama
    response = client.chat(
        model="llama3.2",
        messages=[{"role": "user", "content": prompt}]
    )

    # Extract text from Ollama response
    result_text = response.message.content

    # Parse results
    summary, score, followups = parse_ollama_response(result_text)

    # Update Airtable
    applicants_table.update(app_record['id'], {
        "LLM Summary": summary,
        "LLM Score": score,
        "LLM Follow ups": followups
    })

    print(f"Processed Applicant ID: {app_record['id']}")
    print(f"Summary: {summary}")
    print(f"Score: {score}")
    print(f"Follow-Ups:\n{followups}")
    print("-----")

def evaluate_all_applicants():
    all_records = applicants_table.all()
    for record in all_records:
        evaluate_applicant(record)
    print("All applicants evaluated successfully.")

# ---------------------------
# Run
# ---------------------------
if __name__ == "__main__":
    evaluate_all_applicants()
