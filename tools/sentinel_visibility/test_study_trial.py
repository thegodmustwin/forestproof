"""Failure accounting without a provider, schedule or external destination."""
from contextlib import nullcontext
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock
import time

from tools.sentinel_visibility import study_snapshot as s, study_trial as trial
from tools.sentinel_visibility.test_study import NOW


class TrialTests(TestCase):
    def test_caps_reservations_and_cache(self):
        with TemporaryDirectory() as tmp:
            raw = b"synthetic"
            n = len(raw)
            sha = s.digest(raw)
            budget = trial.RangeBudget(2, 2*n, n, time.monotonic()+10)
            response = SimpleNamespace(status=200, headers={"Content-Length":str(n),
                "Content-Range":f"bytes 0-{n-1}/300", "ETag":"one"}, read=Mock(return_value=raw))
            fetch = Mock(return_value=nullcontext(response))
            args = Path(tmp),0,n,300,"one",sha,fetch
            with self.assertRaises(ValueError):
                budget.block(*args)
            response.read.assert_not_called()
            self.assertEqual(budget.failed,n)
            response.status=206
            for _ in range(2):
                self.assertEqual(budget.block(*args),raw)
            self.assertEqual(fetch.call_count,2)
            self.assertEqual((budget.received,budget.disk_left,budget.bytes_left,budget.requests),(n,0,0,0))
            with self.assertRaises(ValueError):
                budget.block(Path(tmp),0,n,300,"one","b"*64,fetch)
            budget.deadline=0
            with self.assertRaises(ValueError):
                budget.block(*args)

    def test_mismatch_short_corrupt(self):
        with TemporaryDirectory() as tmp:
            for tag, bounds, raw in (("new","bytes 0-2/100",b"abc"),("one","bytes 1-3/100",b"abc"),
                                     ("one","bytes 0-2/100",b"a"),("one","bytes 0-2/100",b"def")):
                response = SimpleNamespace(status=206, headers={"Content-Length":"3",
                    "Content-Range":bounds, "ETag":tag}, read=Mock(return_value=raw))
                budget = trial.RangeBudget(1,3,3,time.monotonic()+10)
                with self.assertRaises(ValueError):
                    budget.block(Path(tmp),0,3,100,"one",s.digest(b"abc"),Mock(return_value=nullcontext(response)))
                self.assertEqual(budget.failed,3)
                self.assertFalse(list(Path(tmp).iterdir()))

    def test_slots_include_absence_and_failure(self):
        rows=[]
        for i, outcome in enumerate(["unchanged","cloudy","failed","success"]):
            stamp=(NOW+timedelta(hours=12*i)).isoformat()
            row=dict.fromkeys(trial.TOTALS+trial.PEAKS+trial.VIOLATIONS,0)
            rows.append(dict(row,slot=stamp,attempted=stamp,outcome=outcome))
        report=trial.summarize(NOW.isoformat(), rows)
        self.assertEqual((report["successful"], report["failed"],len(report["missed"])), (3,1,56))
        with self.assertRaises(ValueError):
            trial.summarize(NOW.isoformat(),rows+rows)
        lo,hi=trial.availability(NOW.isoformat(),(NOW+timedelta(hours=12)).isoformat(),
                                 (NOW+timedelta(hours=3)).isoformat())
        self.assertEqual(s.utc(lo),NOW+timedelta(hours=3))
        self.assertEqual(s.utc(hi),NOW+timedelta(hours=15))
