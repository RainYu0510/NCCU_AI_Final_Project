"""Synthetic fixtures only, no external connections."""
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import numpy as np

from app.rag.ingestion import HEADERS, MODEL, REV, parse, publish, build
from app.rag.retrieval import Knowledge
from app.tools.checks import check


class OfflineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "fixture"
        self.today = date.today().isoformat()
        self.vec = np.eye(1, 384, dtype="float32")
        meta = dict(data_as_of=self.today, accepted_unique=1)
        self.obj = dict(manifest=dict(model=MODEL, revision=REV, index_version=1,
                        cases=meta.copy(), domains=meta.copy()), domains={"demo.test": self.today},
                        cases=[dict(source_id="test", source_date=self.today, excerpt="示意")],
                        vectors=self.vec.tolist())

    def test_parse(self):
        data = HEADERS["176455"] + "\n11401,Demo.test.,a,b,c\n11402,demo.test,a,b,c"
        records, meta = parse("176455", data.encode(), "fixture")
        self.assertEqual(records, {"demo.test": "2025-02-01"})
        self.assertEqual(meta["row_count"], 2)

    def test_redact(self):
        data = HEADERS["38262"] + "\n1,示意 demo@example.test,2025/01/01 12:00,示意內文"
        self.assertEqual(list(parse("38262", data.encode(), "fixture")[0]), ["示意"])

    def test_failed_refresh(self):
        publish(self.obj, self.path)
        before = self.path.read_bytes()
        for data in (b"", b"bad", HEADERS["176455"].encode()):
            with self.assertRaises(ValueError):
                build(lambda k: (data, "fixture"), self.path)
            self.assertEqual(before, self.path.read_bytes())

    @patch("socket.getaddrinfo", side_effect=AssertionError)
    def test_exact(self, _):
        checks = check("立即 https://Demo.Test./?a=secret https://sub.demo.test", {"demo.test"})
        self.assertEqual([c["status"] for c in checks], ["match","match","no_match","match"])
        self.assertEqual(len(checks[1]["evidence"]), 1)
        self.assertNotIn("a=secret", str(checks))
        self.assertEqual(check("https://示意.test", None)[2]["status"], "match")
        self.assertEqual(check("https://[", None)[0]["status"], "failed")

    def test_unavailable(self):
        self.assertEqual(Knowledge(self.path).error, "missing")
        for data, reason in [(b"", "empty"), (b"bad", "invalid")]:
            self.path.write_bytes(data)
            self.assertEqual(Knowledge(self.path).search("示意")["reason"], reason)

    def test_search(self):
        publish(self.obj, self.path)
        db = Knowledge(self.path, lambda _: self.vec)
        self.assertEqual(db.run("示意")[-1]["evidence"][0]["id"], "case:test")
        db.encoder = lambda _: -self.vec
        self.assertEqual(db.search("其他")["status"], "no_match")
        db.encoder = lambda _: 1/0
        self.assertEqual(db.search("示意")["status"], "unavailable")

    def test_stale(self):
        self.obj["manifest"]["cases"]["data_as_of"] = None
        publish(self.obj, self.path)
        self.assertEqual(Knowledge(self.path, lambda _: self.vec).search("示意")["status"], "stale")

    def test_separators(self):
        domains = {"demo.test": "2024-01-01"}
        self.assertEqual(check("https://demo.test。other.test", domains)[1]["status"], "no_match")
        for text in ("https://demo。test", "https://demo.test：請問", "https://demo.test,http://other.test"):
            hit = check(text, domains)[1]
            self.assertEqual(hit["evidence"][0]["source_date"], "2024-01-01")
            self.assertNotIn("demo.test", str(hit))
        self.assertEqual(check("https://[", domains)[1]["status"], "skipped")

    def test_private_title(self):
        from app.rag.ingestion import summary
        self.assertEqual(summary("假冒 000-000-000 中文.測試"), "165 闢謠案例主題：假冒")

    def test_bad_model_keeps_old_index(self):
        publish(self.obj, self.path)
        before = self.path.read_bytes()
        rows = {"176455":"11401,demo.test,a,b,c", "38262":"1,示意,2025/01/01 12:00,示意"}
        def fixture(key):
            return (HEADERS[key] + "\n" + rows[key]).encode(), "fixture"
        with patch("app.rag.retrieval.Encoder") as encoder:
            for bad in (np.ones((1,383)), self.vec * np.nan, self.vec * 0):
                encoder.return_value.return_value = bad
                with self.assertRaises(ValueError):
                    build(fixture, self.path)
                self.assertEqual(before, self.path.read_bytes())

    def test_support_example(self):
        for text in ("自稱客服的人突然要求我開啟螢幕分享。","共享螢幕","遠端控制"):
            flags = check(text,{"demo.test"})[3]
            self.assertEqual(flags["status"],"match")
            self.assertIn("螢幕分享", flags["evidence"][0]["excerpt"])
