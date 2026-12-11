"""Synthetic end-to-end tests for the optional public archive routes."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.sentinel_visibility.test_environmental_memory import NOW, report
from tools.sentinel_visibility.test_published_catalog import _make_new_revision, projection_fixture
from tools.sentinel_visibility.visibility_service import response_for


class EnvironmentalMemoryRouteTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.state = self.root / "rolling-state.json"
        self.state.write_text(json.dumps({
            "attempted_at": NOW.isoformat(),
            "failed": False,
            "report": report(),
        }), encoding="utf-8")
        self.catalog_path = self.root / "approved-public-projection.json"
        self.projection = projection_fixture()
        self.catalog_path.write_text(json.dumps(self.projection), encoding="utf-8")

    def tearDown(self):
        self.temporary.cleanup()

    @property
    def record_id(self):
        return self.projection["observations"][0]["id"]

    @property
    def record_version(self):
        return self.projection["observations"][0]["version"]

    def page(self, route, *, query=None, catalog_path=None, state=None):
        return response_for(
            state or self.state,
            now=NOW,
            route=route,
            query=query,
            catalog_path=catalog_path,
        )

    def test_discovery_searches_only_validated_catalog_and_links_exact_ids(self):
        status, page = self.page("/discovery", catalog_path=self.catalog_path)
        self.assertEqual(status, 200)
        self.assertIn(f'data-observation-id="{self.record_id}"', page.decode())
        self.assertIn(f"memory={self.record_id}&amp;version={self.record_version}#environmental-memory-record", page.decode())
        self.assertIn("approved retained record(s)", page.decode())
        self.assertIn("not a forest-change alert", page.decode())
        self.assertIn('<p class="why" data-why>', page.decode())
        self.assertNotIn("PRIVATE-RECEIPT-MUST-NOT-ENTER-CATALOG", page.decode())
        self.assertEqual(page.decode().count('class="evidence-xray" data-evidence-xray'), 2)

    def test_same_day_same_grid_products_keep_separate_search_destinations(self):
        first = next(item for item in self.projection["observations"] if item["grid"]["id"] == "T36MZE")
        second = copy.deepcopy(first)
        native_id = "S2A_36MZE_20261108_1_L2A"
        second["id"] = "fp-s2-scl-geta-20261108-t36mze-s2a-1"
        second["source"]["native_record_id"] = native_id
        second["source"]["datatake_id"] = "GS2A_20261108T081122_010000_N05.13"
        second["source"]["asset_uri"] = (
            "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/"
            f"36/M/ZE/2026/11/{native_id}/SCL.tif"
        )
        _make_new_revision(second, "d")
        self.projection["observations"].append(second)
        self.catalog_path.write_text(json.dumps(self.projection), encoding="utf-8")
        _, page = self.page("/discovery", catalog_path=self.catalog_path)
        markup = page.decode()
        for identifier in (first["id"], second["id"]):
            self.assertIn(f'data-observation-id="{identifier}"', markup)
            selected = next(item for item in self.projection["observations"] if item["id"] == identifier)
            self.assertIn(f'memory={identifier}&amp;version={selected["version"]}#environmental-memory-record', markup)

    def test_exact_archive_id_opens_same_record_in_atlas_and_lab(self):
        query = {"memory": [self.record_id], "version": [self.record_version]}
        for route in ("/atlas/geta", "/visibility"):
            with self.subTest(route=route):
                status, page = self.page(route, query=query, catalog_path=self.catalog_path)
                markup = page.decode()
                self.assertEqual(status, 200)
                self.assertIn(f'data-memory-record="{self.record_id}"', markup)
                self.assertIn(f'data-memory-version="{self.record_version}"', markup)
                self.assertIn(f"<code data-xray-id>{self.record_id}</code>", markup)
                self.assertIn("stable key uses a validated source item", markup)
                self.assertIn("current rolling report", markup)
                self.assertIn("Source asset evidence", markup)
                self.assertIn("WGS84 bounds", markup)
                self.assertIn("SCL code counts", markup)
                self.assertIn("terms SHA-256", markup)
                self.assertNotIn("&lt;time datetime", markup)
                self.assertIn("No other retained record in this grid is included", markup)
                self.assertNotIn("PRIVATE-RECEIPT-MUST-NOT-ENTER-CATALOG", markup)
        _, atlas = self.page("/atlas/geta", query=query, catalog_path=self.catalog_path)
        _, lab = self.page("/visibility", query=query, catalog_path=self.catalog_path)
        self.assertIn(
            f'class="evidence-xray-route" data-xray-route-link href="/visibility?memory={self.record_id}&amp;version={self.record_version}#environmental-memory-record"',
            atlas.decode(),
        )
        self.assertIn(
            f'class="evidence-xray-route" data-xray-route-link href="/atlas/geta?memory={self.record_id}&amp;version={self.record_version}#environmental-memory-record"',
            lab.decode(),
        )

    def test_revised_observation_links_open_exact_revision_and_legacy_link_fails_closed(self):
        original = self.projection["observations"][0]
        newer = copy.deepcopy(original)
        original["latest_captured"] = False
        newer["revision"] = original["revision"] + 1
        newer["latest_captured"] = True
        _make_new_revision(newer, "e")
        self.projection["observations"].append(newer)
        self.catalog_path.write_text(json.dumps(self.projection), encoding="utf-8")

        _, discovery = self.page("/discovery", catalog_path=self.catalog_path)
        self.assertIn(f'memory={self.record_id}&amp;version={original["version"]}#environmental-memory-record', discovery.decode())
        self.assertIn(f'memory={self.record_id}&amp;version={newer["version"]}#environmental-memory-record', discovery.decode())

        _, exact = self.page(
            "/atlas/geta",
            query={"memory": [self.record_id], "version": [original["version"]]},
            catalog_path=self.catalog_path,
        )
        self.assertIn(f'data-memory-version="{original["version"]}"', exact.decode())
        self.assertIn(f'<code>{original["version"]}</code>', exact.decode())

        _, legacy = self.page(
            "/atlas/geta", query={"memory": [self.record_id]}, catalog_path=self.catalog_path,
        )
        self.assertIn("Exact archived observation unavailable", legacy.decode())
        self.assertNotIn('data-memory-version=', legacy.decode())

    def test_aged_out_catalog_identity_is_never_replaced(self):
        status, page = self.page(
            "/atlas/geta", query={"memory": ["fp-s2-scl-geta-aged-out"]},
            catalog_path=self.catalog_path,
        )
        markup = page.decode()
        self.assertEqual(status, 200)
        self.assertIn("Exact archived observation unavailable", markup)
        self.assertNotIn('data-memory-record=', markup)
        self.assertNotIn("fp-s2-scl-geta-aged-out</code>", markup)

    def test_missing_or_invalid_catalog_does_not_disable_the_rolling_report(self):
        for path, expected in ((None, "not connected"), (self.root / "missing.json", "could not be verified")):
            with self.subTest(path=path):
                status, page = self.page("/visibility", catalog_path=path)
                markup = page.decode()
                self.assertEqual(status, 200)
                self.assertIn(expected, markup)
                self.assertIn("Report verified", markup)
                self.assertNotIn("memory=", markup)

    def test_expired_policy_hides_archive_but_keeps_rolling_report(self):
        self.projection["publication_policy"]["review_due"] = (NOW.date() - timedelta(days=1)).isoformat()
        self.catalog_path.write_text(json.dumps(self.projection), encoding="utf-8")
        status, page = self.page(
            "/visibility",
            query={"memory": [self.record_id], "version": [self.record_version]},
            catalog_path=self.catalog_path,
        )
        markup = page.decode()
        self.assertEqual(status, 200)
        self.assertIn("could not be verified", markup)
        self.assertIn("Report verified", markup)
        self.assertIn("Exact archived observation unavailable", markup)
        self.assertNotIn(f'data-memory-version="{self.record_version}"', markup)

    def test_archive_can_be_served_when_the_rolling_report_is_missing(self):
        missing_state = self.root / "missing-state.json"
        status, page = self.page(
            "/visibility", query={"memory": [self.record_id], "version": [self.record_version]},
            catalog_path=self.catalog_path, state=missing_state,
        )
        markup = page.decode()
        self.assertEqual(status, 200)
        self.assertIn("Visibility report unavailable", markup)
        self.assertIn(f'data-memory-record="{self.record_id}"', markup)


if __name__ == "__main__":
    unittest.main()
