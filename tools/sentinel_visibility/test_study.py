"""Synthetic tests only. No private source records, credentials or provider calls."""
import copy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import shutil

from tools.sentinel_visibility import study_snapshot as s, study_page as page
from tools.sentinel_visibility.visibility_service import PUBLIC_PATHS, response_for, CONTEXT, IMAGE_HASHES

NOW = datetime(2027, 1, 3, tzinfo=UTC)


def sample(counts=(128, 64, 12), image=False):
    rows = []
    for day, size in zip(s.DAYS, counts, strict=True):
        row = dict(date=day, scene="S2B_36MZE_" + day.replace("-", "") + "_0_L2A",
                   acquisition=day+"T08:00:00+00:00", source=s.identity(day),
                   mask=s.pack([i < size for i in range(s.N)]), usable=size,
                   image=s.encode(s.png(b"\x03\x06\x09" * (335*333))) if image else None)
        rows.append(dict(row, revision=s.observation_id(row)))
    return s.snapshot(rows)


def policy(*versions):
    valid = (NOW + timedelta(days=2)).isoformat()
    return dict(schema="forestproof.geta-rights.v1", label=s.AREA, terms_sha256="1"*64,
                decision="approved", valid_from=NOW.isoformat(), expires=valid,
                versions={v: dict.fromkeys(s.REQUIRED, True) | dict(summary=True, expires=valid)
                          for v in versions})


class StudyTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = sample()
        self.v = s.preserve(self.root, self.data)
        self.grant = policy(self.v)

    def approve(self):
        s.atomic(self.root/"rights.json", s.canonical(self.grant))

    def view(self, version=None, root=None, now=NOW, route=page.PATH):
        return response_for(self.root/"absent", route=route, now=now, study_root=root or self.root,
                            query={"v":[version]} if version else {})

    def test_scoring_and_unseen(self):
        days = list(s.DAYS)
        masks = [1, 2, 4]
        self.assertEqual(s.score(days, masks, 0, 0)["state"], "empty")
        self.assertEqual(s.score(days, masks, 0, 15)["state"], "no-prior")
        self.assertEqual(s.score(days, masks, 2, 15, span=1)["state"], "no-prior")
        self.assertEqual(s.score(days, masks, 2, 15),
                         dict(state="no-overlap", reference=days[1], total=4, count=0))
        self.assertEqual(s.score(days, [7, 3, 7], 2, 15)["reference"], days[0])
        self.assertEqual(s.score(days, [7, 3, 7], 2, 1)["reference"], days[1])
        self.assertEqual(s.last_seen(days, masks, 2, 15, 7)["unseen"], 1)
        self.assertEqual(s.last_seen(days, masks, 2, 15, 2)["unseen"], 2)
        self.assertEqual(s.last_seen(days, masks, 1, 15, 7)["unseen"], 2)
        with self.assertRaises(ValueError):
            s.score([days[0]]*3, masks, 2, 15)

    def test_snapshot_projection_closed(self):
        s.validate(sample((0,0,0)))
        for key, val in (("source", "https://example.invalid/private"), ("date", s.DAYS[-1]),
                         ("scene", "S2B_37MBV_20261213_0_L2A"), ("mask", s.encode(bytes(3466))),
                         ("usable", True), ("private", "raw"), ("image", s.encode(b"bad"))):
            obj = copy.deepcopy(self.data)
            obs = obj["observations"][0]
            obs[key] = val
            obs["revision"] = s.observation_id(obs)
            with self.subTest(key=key), self.assertRaises(ValueError):
                s.validate(obj)
        obj = sample(image=True)
        s.validate(obj)
        raw = s.decode(obj["observations"][0]["image"])
        for data in (raw+b"exif", raw[:-1], raw[:10]+b"x"+raw[11:]):
            with self.assertRaises(ValueError):
                s.check_png(data)
        self.data["method"]="other"
        with self.assertRaises(ValueError):
            s.preserve(self.root, self.data)

    def test_default_off_missing_scope_expiry_withdrawal(self):
        self.assertEqual(response_for(None, now=NOW, route=page.PATH)[0],404)
        self.assertEqual(self.view(self.v)[0],410)
        for key in s.REQUIRED:
            self.grant = policy(self.v)
            self.grant["versions"][self.v][key] = False
            self.approve()
            self.assertEqual(self.view(self.v)[0],410)
        self.grant = policy(self.v)
        self.grant["versions"][self.v]["summary"] = False
        self.approve()
        self.assertNotIn(b'id="copy"',self.view(self.v)[1])
        self.assertEqual(self.view(self.v, now=NOW+timedelta(days=2))[0],410)
        self.grant["versions"][self.v]["expires"] = NOW.isoformat()
        self.approve()
        self.assertEqual(self.view(self.v)[0],410)

    def test_exact_correction_interruption_rollback_and_restore(self):
        v2 = s.preserve(self.root, sample((128,64,13)))
        self.assertNotEqual(self.v,v2)
        self.assertEqual(self.v, s.preserve(self.root, self.data))
        self.grant=policy(self.v,v2)
        self.approve()
        s.activate(self.root,self.v,NOW)
        old = self.view()[1]
        with mock.patch.object(s.os, "replace", side_effect=OSError), self.assertRaises(OSError):
            s.activate(self.root,v2,NOW)
        self.assertEqual(self.view()[1],old)
        s.activate(self.root,v2,NOW)
        self.assertNotEqual(self.view()[1],old)
        self.assertEqual(self.view(self.v)[1],old)
        s.activate(self.root,self.v,NOW)
        self.assertEqual(self.view()[1],old)
        backup = self.root/"synthetic-copy"
        backup.mkdir()
        for name in (self.v+".json","current.json"):
            shutil.copyfile(self.root/name,backup/name)
        self.assertEqual(self.view(self.v,root=backup)[0],410)
        self.assertEqual(self.view(root=backup)[0],410)
        shutil.copyfile(self.root/"rights.json",backup/"rights.json")
        self.assertEqual(self.view(self.v,root=backup)[1],old)
        self.assertEqual(self.view(root=backup)[1],old)
        del self.grant["versions"][self.v]
        self.approve()
        self.assertEqual(self.view(self.v)[0],410)
        self.assertEqual(self.view()[0],410)
        with self.assertRaises(ValueError):
            s.activate(self.root,self.v,NOW)
        s.activate(self.root,v2,NOW)
        (self.root/(v2+".json")).write_text("{}")
        self.assertEqual(self.view()[0],410)

    def test_route_manifest_and_links(self):
        self.assertFalse(any("private" in p or "*" in p or "rights" in p for p in PUBLIC_PATHS))
        gateway = Path(__file__).parents[2]/"infrastructure/deployment/sentinel-visibility/public-route.caddy"
        self.assertEqual(set(gateway.read_text().splitlines()[0].split()[2:]), PUBLIC_PATHS)
        self.assertEqual({r["src"] for r in CONTEXT.values()},set(IMAGE_HASHES))
        for name, checksum in IMAGE_HASHES.items():
            self.assertEqual(s.digest((page.ASSETS/Path(name).name).read_bytes()), checksum)
        self.approve()
        s.activate(self.root,self.v,NOW)
        for route in ("/welcome", "/guide", "/atlas/geta", "/visibility"):
            body = self.view(route=route)[1]
            self.assertIn(("/study/geta?v="+self.v).encode(), body)
            if route in ("/atlas/geta", "/visibility"):
                self.assertIn(b'id="context-images"',body)
        tour = self.view(route="/tour")[1]
        self.assertIn(b'href="https://vmi3711898.contaboserver.net/study/geta"', tour)
        self.assertIn(b"Open the published Geta study", tour)
        self.assertIn(b"Start the five-step visual tour", tour)
        self.assertIn(b'id="step-place"', tour)
        self.assertIn(b'id="step-observe"', tour)
        self.assertIn(b'id="step-compare"', tour)
        self.assertIn(b'id="step-unknown"', tour)
        self.assertIn(b'id="step-next"', tour)
        self.assertIn(b"Conceptual example, not a real pixel location", tour)
        for q in ({"v":[self.v,self.v]}, {"next":["x"]}, {"v":["../private"]}, {"v":[""]}):
            self.assertEqual(response_for(None,now=NOW,study_root=self.root,query=q,route=page.PATH)[0],410)
        body=self.view()[1]
        self.assertNotIn(b"private-research",body)
        self.assertNotIn(b"bounds_wgs84",body)
        self.assertNotIn(b"https:",body)
        self.assertIn(b"image unavailable",body)
        self.assertNotIn(b'id="copy"',page.render(self.data,local=True,share=True).encode())

    def test_study_links_follow_approval_even_when_the_rolling_report_is_available(self):
        from tools.sentinel_visibility.preview_fixture import fixture

        report = fixture()
        report["attempted_at"] = report["report"]["checked_at"] = NOW.isoformat()
        rolling = self.root / "state.json"
        s.atomic(rolling, s.canonical(report))
        self.grant["versions"][self.v]["summary"] = False
        self.approve()
        s.activate(self.root, self.v, NOW)
        routes = ("/welcome", "/guide", "/atlas/geta", "/visibility")

        def fetch(route, now=NOW):
            status, body = response_for(rolling, now=now, route=route, study_root=self.root)
            self.assertEqual(status, 200)
            return body.decode()

        for route in routes:
            with self.subTest(route=route):
                html = fetch(route)
                self.assertIn(f'href="/study/geta?v={self.v}"', html)
                self.assertNotIn("rights.json", html)
        home = fetch("/welcome")
        self.assertIn("Compare Geta satellite views", home)
        self.assertIn('href="/atlas/geta"', home)
        report_view = fetch("/visibility")
        self.assertIn("Open the fixed study · 13, 18 and 20 Dec 2026", report_view)
        self.assertIn("6,424", report_view)
        approved = self.view(self.v)[1].decode()
        self.assertNotIn('id="copy"', approved)
        self.assertIn("Summary copying is disabled.", approved)
        self.assertIn("while the study is available", approved)
        self.assertIn(s.CREDIT, approved)

        for moment in (NOW + timedelta(days=2), NOW):
            if moment == NOW:
                self.grant["versions"].clear()
                self.approve()
            for version in (None, self.v):
                status, body = self.view(version, now=moment)
                self.assertEqual(status, 410)
                self.assertNotIn(self.v.encode(), body)
                self.assertNotIn(b'id="study"', body)
            for route in routes:
                with self.subTest(route=route, moment=moment):
                    html = fetch(route, moment)
                    self.assertNotIn("/study/geta", html)
                    self.assertNotIn(self.v, html)
                    self.assertNotIn("data-study-entry", html)
            self.assertIn("6,424", fetch("/visibility", moment))
            self.assertIn('href="/atlas/geta"', fetch("/welcome", moment))
            self.assertIn("read-only", fetch("/tour", moment).lower())

    def test_whole_area_text_fallback_keeps_single_dates_separate(self):
        data = sample((12, 6, 2))
        html = page.render(data)
        self.assertIn("2 of 27,722 (&lt;0.1%) shared", html)
        self.assertIn("6 points were usable on 18 Dec", html)
        self.assertIn("last usable date for 4 points was 18 Dec", html)
        self.assertIn("27,710 points had no usable date", html)
        self.assertIn(s.CREDIT, html)

    def test_distinct_attempt_states_and_timer_dies(self):
        for state, word in (("cloudy","Cloudy"),("failed","failed"),("unchanged","No new")):
            s.atomic(self.root/"check.json",s.canonical(dict(attempted=NOW.isoformat(),
                     checked=NOW.isoformat(),outcome=state)))
            self.assertIn(word,page.health(self.root,NOW))
            self.assertIn("overdue",page.health(self.root,NOW+timedelta(hours=14)))
        (self.root/"check.json").write_bytes(b"{")
        self.assertIn("unavailable",page.health(self.root,NOW))

    def test_http_boundary(self):
        from http.client import HTTPConnection
        from http.server import ThreadingHTTPServer
        from threading import Thread, Event
        from tools.sentinel_visibility import visibility_service as service
        import os

        self.approve()
        s.activate(self.root,self.v,NOW)
        ready = Event()
        servers = []
        def create(addr,handler):
            listener = ThreadingHTTPServer(addr,handler)
            servers.append(listener)
            ready.set()
            return listener
        with mock.patch.object(service,"ThreadingHTTPServer",side_effect=create), \
             mock.patch.dict(os.environ,FORESTPROOF_GETA_STUDY_DIR=str(self.root)), \
             mock.patch.object(service,"datetime",wraps=datetime) as clock:
            clock.now.return_value=NOW
            worker=Thread(target=service.serve,args=(self.root/"state",0,"study.test"),daemon=True)
            worker.start()
            self.assertTrue(ready.wait(10))
            def fetch(path,method="GET",host="study.test"):
                connection=HTTPConnection("127.0.0.1",servers[0].server_port,timeout=10)
                try:
                    connection.request(method,path,headers={"Host":host})
                    result=connection.getresponse()
                    return result.status, result.headers, result.read()
                finally:
                    connection.close()
            try:
                exact=page.PATH+"?v="+self.v
                status,headers,body=fetch(exact)
                self.assertEqual(status,200)
                self.assertEqual(headers["Cache-Control"],"no-store")
                self.assertIn("script-src 'self'",headers["Content-Security-Policy"])
                self.assertIn("img-src 'self' data:",headers["Content-Security-Policy"])
                self.assertIn(self.v.encode(),body)
                self.assertEqual(fetch(exact,"HEAD")[2],b"")
                self.assertEqual(fetch(page.JS)[0],200)
                self.assertEqual(fetch(exact,host="other")[0],400)
                for path in ("/private","/study/geta/rights.json","/assets/../rights.json",
                             "/study/geta%2f..","/assets/geta-study.css","/study/geta/"+self.v+".json"):
                    self.assertEqual(fetch(path)[0],404)
                # Rehearse a replacement and rollback through a running HTTP server.
                # All data and grants here belong to this temporary synthetic root.
                original = fetch(page.PATH)[2]
                other = s.preserve(self.root, sample((128, 64, 13)))
                other_path = page.PATH + "?v=" + other
                self.assertEqual(fetch(other_path)[0], 410)
                self.grant = policy(self.v, other)
                self.approve()
                s.activate(self.root, other, NOW)
                self.assertIn(other.encode(), fetch(page.PATH)[2])
                self.assertEqual(fetch(exact)[2], body)
                s.activate(self.root, self.v, NOW)
                self.assertEqual(fetch(page.PATH)[2], original)
                self.assertEqual(fetch(other_path)[0], 200)
                del self.grant["versions"][other]
                self.approve()
                for method in ("GET", "HEAD"):
                    self.assertEqual(fetch(other_path, method)[0], 410)
                    self.assertEqual(fetch(exact, method)[0], 200)
                self.assertEqual(fetch(page.PATH)[2], original)
                (self.root/"rights.json").unlink()
                self.assertEqual(fetch(exact)[0],410)
                self.assertEqual(fetch(page.PATH)[0], 410)
            finally:
                servers[0].shutdown()
                worker.join(10)
