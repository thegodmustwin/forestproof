"""Synthetic validation and fail-closed tests for the public catalog reader."""

from __future__ import annotations

import copy
from datetime import UTC, datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.sentinel_visibility.environmental_memory import ingest, public_projection
from tools.sentinel_visibility.project_visibility import observation_id
from tools.sentinel_visibility.published_catalog import (
    load_public_catalog,
    read_public_catalog,
    resolve_memory_request,
    validate_public_catalog,
)
from tools.sentinel_visibility.test_environmental_memory import NOW, approved_policy, report


def projection_fixture():
    with TemporaryDirectory() as temporary:
        database = Path(temporary) / "memory.sqlite3"
        policy = approved_policy()
        ingest(report(), policy=policy, database=database, now=NOW)
        return public_projection(policy=policy, database=database, now=NOW)


class PublishedCatalogTests(unittest.TestCase):
    def test_valid_export_is_readable_as_source_native_history(self):
        catalog = validate_public_catalog(projection_fixture(), now=NOW)
        self.assertEqual(catalog["state"], "available")
        self.assertEqual(len(catalog["observations"]), 2)
        record = catalog["observations"][0]
        self.assertEqual(record["source"]["provider"], "Copernicus Sentinel-2")
        self.assertEqual(record["measurement"]["unassessed_centres"],
                         record["measurement"]["sampled_centres"]
                         - record["measurement"]["surface_classified_visible"])

    def test_same_day_same_grid_products_remain_distinct(self):
        projection = projection_fixture()
        original = next(record for record in projection["observations"] if record["grid"]["id"] == "T36MZE")
        second = copy.deepcopy(original)
        item_id = "S2A_36MZE_20261108_1_L2A"
        second["id"] = observation_id(datetime.fromisoformat(second["acquisition"]["date"]).date(), "T36MZE", item_id)
        second["version"] = "c" * 64
        second["revision"] = 1
        second["latest_captured"] = True
        second["source"]["native_record_id"] = item_id
        second["source"]["datatake_id"] = "GS2A_20261108T081122_010000_N05.13"
        second["source"]["asset_uri"] = (
            "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/"
            f"36/M/ZE/2026/11/{item_id}/SCL.tif"
        )
        projection["observations"].append(second)
        catalog = validate_public_catalog(projection, now=NOW)
        same_day_grid = [
            item for item in catalog["observations"]
            if item["acquisition"]["date"] == "2026-11-08" and item["grid"]["id"] == "T36MZE"
        ]
        self.assertEqual(len(same_day_grid), 2)
        self.assertNotEqual(same_day_grid[0]["id"], same_day_grid[1]["id"])

    def test_stale_policy_disables_projection(self):
        projection = projection_fixture()
        projection["publication_policy"]["review_due"] = "2026-12-08"
        with self.assertRaisesRegex(ValueError, "overdue"):
            validate_public_catalog(projection, now=NOW)

    def test_publication_permissions_are_required(self):
        projection = projection_fixture()
        projection["publication_policy"]["permissions"]["publish_derived_measurements"] = False
        with self.assertRaisesRegex(ValueError, "permissions"):
            validate_public_catalog(projection, now=NOW)

    def test_schema_and_allowlist_fail_closed(self):
        projection = projection_fixture()
        projection["private_receipt"] = "must never enter a public projection"
        with self.assertRaisesRegex(ValueError, "document"):
            validate_public_catalog(projection, now=NOW)
        projection = projection_fixture()
        projection["schema"] = "forestproof.environmental_memory.public_catalog.v1"
        with self.assertRaisesRegex(ValueError, "schema"):
            validate_public_catalog(projection, now=NOW)

    def test_observation_identity_and_counts_are_revalidated(self):
        projection = projection_fixture()
        projection["observations"][0]["id"] = "wrong-record"
        with self.assertRaisesRegex(ValueError, "key does not match"):
            validate_public_catalog(projection, now=NOW)
        projection = projection_fixture()
        projection["observations"][0]["measurement"]["surface_classified_visible"] += 1
        with self.assertRaisesRegex(ValueError, "do not reconcile"):
            validate_public_catalog(projection, now=NOW)

    def test_duplicate_observation_ids_are_rejected(self):
        projection = projection_fixture()
        projection["observations"].append(copy.deepcopy(projection["observations"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate observation versions"):
            validate_public_catalog(projection, now=NOW)

    def test_multiple_revisions_of_one_observation_are_valid_but_unpinned_links_are_ambiguous(self):
        projection = projection_fixture()
        original = projection["observations"][0]
        newer = copy.deepcopy(original)
        original["latest_captured"] = False
        newer["version"] = "f" * 64
        newer["revision"] = original["revision"] + 1
        newer["latest_captured"] = True
        projection["observations"].append(newer)
        catalog = validate_public_catalog(projection, now=NOW)

        found, requested, unavailable = resolve_memory_request(
            catalog, {"memory": [original["id"],], "version": [original["version"]]},
        )
        self.assertTrue(requested)
        self.assertFalse(unavailable)
        self.assertEqual(found["version"], original["version"])
        self.assertEqual(resolve_memory_request(catalog, {"memory": [original["id"]]}), (None, True, True))
        self.assertEqual(resolve_memory_request(
            catalog, {"memory": [original["id"]], "version": ["0" * 64]},
        ), (None, True, True))

    def test_absent_or_invalid_file_does_not_activate_catalog(self):
        self.assertEqual(load_public_catalog(None, now=NOW)["state"], "disabled")
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "missing.json"
            self.assertEqual(load_public_catalog(path, now=NOW)["state"], "unavailable")
            path.write_text(json.dumps({"schema": "wrong"}), encoding="utf-8")
            self.assertEqual(load_public_catalog(path, now=NOW)["state"], "unavailable")

    def test_exact_memory_selection_never_uses_a_different_record(self):
        catalog = validate_public_catalog(projection_fixture(), now=NOW)
        identifier = catalog["observations"][0]["id"]
        found, requested, unavailable = resolve_memory_request(catalog, {"memory": [identifier]})
        self.assertTrue(requested)
        self.assertFalse(unavailable)
        self.assertEqual(found["id"], identifier)
        self.assertEqual(resolve_memory_request(catalog, {"memory": ["aged-out-id"]}), (None, True, True))
        self.assertEqual(resolve_memory_request(catalog, {"memory": [identifier, identifier]}), (None, True, True))


if __name__ == "__main__":
    unittest.main()
