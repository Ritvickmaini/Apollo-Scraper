import requests
import csv
import time
import os

API_KEY = "NzMXMvA6HYFNqjPMTRIBiQ"
BASE_URL = "https://api.apollo.io/api/v1/contacts/search"

headers = {
    "Content-Type": "application/json",
    "Cache-Control": "no-cache",
    "x-api-key": API_KEY
}

payload = {
    "contact_email_status": [""],
    "person_seniorities": [""],
    "person_departments": [""],
    "organization_num_employees_ranges": [""],
    "person_locations": [
        "Liverpool, United Kingdom"
        ],
    "page": 1,
    "per_page": 50,  # Increased from 50 to 200
    "sort_by_field": "",
    "sort_ascending": False
}
csv_file = "unlocked_contacts.csv"
existing_linkedin_urls = set()

# Load existing LinkedIn URLs to avoid duplicates
if os.path.exists(csv_file):
    with open(csv_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            existing_linkedin_urls.add(row["LinkedIn"].strip())

# Prepare to append new data to CSV
fieldnames = ["Name", "Job Title", "Location", "Email", "LinkedIn"]
file_exists = os.path.exists(csv_file)
csv_file_handle = open(csv_file, "a", newline='', encoding="utf-8")
csv_writer = csv.DictWriter(csv_file_handle, fieldnames=fieldnames)
if not file_exists:
    csv_writer.writeheader()

# Config
MAX_RETRIES = 3
RETRY_DELAY = 5
REQUEST_DELAY = 1  # Add delay between calls
api_calls = 0

# Resume from last page
page = 1
if os.path.exists("last_page.txt"):
    with open("last_page.txt", "r") as f:
        try:
            page = int(f.read().strip())
        except ValueError:
            page = 1

try:
    while True:
        print(f"📄 Fetching page {page}...")
        payload["page"] = page

        for attempt in range(MAX_RETRIES):
            response = requests.post(BASE_URL, headers=headers, json=payload)
            if response.status_code == 200:
                api_calls += 1
                print(f"✅ API calls used: {api_calls} / 2000")
                break
            elif attempt < MAX_RETRIES - 1:
                print(f"⚠️ Retry {attempt + 1} in {RETRY_DELAY}s...")
                time.sleep(RETRY_DELAY)
            else:
                print(f"❌ Error: {response.status_code} - {response.text}")
                response = None
                break

        if not response or response.status_code != 200:
            continue

        contacts = response.json().get("contacts", [])
        if not contacts:
            print("✅ No more contacts found. Scraping complete.")
            break

        for c in contacts:
            linkedin_url = (c.get("linkedin_url") or "N/A").strip()
            if linkedin_url in existing_linkedin_urls:
                continue

            contact_data = {
                "Name": (c.get("name") or "N/A").strip(),
                "Job Title": (c.get("title") or "N/A").strip(),
                "Location": (c.get("city") or "N/A").strip(),
                "Email": (c.get("email") or "N/A").strip(),
                "LinkedIn": linkedin_url
            }

            csv_writer.writerow(contact_data)
            csv_file_handle.flush()
            existing_linkedin_urls.add(linkedin_url)

        page += 1
        with open("last_page.txt", "w") as f:
            f.write(str(page))

        time.sleep(REQUEST_DELAY)

except KeyboardInterrupt:
    print("\n⏹️ Interrupted by user. Progress saved.")

finally:
    csv_file_handle.close()
    print(f"\n✅ Done! Total unique contacts in file: {len(existing_linkedin_urls)}")
