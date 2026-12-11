import copy
import json
import subprocess
import sys
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import TestCase

from tools.sentinel_visibility.build_visibility_page import CHECK_MAX_AGE, render
from tools.sentinel_visibility.project_visibility import project


CHECK = datetime(2026, 11, 15, 8, tzinfo=UTC)
ROOT = Path(__file__).resolve().parents[2]


def tile(grid, sampled, visible):
    counts = [0] * 12
    counts[4], counts[8] = visible, sampled - visible
    return {
        "tile": grid,
        "sampled_centres": sampled,
        "surface_classified_visible": visible,
        "vegetation_classified_visible": visible,
        "scl_counts_0_to_11": counts,
        "source_url": "https://example.invalid/private-receipt",
        "item_id": "<script>do-not-publish</script>",
        "etag": "private-source-tag",
    }


def report():
    return {
        "schema": "forestproof.sentinel2_visibility.v1",
        "area": "Provisional Geta research rectangle",
        "bounds_wgs84": [36.60, -0.49, 36.63, -0.46],
        "native_resolution_metres": 20,
        "checked_at": CHECK.isoformat(),
        "acquisitions": [
            {"date": "2026-11-08", "tiles": [tile("36MZE", 27722, 6424), tile("37MBV", 27724, 7675)]},
            {"date": "2026-11-10", "tiles": [tile("37MBV", 27724, 12), tile("36MZE", 27722, 0)]},
        ],
    }


