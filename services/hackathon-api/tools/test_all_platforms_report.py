import os
import tempfile
import unittest
from pathlib import Path

import all_platforms_report as scraper


class ReportScraperTests(unittest.TestCase):
    def setUp(self):
        scraper.ALL_EVENTS.clear()
        scraper.SOURCE_STATUS.clear()

    def test_clean_text_preserves_words_containing_none(self):
        self.assertEqual(scraper.clean_text("None of the above"), "None of the above")
        self.assertEqual(scraper.clean_text("null"), "Not provided")
        self.assertEqual(scraper.clean_text("<b>Open</b>  call"), "Open call")

    def test_find_event_list_finds_nested_api_items(self):
        payload = {"data": {"results": [{"title": "Build challenge"}]}}
        self.assertEqual(scraper.find_event_list(payload), [{"title": "Build challenge"}])

    def test_remove_duplicates_uses_event_url(self):
        scraper.ALL_EVENTS.extend([
            scraper.make_event("Unstop", "Build challenge", url="https://unstop.com/event/1"),
            scraper.make_event("Unstop", "Build challenge duplicate", url="https://unstop.com/event/1"),
        ])
        self.assertEqual(len(scraper.remove_duplicates()), 1)

    def test_remove_duplicates_keeps_other_platforms_and_title_only_records(self):
        scraper.ALL_EVENTS.extend([
            scraper.make_event("Unstop", "Build challenge", url="https://example.org/event/1"),
            scraper.make_event("Devpost", "Build challenge", url="https://example.org/event/1"),
            scraper.make_event("Unstop", "No link event"),
            scraper.make_event("Unstop", "No link event"),
        ])
        self.assertEqual(len(scraper.remove_duplicates()), 4)

    def test_text_report_contains_event_fields_and_source_status(self):
        event = scraper.make_event(
            "Unstop", "Build challenge", organizer="KAHE", location="Coimbatore",
            mode="Online", start_date="2026-12-20", deadline="2026-12-18",
            prize="Not provided", team_size="Not provided",
            eligibility="Students", description="Create a prototype",
            url="https://unstop.com/event/1",
        )
        scraper.mark_status("Unstop", 1)
        with tempfile.TemporaryDirectory() as temp_dir:
            original_cwd = os.getcwd()
            try:
                os.chdir(temp_dir)
                scraper.create_text_report([event])
                report = Path("all_hackathons.txt").read_text(encoding="utf-8")
            finally:
                os.chdir(original_cwd)
        for expected in ("Build challenge", "Organizer             : KAHE", "Coimbatore", "Students", "https://unstop.com/event/1", "Platform : Unstop"):
            self.assertIn(expected, report)


if __name__ == "__main__":
    unittest.main()
