"""Scraper for ARTIFEX SRL (CIF 18096610) jobs published on MultiJobs."""

import html
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone

CIF = "18096610"
COMPANY = "ARTIFEX SRL"
EMPLOYER_URL = "https://multijobs.ro/angajator/artifex-srl/6999"
UPLOAD_URL = "https://api.peviitor.ro/v1/scraper/jobs/upload/"
USER_AGENT = "artifex-srl-python-scraper"
CARD_SPLIT = 'class="col-xl-6 mj-jobs-card-2-container"'
TITLE_RE = re.compile(r'<a href="([^"]+)" class="mj-jobs-card-2-title">(.*?)</a>', re.S)
LOCATION_RE = re.compile(r'class="mj-jobs-card-2-location">.*?</span>(.*?)</a>', re.S)
COMPANY_RE = re.compile(r'class="mj-jobs-card-2-company">(.*?)<', re.S)
WORKMODE_RE = re.compile(
    r'Locatie job</div>\s*<div class="mj-jobs-tab-pane-content-info-data">(.*?)</div>',
    re.S,
)

# MultiJobs "Locatie job" (start of text) -> peviitor workmode
WORKMODE_BY_PREFIX = {
    "La sediu": "on-site",
    "Activitate pe teren": "on-site",
    "Remote": "remote",
    "Hibrid": "hybrid",
}
# MultiJobs writes localities without diacritics -> correct spelling
LOCALITY_FIXES = {
    "Focsani": "Focșani",
}


def fetch_html(url):
    """Download a page and return its HTML as text."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def clean_text(text):
    """Decode HTML entities (&amp; -> &) and collapse whitespace."""
    return " ".join(html.unescape(text).split())


def find_jobs(page_html):
    """Return the job cards listed on the employer page."""
    start = page_html.find('id="caseta-job-angajator"')
    if start == -1:
        return []
    jobs = []
    for card in page_html[start:].split(CARD_SPLIT)[1:]:
        title = TITLE_RE.search(card)
        location = LOCATION_RE.search(card)
        company = COMPANY_RE.search(card)
        if not title:
            continue
        jobs.append(
            {
                "url": title.group(1),
                "title": clean_text(title.group(2)),
                "location_raw": clean_text(location.group(1)) if location else "",
                "company_raw": clean_text(company.group(1)) if company else "",
            }
        )
    return jobs


def clean_location(raw_location):
    """'Focsani, Vrancea' -> 'Focșani' (locality only, no county)."""
    locality = raw_location.split(",")[0].strip()
    return LOCALITY_FIXES.get(locality, locality)


def convert_workmode(location_type):
    """'La sediu/punct de lucru (Focsani, Vrancea)' -> 'on-site', or None if unknown."""
    for prefix, workmode in WORKMODE_BY_PREFIX.items():
        if location_type.startswith(prefix):
            return workmode
    return None


def fetch_workmode(job_url):
    """Read the 'Locatie job' field from the job page."""
    match = WORKMODE_RE.search(fetch_html(job_url))
    return convert_workmode(clean_text(match.group(1))) if match else None


def is_valid(card):
    """Keep only cards that belong to our company."""
    return card["company_raw"] == COMPANY


def build_job(card, workmode=None):
    """Convert one MultiJobs card into the peviitor format."""
    job = {
        "url": card["url"],
        "title": card["title"],
        "company": COMPANY,
        "cif": CIF,
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "scraped",
    }
    locality = clean_location(card["location_raw"])
    if locality:
        job["location"] = [locality]
    if workmode:
        job["workmode"] = workmode
    return job


def has_pagination(page_html):
    """True if the employer page links to more pages of jobs."""
    return EMPLOYER_URL.split("multijobs.ro")[1] + "?" in page_html


def upload(jobs):
    """Send the jobs to peviitor and return the API's answer."""
    body = json.dumps(jobs, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        UPLOAD_URL,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    return urllib.request.urlopen(request, timeout=60).read().decode("utf-8")


def main():
    page_html = fetch_html(EMPLOYER_URL)
    if has_pagination(page_html):
        print(
            "WARNING: pagination detected - scraper must be updated to read all pages."
        )

    peviitor_jobs = []
    skipped = 0
    for card in find_jobs(page_html):
        if is_valid(card):
            peviitor_jobs.append(build_job(card, fetch_workmode(card["url"])))
        else:
            skipped += 1
            print("SKIPPED:", card["company_raw"], card["url"])

    print("Valid:", len(peviitor_jobs), "| Skipped:", skipped)
    print(json.dumps(peviitor_jobs, indent=2, ensure_ascii=False))

    if "--upload" in sys.argv:
        if peviitor_jobs:
            print("Uploading...")
            print(upload(peviitor_jobs))
        else:
            print("No valid jobs - nothing to upload.")
    else:
        print("DRY RUN - nothing was sent. Run with --upload to send the jobs.")


if __name__ == "__main__":
    main()
