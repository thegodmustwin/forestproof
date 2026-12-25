"""Local accounting only. Never installs a timer, opens a URL or authorizes publication."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import timedelta
import json
import math
import time

from . import study_snapshot as s

OK = {"success", "unchanged", "cloudy"}
TOTALS = ("retries", "hits", "bytes_ok", "bytes_failed", "cpu_ms", "egress", "staff_minutes")
PEAKS = ("peak_ram", "disk", "backup")
VIOLATIONS = ("silent_stale", "wrong_asset", "budget_violation", "disclosure")


def summarize(start, attempts):
    """Count empty slots independently of log records. All times in UTC."""
    slots = [s.utc(start) + timedelta(hours=12*i) for i in range(60)]
    entries = {}
    totals = dict.fromkeys(TOTALS + PEAKS + VIOLATIONS, 0)
    for row in attempts:
        slot = s.utc(row["slot"])
        s.require(slot in slots and slot not in entries and row["outcome"] in OK | {"failed"})
        s.require(slot <= s.utc(row["attempted"]) < slot + timedelta(hours=12))
        for key in totals:
            val = row[key]
            s.require(type(val) in (float,int) and math.isfinite(val) and val >= 0)
            totals[key] = max(totals[key],val) if key in PEAKS else totals[key]+val
        entries[slot] = row
    complete = [row for row in entries.values() if row["outcome"] in OK]
    return dict(slots=60, attempted=len(entries), successful=len(complete),
                missed=[d.isoformat() for d in slots if d not in entries],
                failed=len(entries)-len(complete), metrics=totals,
                review="Check useful revisits, approvals and independent recovery separately.")


def availability(last_negative, first_positive, alternate_start):
    """Bounds on discovery in another 12-hour schedule, assuming persistent availability."""
    a,b,t = map(s.utc,(last_negative,first_positive,alternate_start))
    s.require(a < b)
    interval = timedelta(hours=12)
    first = t + ((a-t)//interval+1)*interval
    last = t - ((t-b)//interval)*interval
    return first.isoformat(),last.isoformat()


@dataclass
class RangeBudget:
    """Transport-independent guard for a future approved operator. No automatic retries."""
    requests: int
    bytes_left: int
    disk_left: int
    deadline: float
    failed: int = 0
    received: int = 0

    def check(self):
        s.require(time.monotonic() < self.deadline, "Time cap reached")

    def block(self, cache, start, end, size, etag, sha, open_range):
        """open_range must bind the approved object, enforce If-Match and disable redirects."""
        self.check()
        length = end-start
        s.require(s.H.fullmatch(sha) and 0 <= start < end <= size and length <= 8*1024**2)
        dest = cache / (sha+".part")
        if dest.exists():
            buf = s.read(dest, length)
            s.require(len(buf) == length and s.digest(buf) == sha)
            return buf
        s.require(self.requests>0 and length <= min(self.bytes_left, self.disk_left), "Budget reached")
        self.requests -= 1
        self.bytes_left -= length
        self.failed += length  # charge full reservation on timeout or rejected headers
        with open_range(start, end, etag, self.deadline) as response:
            h = response.headers
            s.require(response.status == 206 and h.get("ETag") == etag
                      and h.get("Content-Encoding", "identity") == "identity"
                      and h.get("Content-Range") == f"bytes {start}-{end-1}/{size}"
                      and h.get("Content-Length") == str(length)
                      and "Transfer-Encoding" not in h)
            self.check()
            buf = response.read(length)
            self.check()
            s.require(len(buf) == length and s.digest(buf) == sha)
        s.atomic(dest,buf,immutable=True)
        self.disk_left -= length
        self.received += length
        self.failed -= length
        return buf


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start",help="First UTC slot in ISO format")
    parser.add_argument("log",type=argparse.FileType("r",encoding="utf-8"))
    args = parser.parse_args()
    print(json.dumps(summarize(args.start,[json.loads(line) for line in args.log]),indent=2))
