# ARTIFEX SRL - Python scraper

Scraper for the jobs of **ARTIFEX SRL** (CIF 18096610, Focșani) published on MultiJobs:
https://multijobs.ro/angajator/artifex-srl/6999

## How it works

1. Downloads the employer page from MultiJobs and reads the job cards (title, link, locality).
2. Keeps only the cards signed "ARTIFEX SRL".
3. Opens every job page and reads "Locatie job" to set the work mode (on-site / remote / hybrid).
4. Converts the jobs to the peviitor format (locality only, with diacritics).
5. With `--upload`, sends them to the peviitor API.
6. Prints a warning if the employer page ever gets pagination.

## Run

    python scraper.py            # dry run, prints the jobs
    python scraper.py --upload   # sends the jobs to peviitor

## Tests

    python -m unittest discover tests -v
