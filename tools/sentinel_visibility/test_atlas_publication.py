from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
from unittest import TestCase

from tools.sentinel_visibility.build_atlas_page import render_atlas
from tools.sentinel_visibility.project_visibility import BOUNDS, project
from tools.sentinel_visibility.preview_fixture import fixture

ASSETS=Path(__file__).with_name("assets")


class TestGeographicPublication(TestCase):
    def test_geography_preserves_canonical_extent_and_image_identity(self):
        geo=json.loads((ASSETS/"geta-geography.json").read_text(encoding="utf-8"))
        image=json.loads((ASSETS/"geta-context.json").read_text(encoding="utf-8"))
        receipt=json.loads((ASSETS/"geography-provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(geo["research_bounds"],BOUNDS)
        self.assertEqual(geo["image_corners"],receipt["image_georeferencing"]["image_corners"])
        self.assertEqual(geo["image_dates"],[item["date"] for item in image["items"]])
        self.assertEqual(geo["image_grid"],"T36MZE")
        self.assertEqual(len(geo["image_corners"]),4)
        for longitude,latitude in geo["image_corners"]:
            self.assertLess(abs(longitude-36.615),.016)
            self.assertLess(abs(latitude+.475),.016)

    def test_published_elevation_and_runtime_bytes_match_receipts(self):
        receipt=json.loads((ASSETS/"geography-provenance.json").read_text(encoding="utf-8"))
        tiles=[item for item in receipt["sources"] if item.get("local_asset")]
        self.assertEqual(len(tiles),4)
        for tile in tiles:
            relative=tile["local_asset"].removeprefix("/assets/")
            data=(ASSETS/relative).read_bytes()
            self.assertEqual(sha256(data).hexdigest(),tile["sha256"])
            self.assertEqual(len(data),tile["bytes"])
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertIn("srtm/",tile["contributing_sources"])
        relief=receipt["terrain"]["relief"]
        self.assertEqual(sha256((ASSETS/relief["file"]).read_bytes()).hexdigest(),relief["sha256"])
        runtime=json.loads((ASSETS/"atlas-runtime.json").read_text(encoding="utf-8"))
        self.assertEqual(runtime["maplibre_version"],"6.16.0")
        for item in runtime["runtime_assets"]:
            self.assertEqual(sha256((ASSETS/item["file"]).read_bytes()).hexdigest(),item["sha256"])
        self.assertLess(sum(p.stat().st_size for p in ASSETS.rglob("*") if p.is_file()),5_000_000)

    def test_atlas_keeps_dated_evidence_when_rendering_is_unavailable(self):
        now=datetime.now(UTC)
        data=fixture()["report"]
        now=datetime.fromisoformat(data["checked_at"])+timedelta(seconds=1)
        # A raw private receipt must never enter the public geographic projection.
        data["private_evidence_path"]="DO-NOT-PUBLISH-PRIVATE-RECEIPT"
        page=render_atlas(project(data,now=now),now=now)
        self.assertIn("6,424",page)
        self.assertIn("6,346",page)
        self.assertIn("13 Nov 2026",page)
        self.assertIn('id="atlas-time"',page)
        self.assertIn('data-atlas-time-choice',page)
        self.assertIn('data-time-date="2026-11-08"',page)
        self.assertIn('23.2% visible',page)
        self.assertIn('6,424 of 27,722 sampled centres',page)
        self.assertIn('href="/atlas/geta?observation=fp-s2-scl-geta-20261108-t36mze&amp;grid=T36MZE&amp;date=2026-11-08#obs-fp-s2-scl-geta-20261108-t36mze"',page)
        self.assertIn('data-observation-id="fp-s2-scl-geta-20261108-t36mze"',page)
        self.assertIn("Evidence X-Ray",page)
        self.assertIn('class="evidence-xray" data-evidence-xray data-xray-dynamic', page)
        self.assertIn('data-xray-id>fp-s2-scl-geta-20261108-t36mze</code>', page)
        self.assertIn('data-xray-visible>6,424</span>', page)
        self.assertIn('data-xray-unassessed>21,298</span>', page)
        self.assertIn('data-xray-destination="laboratory"', page)
        self.assertIn('href="/visibility?observation=fp-s2-scl-geta-20261108-t36mze&amp;grid=T36MZE&amp;date=2026-11-08"', page)
        self.assertIn("current rolling report, not a connected historical archive", page)
        self.assertIn('id="pass-2026-11-13"',page)
        self.assertIn("A gap between these stops is a gap in this published sample",page)
        self.assertIn('src="/assets/atlas.js"',page)
        self.assertIn('type="module"',page)
        self.assertNotIn("DO-NOT-PUBLISH",page)
        missing=render_atlas(None,now=now)
        self.assertIn("Observation report unavailable",missing)
        self.assertIn("No verified dated observations are available",missing)
        self.assertNotIn('data-atlas-time-choice',missing)
        self.assertNotIn("6,424",missing)
        stale=render_atlas(project(data,now=now),now=now+timedelta(hours=37))
        self.assertIn("Source check overdue",stale)

    def test_unavailable_exact_link_is_never_replaced_by_a_current_date(self):
        now=datetime.now(UTC)
        data=fixture()["report"]
        now=datetime.fromisoformat(data["checked_at"])+timedelta(seconds=1)
        snapshot=project(data,now=now)
        page=render_atlas(snapshot,now=now,requested={
            "observation":["fp-s2-scl-geta-20261001-t36mze"],
            "date":["2026-10-01"],"grid":["T36MZE"],
        })
        self.assertIn("Exact observation unavailable",page)
        self.assertIn("No exact observation is selected", page)
        self.assertEqual(page.count('data-atlas-laboratory hidden'),2)
        self.assertNotIn('href="/visibility" data-atlas-laboratory',page)
        self.assertIn("cumulative archive is not connected",page)
        self.assertIn("Search the observations currently published",page)
        timeline = page.split('<section class="atlas-time"', 1)[1].split('</section>', 1)[0]
        self.assertNotIn('aria-current=', timeline)

        exact=render_atlas(snapshot,now=now,requested={
            "observation":["fp-s2-scl-geta-20261108-t36mze"],
            "date":["2026-11-08"],"grid":["T36MZE"],
        })
        self.assertNotIn("Exact observation unavailable",exact)
        self.assertIn('data-xray-id>fp-s2-scl-geta-20261108-t36mze</code>', exact)
        self.assertIn('data-xray-visible>6,424</span>', exact)
        self.assertIn('href="/visibility?observation=fp-s2-scl-geta-20261108-t36mze&amp;grid=T36MZE&amp;date=2026-11-08"', exact)
        self.assertEqual(exact.count('href="/visibility?observation=fp-s2-scl-geta-20261108-t36mze&amp;grid=T36MZE&amp;date=2026-11-08" data-atlas-laboratory'),2)

        duplicate=render_atlas(snapshot,now=now,requested={
            "observation":["fp-s2-scl-geta-20261108-t36mze", "fp-s2-scl-geta-20261108-t36mze"],
            "date":["2026-11-08"],"grid":["T36MZE"],
        })
        self.assertIn("Exact observation unavailable",duplicate)

    def test_atlas_unavailable_state_clears_selected_record_actions(self):
        script=(ASSETS/"atlas.js").read_text(encoding="utf-8")
        self.assertIn('link.hidden=true;link.removeAttribute("href")',script)
        self.assertIn('link.hidden=false',script)
