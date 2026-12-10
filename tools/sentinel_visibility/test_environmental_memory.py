from copy import deepcopy
from contextlib import closing
from datetime import UTC, date, datetime, timedelta
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase

from tools.sentinel_visibility.environmental_memory import (
    AREA_ID,
    POLICY_SCHEMA,
    SOURCE_PRODUCT,
    ingest,
    observation_id,
    prepare_records,
    public_projection,
    validate_policy,
    write_public_projection,
)
from tools.sentinel_visibility.project_visibility import BOUNDS, GRID_COUNTS
from tools.sentinel_visibility.project_visibility import project


NOW = datetime(2026, 12, 9, 8, tzinfo=UTC)


def approved_policy(**changes):
    policy = {
        "schema": POLICY_SCHEMA,
        "policy_id": "test-copernicus-derived-data-v1",
        "status": "approved",
        "area_id": AREA_ID,
        "source_product": SOURCE_PRODUCT,
        "permissions": {
            "retain_source_metadata": True,
            "retain_derived_measurements": True,
            "publish_source_metadata": True,
            "publish_derived_measurements": True,
        },
        "terms_uri": "https://example.invalid/source-terms",
        "terms_sha256": "c" * 64,
        "retention_basis": "Test-only reviewed retention basis.",
        "publication_basis": "Test-only reviewed publication basis.",
        "attribution_reviewed": True,
        "reviewer_role": "test data steward",
        "reviewed_at": "2026-12-01T09:00:00+00:00",
        "review_due": "2027-01-01",
    }
    policy.update(changes)
    return policy


def report(*, checked_at=NOW, visible=6424, digest_char="a"):
    acquired = date(2026, 11, 8)
    tiles = []
    for grid, sampled in GRID_COUNTS.items():
        visible_for_grid = min(visible, sampled)
        counts = [0] * 12
        counts[4] = visible_for_grid
        counts[8] = sampled - visible_for_grid
        item_id = f"S2B_{grid}_{acquired:%Y%m%d}_0_L2A"
        tiles.append({
            "tile": grid,
            "item_id": item_id,
            "datatake": f"GS2B_{acquired:%Y%m%d}T074121_010000_N05.13",
            "tile_time": f"{acquired.isoformat()}T07:41:21+00:00",
            "source_url": (
                "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/"
                f"{grid[:2]}/{grid[2]}/{grid[3:]}/{acquired:%Y/%m}/{item_id}/SCL.tif"
            ),
            "etag": '"' + digest_char * 32 + '"',
            "source_modified": "Sun, 08 Nov 2026 07:50:00 GMT",
            "bytes": 100,
            "sha256": digest_char * 64,
            "measured_at": "2026-12-09T07:59:00+00:00",
            "sampled_centres": sampled,
            "surface_classified_visible": visible_for_grid,
            "vegetation_classified_visible": visible_for_grid,
            "scl_counts_0_to_11": counts,
        })
    return {
        "schema": "forestproof.sentinel2_visibility.v1",
        "area": "Provisional Geta research rectangle",
        "bounds_wgs84": list(BOUNDS),
        "native_resolution_metres": 20,
        "checked_at": checked_at.isoformat(),
        "acquisitions": [{
            "date": acquired.isoformat(),
            "attribution": f"Contains modified Copernicus Sentinel data [{acquired.year}]",
            "tiles": tiles,
        }],
        "private_receipt": "PRIVATE-RECEIPT-MUST-NOT-ENTER-CATALOG",
    }


