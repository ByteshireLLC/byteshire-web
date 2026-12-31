#!/usr/bin/env python3
"""Tests for how scripts/import-app.py turns MARKETING.md into release history.

Run: python3 tests/test_import_app.py
"""
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts/import-app.py"
spec = importlib.util.spec_from_file_location("import_app", SCRIPT)
import_app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(import_app)

LIVE = {"version": "2.3.1", "currentVersionReleaseDate": "2026-12-23T23:02:41Z"}


def marketing(*notes):
    sections = "\n\n".join(f"**{heading}:**\n\n```\n{text}\n```" for heading, text in notes)
    return f"# App\n\n## What's New\n\n{sections}\n\n## Keywords\n"


def summary(entries):
    return [(entry["version"], entry["blocks"][0]["text"] if entry["blocks"] else None) for entry in entries]


class ListingBlocks(unittest.TestCase):
    def test_a_capitals_line_on_its_own_is_a_heading(self):
        self.assertEqual(
            import_app.blocks("Intro.\n\nBUILD ONE\n\n• Mass\n• Spin\n\nTAKE THE TOUR\n\nTurn on Orbit."),
            [
                {"type": "p", "text": "Intro."},
                {"type": "h", "text": "BUILD ONE"},
                {"type": "ul", "items": ["Mass", "Spin"]},
                {"type": "h", "text": "TAKE THE TOUR"},
                {"type": "p", "text": "Turn on Orbit."},
            ],
        )

    def test_a_short_line_on_its_own_in_plain_case_stays_a_paragraph(self):
        self.assertEqual(import_app.blocks("Bug fixes"), [{"type": "p", "text": "Bug fixes"}])


class Releases(unittest.TestCase):
    def test_separate_platform_notes_make_one_entry_with_the_iphone_text(self):
        ios, mac = ("Previous — v2.3.1 (iOS, shipped)", "For iPhone."), ("Previous — v2.3.1, Mac (shipped)", "For Mac.")
        for order in ((ios, mac), (mac, ios)):
            with self.subTest(first=order[0][0]):
                self.assertEqual(summary(import_app.releases(marketing(*order), LIVE)), [("2.3.1", "For iPhone.")])

    def test_a_version_that_shipped_only_on_the_mac_is_listed(self):
        text = marketing(
            ("Previous — v2.3.1 (iOS, shipped)", "Newest."),
            ("Previous — v2.3 (shipped on Mac; iOS replaced by 2.3.1)", "Mac only."),
        )
        self.assertEqual(summary(import_app.releases(text, LIVE)), [("2.3.1", "Newest."), ("2.3", "Mac only.")])

    def test_a_draft_is_public_only_once_its_version_is_live(self):
        text = marketing(
            ("Draft (v2.3.2)", "Not out yet."),
            ("Draft (v2.3.2, Mac)", "Not out yet."),
            ("Draft (v2.3.1)", "Live."),
        )
        self.assertEqual(summary(import_app.releases(text, LIVE)), [("2.3.1", "Live.")])

    def test_an_unshipped_version_is_left_out(self):
        text = marketing(("Previous — v2.3.1 (shipped)", "Live."), ("Previous — v2.2.1 (not shipped)", "Never out."))
        self.assertEqual(summary(import_app.releases(text, LIVE)), [("2.3.1", "Live.")])

    def test_earlier_imports_keep_their_dates_and_first_release(self):
        text = marketing(("Previous — v2.3.1 (shipped)", "Live."), ("Previous — v2.1.1 (shipped)", "Older."))
        earlier = [
            {"version": "2.1.1", "blocks": [], "date": "2026-11-03"},
            {"version": "1.0", "blocks": [], "date": "2026-06-20"},
        ]
        entries = import_app.releases(text, LIVE, earlier)
        self.assertEqual(summary(entries), [("2.3.1", "Live."), ("2.1.1", "Older."), ("1.0", None)])
        self.assertEqual([entry.get("date") for entry in entries], ["2026-12-23", "2026-11-03", "2026-06-20"])

    def test_versions_sort_by_number_not_text(self):
        live = {**LIVE, "version": "1.10"}
        text = marketing(("Previous — v1.9 (shipped)", "Nine."), ("Previous — v1.10 (shipped)", "Ten."))
        self.assertEqual(summary(import_app.releases(text, live)), [("1.10", "Ten."), ("1.9", "Nine.")])

    def test_a_first_release_needs_no_notes(self):
        self.assertEqual(summary(import_app.releases("# App\n", LIVE)), [("2.3.1", None)])

    def test_a_later_live_version_without_notes_stops_the_import(self):
        with self.assertRaises(SystemExit):
            import_app.releases(marketing(("Previous — v2.2 (shipped)", "Older.")), LIVE)


if __name__ == "__main__":
    unittest.main()
