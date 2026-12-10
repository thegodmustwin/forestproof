"""Exact Atlas query resolution tests without loading the raster stack."""

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from tools.sentinel_visibility.preview_fixture import fixture
from tools.sentinel_visibility.visibility_service import response_for


class AtlasRouteTests(TestCase):
    def test_exact_and_aged_out_links_do_not_fall_back(self):
        with TemporaryDirectory() as tmp:
            state = Path(tmp) / "fixture.json"
            data = fixture()
            state.write_text(json.dumps(data), encoding="utf-8")
            now = datetime.fromisoformat(data["report"]["checked_at"]) + timedelta(seconds=1)
            exact = {"observation": ["fp-s2-scl-geta-20261108-t36mze"],
                     "grid": ["T36MZE"], "date": ["2026-11-08"]}
            status, page = response_for(state, now=now, route="/atlas/geta", query=exact)
            self.assertEqual(status, 200)
            self.assertNotIn(b"Exact observation unavailable", page)
            self.assertIn(b"id=\"obs-fp-s2-scl-geta-20261108-t36mze\"", page)

            aged_out = {"observation": ["fp-s2-scl-geta-20261001-t36mze"],
                        "grid": ["T36MZE"], "date": ["2026-10-01"]}
            status, page = response_for(state, now=now, route="/atlas/geta", query=aged_out)
            self.assertEqual(status, 200)
            self.assertIn(b"Exact observation unavailable", page)
            self.assertIn(b"will not substitute another observation", page)

            duplicate = {**exact, "observation": exact["observation"] * 2}
            _, page = response_for(state, now=now, route="/atlas/geta", query=duplicate)
            self.assertIn(b"Exact observation unavailable", page)

            status, laboratory = response_for(state, now=now, route="/visibility", query=exact)
            self.assertEqual(status, 200)
            self.assertNotIn(b"Exact observation unavailable", laboratory)
            self.assertIn(b"data-observation-id=\"fp-s2-scl-geta-20261108-t36mze\"", laboratory)
            status, laboratory = response_for(state, now=now, route="/visibility", query=aged_out)
            self.assertEqual(status, 200)
            self.assertIn(b"Exact observation unavailable", laboratory)
            self.assertIn(b"will not replace it with a different date", laboratory)