class EnvironmentalMemoryTests(TestCase):
    def test_default_and_incomplete_policies_fail_before_creating_storage(self):
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "private" / "memory.sqlite3"
            with self.assertRaisesRegex(ValueError, "not approved"):
                ingest(report(), policy={**approved_policy(), "status": "unreviewed"}, database=database, now=NOW)
            with self.assertRaisesRegex(ValueError, "each need explicit retention and publication approval"):
                policy = approved_policy()
                policy["permissions"]["publish_derived_measurements"] = False
                ingest(report(), policy=policy, database=database, now=NOW)
            self.assertFalse(database.exists())

    def test_policy_is_scoped_to_exact_source_area_and_review_period(self):
        policy = approved_policy()
        for mutate, message in (
            (lambda p: p.update(area_id="official-forest-boundary"), "does not match"),
            (lambda p: p.update(source_product="another-product"), "does not match"),
            (lambda p: p.update(review_due="2026-12-08"), "overdue"),
            (lambda p: p.update(terms_uri="http://example.invalid/terms"), "HTTPS"),
        ):
            with self.subTest(message=message):
                invalid = deepcopy(policy)
                mutate(invalid)
                with self.assertRaisesRegex(ValueError, message):
                    validate_policy(invalid, now=NOW)

    def test_stable_record_ids_and_report_projection_are_separate(self):
        records = prepare_records(report(), policy=approved_policy(), now=NOW)[2]
        self.assertEqual(len(records), 2)
        self.assertEqual(
            {record["observation_id"] for record in records},
            {
                "fp-s2-scl-geta-20261108-t36mze-s2b-0",
                "fp-s2-scl-geta-20261108-t37mbv-s2b-0",
            },
        )
        self.assertEqual(len({record["version_id"] for record in records}), 2)
        self.assertNotIn("private_receipt", records[0]["payload"])
        self.assertIn("limitations", records[0]["payload"])
        self.assertEqual(observation_id(date(2026, 11, 8), "T36MZE", "S2B_36MZE_20261108_0_L2A"),
                         records[0]["observation_id"])

    def test_native_product_identity_prevents_same_day_grid_collisions(self):
        self.assertNotEqual(
            observation_id(date(2026, 11, 8), "T36MZE", "S2B_36MZE_20261108_0_L2A"),
            observation_id(date(2026, 11, 8), "T36MZE", "S2A_36MZE_20261108_1_L2A"),
        )

    def test_rolling_public_report_does_not_publish_source_metadata_without_a_policy(self):
        snapshot = project(report(), now=NOW)
        tile = snapshot["acquisitions"][0]["tiles"][0]
        self.assertNotIn("source_identity", tile)
        self.assertNotIn("S2B_36MZE_20261108_0_L2A", json.dumps(snapshot, default=str))
        self.assertIn("s2b-0", tile["observation_id"])

    def test_replay_is_idempotent_and_checks_do_not_create_versions(self):
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "memory.sqlite3"
            first = ingest(report(), policy=approved_policy(), database=database, now=NOW)
            replay = ingest(report(), policy=approved_policy(), database=database, now=NOW)
            next_check = NOW + timedelta(hours=1)
            newer_report = report(checked_at=next_check)
            for tile in newer_report["acquisitions"][0]["tiles"]:
                tile["measured_at"] = next_check.isoformat()
            later = ingest(newer_report, policy=approved_policy(), database=database, now=next_check)
            self.assertEqual(first["created_observations"], 2)
            self.assertEqual(first["created_versions"], 2)
            self.assertEqual(replay["created_observations"], 0)
            self.assertEqual(replay["created_versions"], 0)
            self.assertEqual(replay["checks_recorded"], 0)
            self.assertEqual(later["unchanged_versions"], 2)
            self.assertEqual(later["created_versions"], 0)
            self.assertEqual(later["checks_recorded"], 2)
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(connection.execute("SELECT count(*) FROM observations").fetchone()[0], 2)
                self.assertEqual(connection.execute("SELECT count(*) FROM observation_versions").fetchone()[0], 2)
                self.assertEqual(connection.execute("SELECT count(*) FROM source_checks").fetchone()[0], 4)
            projection = public_projection(policy=approved_policy(), database=database, now=next_check)
            self.assertTrue(all(item["measurement"]["measured_at"] == next_check.isoformat()
                                for item in projection["observations"]))

    def test_version_history_and_permission_records_are_append_only(self):
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "memory.sqlite3"
            ingest(report(), policy=approved_policy(), database=database, now=NOW)
            with closing(sqlite3.connect(database)) as connection:
                for statement in (
                    "UPDATE observation_versions SET revision = 9",
                    "DELETE FROM observation_versions",
                    "UPDATE source_checks SET checked_at = 'bad'",
                    "DELETE FROM source_checks",
                    "UPDATE publication_grants SET policy_id = 'changed'",
                    "DELETE FROM publication_grants",
                ):
                    with self.subTest(statement=statement), self.assertRaises(sqlite3.IntegrityError):
                        connection.execute(statement)
                        connection.rollback()

    def test_changed_source_bytes_append_a_version_without_overwriting_history(self):
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "memory.sqlite3"
            ingest(report(), policy=approved_policy(), database=database, now=NOW)
            revised_time = NOW + timedelta(hours=1)
            changed = report(checked_at=revised_time, digest_char="b")
            for tile in changed["acquisitions"][0]["tiles"]:
                tile["measured_at"] = revised_time.isoformat()
            result = ingest(changed, policy=approved_policy(), database=database, now=revised_time)
            self.assertEqual(result["created_observations"], 0)
            self.assertEqual(result["created_versions"], 2)
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(connection.execute("SELECT count(*) FROM observation_versions").fetchone()[0], 4)
                self.assertEqual(connection.execute("SELECT MAX(revision) FROM observation_versions").fetchone()[0], 2)
            projection = public_projection(policy=approved_policy(), database=database, now=revised_time)
            self.assertEqual(projection["schema"], "forestproof.environmental_memory.public_catalog.v3")
            self.assertEqual(len(projection["observations"]), 4)
            for identifier in {item["id"] for item in projection["observations"]}:
                versions = [item for item in projection["observations"] if item["id"] == identifier]
                self.assertEqual({item["revision"] for item in versions}, {1, 2})
                self.assertEqual(sum(item["latest_captured"] for item in versions), 1)
                self.assertEqual(len({item["version"] for item in versions}), 2)

    def test_distinct_native_item_on_the_same_date_is_preserved_separately(self):
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "memory.sqlite3"
            ingest(report(), policy=approved_policy(), database=database, now=NOW)
            conflicting_time = NOW + timedelta(hours=1)
            conflict = report(checked_at=conflicting_time)
            tile = conflict["acquisitions"][0]["tiles"][0]
            tile["item_id"] = tile["item_id"].replace("S2B_", "S2A_")
            tile["datatake"] = tile["datatake"].replace("GS2B_", "GS2A_")
            tile["source_url"] = tile["source_url"].replace("S2B_", "S2A_")
            for item in conflict["acquisitions"][0]["tiles"]:
                item["measured_at"] = conflicting_time.isoformat()
            before = public_projection(policy=approved_policy(), database=database, now=NOW)
            result = ingest(conflict, policy=approved_policy(), database=database, now=conflicting_time)
            after = public_projection(policy=approved_policy(), database=database, now=NOW)
            self.assertEqual(result["created_observations"], 1)
            self.assertEqual(len(before["observations"]), 2)
            self.assertEqual(len(after["observations"]), 3)
            self.assertIn("fp-s2-scl-geta-20261108-t36mze-s2b-0", {item["id"] for item in after["observations"]})
            self.assertIn("fp-s2-scl-geta-20261108-t36mze-s2a-0", {item["id"] for item in after["observations"]})

    def test_only_versions_with_current_policy_are_exported(self):
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "memory.sqlite3"
            policy = approved_policy()
            ingest(report(), policy=policy, database=database, now=NOW)
            projection = public_projection(policy=policy, database=database, now=NOW)
            self.assertEqual(projection["schema"], "forestproof.environmental_memory.public_catalog.v3")
            self.assertEqual(projection["publication_policy"]["status"], "approved")
            self.assertTrue(all(projection["publication_policy"]["permissions"].values()))
            self.assertEqual(len(projection["observations"]), 2)
            serialized = json.dumps(projection)
            self.assertNotIn("PRIVATE-RECEIPT", serialized)
            self.assertNotIn("publication_grants", serialized)
            self.assertIn("not a forest-change alert", serialized)
            output = Path(tmp) / "public" / "catalog.json"
            write_public_projection(projection, output)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), projection)

            new_policy = approved_policy(policy_id="new-review-2027", reviewed_at="2026-12-09T08:00:00+00:00")
            self.assertEqual(public_projection(policy=new_policy, database=database, now=NOW)["observations"], [])

    def test_bad_report_or_asset_fails_before_any_database_write(self):
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "memory.sqlite3"
            invalid = report()
            invalid["acquisitions"][0]["tiles"][0]["source_url"] = "https://evil.invalid/private.tif"
            with self.assertRaisesRegex(ValueError, "asset reference"):
                ingest(invalid, policy=approved_policy(), database=database, now=NOW)
            self.assertFalse(database.exists())

            no_identity = report()
            no_identity["acquisitions"][0]["tiles"][0]["item_id"] = "<script>bad</script>"
            with self.assertRaisesRegex(ValueError, "provider-native"):
                ingest(no_identity, policy=approved_policy(), database=database, now=NOW)
            self.assertFalse(database.exists())

    def test_new_processing_item_does_not_silently_rebind_old_observation(self):
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "memory.sqlite3"
            ingest(report(), policy=approved_policy(), database=database, now=NOW)
            changed_scene = report(checked_at=NOW + timedelta(hours=1))
            tile = changed_scene["acquisitions"][0]["tiles"][0]
            tile["item_id"] = tile["item_id"].replace("_0_L2A", "_1_L2A")
            tile["source_url"] = tile["source_url"].replace("_0_L2A", "_1_L2A")
            for item in changed_scene["acquisitions"][0]["tiles"]:
                item["measured_at"] = (NOW + timedelta(hours=1)).isoformat()
            result = ingest(changed_scene, policy=approved_policy(), database=database,
                            now=NOW + timedelta(hours=1))
            projection = public_projection(policy=approved_policy(), database=database,
                                           now=NOW + timedelta(hours=1))
            identifiers = {item["id"] for item in projection["observations"]}
            self.assertEqual(result["created_observations"], 1)
            self.assertIn("fp-s2-scl-geta-20261108-t36mze-s2b-0", identifiers)
            self.assertIn("fp-s2-scl-geta-20261108-t36mze-s2b-1", identifiers)
