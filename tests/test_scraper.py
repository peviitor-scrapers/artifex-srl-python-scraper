import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scraper

CARD = """
<div class="col-xl-6 mj-jobs-card-2-container">
  <a href="https://multijobs.ro/job/{slug}/{id}" class="mj-jobs-card-2-title">{title}</a>
  <a href="https://multijobs.ro/job/{slug}/{id}" class="mj-jobs-card-2-location">
    <span class="fa fa-map-marker-alt"></span>{location}
  </a>
  <a href="https://multijobs.ro/job/{slug}/{id}" class="mj-jobs-card-2-company">{company}<span class="verified-badge"></span></a>
</div>
"""

RECOMMENDED = CARD.format(
    slug="other", id=1, title="Other job", location="Cluj, Cluj", company="OTHER SRL"
)
OWN_1 = CARD.format(
    slug="controller",
    id=3226,
    title="Controller &amp; analyst",
    location="Focsani, Vrancea",
    company="ARTIFEX SRL",
)
OWN_2 = CARD.format(
    slug="croitor",
    id=3300,
    title="Croitor",
    location="Focsani, Vrancea",
    company="ARTIFEX S.R.L.",
)

EMPLOYER_HTML = (
    RECOMMENDED + '<div id="caseta-job-angajator">' + OWN_1 + OWN_2 + "</div>"
)


def make_card(location_raw="Focsani, Vrancea", company_raw="ARTIFEX SRL"):
    return {
        "url": "https://multijobs.ro/job/controller/3226",
        "title": "Controller",
        "location_raw": location_raw,
        "company_raw": company_raw,
    }


class TestFindJobs(unittest.TestCase):
    def test_reads_only_employer_box(self):
        urls = [job["url"] for job in scraper.find_jobs(EMPLOYER_HTML)]
        self.assertEqual(
            urls,
            [
                "https://multijobs.ro/job/controller/3226",
                "https://multijobs.ro/job/croitor/3300",
            ],
        )

    def test_decodes_title(self):
        self.assertEqual(
            scraper.find_jobs(EMPLOYER_HTML)[0]["title"], "Controller & analyst"
        )

    def test_reads_location_and_company(self):
        job = scraper.find_jobs(EMPLOYER_HTML)[0]
        self.assertEqual(job["location_raw"], "Focsani, Vrancea")
        self.assertEqual(job["company_raw"], "ARTIFEX SRL")

    def test_no_employer_box(self):
        self.assertEqual(scraper.find_jobs(RECOMMENDED), [])


class TestCleanLocation(unittest.TestCase):
    def test_adds_diacritics(self):
        self.assertEqual(scraper.clean_location("Focsani, Vrancea"), "Focșani")

    def test_unknown_locality_kept(self):
        self.assertEqual(scraper.clean_location("Adjud, Vrancea"), "Adjud")

    def test_empty(self):
        self.assertEqual(scraper.clean_location(""), "")


class TestConvertWorkmode(unittest.TestCase):
    def test_on_site(self):
        self.assertEqual(
            scraper.convert_workmode("La sediu/punct de lucru (Focsani, Vrancea)"),
            "on-site",
        )

    def test_field_work(self):
        self.assertEqual(
            scraper.convert_workmode("Activitate pe teren (Focsani, Vrancea)"),
            "on-site",
        )

    def test_remote(self):
        self.assertEqual(scraper.convert_workmode("Remote"), "remote")

    def test_unknown(self):
        self.assertIsNone(scraper.convert_workmode("Something new"))


class TestIsValid(unittest.TestCase):
    def test_own_company(self):
        self.assertTrue(scraper.is_valid(make_card()))

    def test_other_spelling_is_skipped(self):
        self.assertFalse(scraper.is_valid(make_card(company_raw="ARTIFEX S.R.L.")))


class TestBuildJob(unittest.TestCase):
    def test_fields(self):
        job = scraper.build_job(make_card(), "on-site")
        self.assertEqual(job["company"], "ARTIFEX SRL")
        self.assertEqual(job["cif"], "18096610")
        self.assertEqual(job["location"], ["Focșani"])
        self.assertEqual(job["workmode"], "on-site")
        self.assertEqual(job["status"], "scraped")
        self.assertRegex(job["date"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_no_workmode_no_location(self):
        job = scraper.build_job(make_card(location_raw=""))
        self.assertNotIn("workmode", job)
        self.assertNotIn("location", job)


class TestHasPagination(unittest.TestCase):
    def test_no_pagination(self):
        self.assertFalse(scraper.has_pagination(EMPLOYER_HTML))

    def test_pagination_link(self):
        html = (
            EMPLOYER_HTML
            + '<a href="https://multijobs.ro/angajator/artifex-srl/6999?p=2">2</a>'
        )
        self.assertTrue(scraper.has_pagination(html))


if __name__ == "__main__":
    unittest.main()