class TestPublication(TestCase):
    def test_projection_sorts_rows_and_retains_only_allowlisted_data(self):
        snapshot = project(report(), now=CHECK)
        latest, earlier = snapshot["acquisitions"]
        self.assertGreater(latest["date"], earlier["date"])
        self.assertEqual([
            (tile["grid"], tile["sampled"], tile["visible"], tile["vegetation"])
            for tile in latest["tiles"]
        ], [("T36MZE", 27722, 0, 0), ("T37MBV", 27724, 12, 12)])
        self.assertEqual([tile["observation_id"] for tile in latest["tiles"]], [
            "fp-s2-scl-geta-20261110-t36mze", "fp-s2-scl-geta-20261110-t37mbv",
        ])
        self.assertEqual(set(snapshot), {"checked", "acquisitions"})

    def test_page_distinguishes_zero_small_nonzero_and_unavailable(self):
        page = render(project(report(), now=CHECK), now=CHECK)
        self.assertIn("0 of 27,722 visible", page)
        self.assertIn("12 of 27,724 visible", page)
        self.assertIn("&lt;0.1%", page)
        self.assertIn("Report verified", page)
        self.assertIn("Contains modified Copernicus Sentinel data [2026]", page)
        for text in ("example.invalid", "private-source-tag", "do-not-publish", "36.63", "-0.46"):
            self.assertNotIn(text, page)
        unavailable = render(None, now=CHECK)
        self.assertIn("Visibility report unavailable", unavailable)
        self.assertNotIn("0 of", unavailable)

    def test_private_file_remains_self_contained(self):
        snapshot = project(report(), now=CHECK)
        private_page = render(snapshot, now=CHECK)
        self.assertNotIn('href="/assets/', private_page)
        self.assertNotIn('src="/assets/', private_page)
        self.assertNotIn("data-visibility-explorer", private_page)
        self.assertIn("12 of 27,724 visible", private_page)
        public_page = render(snapshot, now=CHECK, public=True)
        self.assertIn('src="/assets/visibility.js"', public_page)
        self.assertIn("data-visibility-explorer", public_page)
        self.assertIn('class="evidence-xray" data-evidence-xray data-xray-dynamic', public_page)
        self.assertIn('data-xray-id>fp-s2-scl-geta-20261108-t36mze</code>', public_page)
        self.assertIn('data-xray-visible>6,424</span>', public_page)
        self.assertIn('data-xray-unassessed>21,298</span>', public_page)
        self.assertIn('data-xray-destination="atlas"', public_page)
        self.assertIn('href="/atlas/geta?observation=fp-s2-scl-geta-20261108-t36mze&amp;grid=T36MZE&amp;date=2026-11-08#obs-fp-s2-scl-geta-20261108-t36mze"', public_page)
        self.assertIn('data-time-exact="2026-11-08" href="/atlas/geta?observation=fp-s2-scl-geta-20261108-t36mze&amp;grid=T36MZE&amp;date=2026-11-08#obs-fp-s2-scl-geta-20261108-t36mze"', public_page)
        self.assertIn('data-time-exact="2026-11-13" href="/atlas/geta?observation=fp-s2-scl-geta-20261113-t36mze&amp;grid=T36MZE&amp;date=2026-11-13#obs-fp-s2-scl-geta-20261113-t36mze"', public_page)
        self.assertIn("If that record has left the rolling report, Atlas will say it is unavailable instead of substituting a different pass.", public_page)
        self.assertNotIn("private-source-tag", public_page)

    def test_evidence_xray_follows_an_exact_requested_observation(self):
        snapshot = project(report(), now=CHECK)
        page = render(snapshot, now=CHECK, public=True, requested={
            "observation": ["fp-s2-scl-geta-20261110-t37mbv"],
            "date": ["2026-11-10"],
            "grid": ["T37MBV"],
        })
        self.assertIn('data-xray-id>fp-s2-scl-geta-20261110-t37mbv</code>', page)
        self.assertIn('data-xray-date datetime="2026-11-10">2026-11-10</time>', page)
        self.assertIn('data-xray-grid>T37MBV</span>', page)
        self.assertIn('data-xray-visible>12</span>', page)
        self.assertIn('href="/atlas/geta?observation=fp-s2-scl-geta-20261110-t37mbv&amp;grid=T37MBV&amp;date=2026-11-10#obs-fp-s2-scl-geta-20261110-t37mbv"', page)

    def test_overdue_report_keeps_same_scene_and_check_dates(self):
        snapshot = project(report(), now=CHECK)
        now = CHECK + CHECK_MAX_AGE
        page = render(snapshot, now=now)
        self.assertIn("Source check overdue", page)
        self.assertIn("Most recent verified report".lower(), page.lower())
        self.assertIn("10 Nov 2026", page)
        self.assertIn("15 Nov 2026, 11:00 EAT", page)
        self.assertIn("12 of 27,724 visible", page)

    def test_invalid_area_counts_tiles_and_dates_are_rejected(self):
        def bad_count(data):
            data["acquisitions"][0]["tiles"][0]["surface_classified_visible"] = True

        def duplicate_day(data):
            data["acquisitions"][0]["date"] = data["acquisitions"][1]["date"]

        def same_grid(data):
            data["acquisitions"][0]["tiles"][1] = copy.deepcopy(data["acquisitions"][0]["tiles"][0])

        changes = [
            lambda data: data.update(bounds_wgs84=[0, 0, 0.5, 0.5]),
            lambda data: data.update(checked_at=(CHECK + timedelta(seconds=1)).isoformat()),
            lambda data: data.update(checked_at="2026-11-15T08:00:00"),
            bad_count,
            duplicate_day,
            same_grid,
            lambda data: data["acquisitions"][0].update(date="2026-11-16"),
        ]
        for change in changes:
            with self.subTest(change=change):
                invalid = report()
                change(invalid)
                with self.assertRaises(ValueError):
                    project(invalid, now=CHECK)

    def test_invalid_replacement_preserves_last_output(self):
        with tempfile.TemporaryDirectory() as temp:
            report_path = Path(temp) / "input.json"
            page_path = Path(temp) / "page.html"
            report_path.write_text(json.dumps({"schema": "wrong source"}), encoding="utf-8")
            page_path.write_text("previous output", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "tools.sentinel_visibility.build_visibility_page",
                 "--report", str(report_path), "--output", str(page_path)],
                cwd=ROOT, capture_output=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(page_path.read_text(encoding="utf-8"), "previous output")
