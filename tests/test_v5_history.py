"""Offline history tests. The real archive and deployed files are read-only."""
from pathlib import Path
import tempfile
import unittest

import v5_data as model
import v5_history as history


class History(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.m = model.load()

    def test_summaries_include_only_records_and_match_today(self):
        history.enrich(self.m, root=self.root)
        days = self.m["history"]
        self.assertEqual(days, model.read(self.root / "api/history.json")["history"])
        self.assertEqual([d["date"] for d in days], sorted({d["date"] for d in days}))
        self.assertEqual(days[-1]["date"], self.m["asof"][:10])
        for k, value in self.m["summary"].items():
            self.assertEqual(days[-1][k], value)
        for day in days:
            self.assertEqual(set(day["groups"]), set(model.GROUPS))
            self.assertEqual(day["count"] + day["bare"]["count"], day["displayed"])
            self.assertEqual(sum(g["count"] for g in day["groups"].values()), day["displayed"])
            self.assertLessEqual(day["count"], day["groups"][model.DIRECT]["count"])
            for g in day["groups"].values():
                if not g["count"]:
                    self.assertIsNone(g["median"])
                    self.assertIsNone(g["min"])
                    self.assertIsNone(g["max"])
        for n in range(7, 13):
            day = next(d for d in days if d["date"] == f"2026-12-{n:02}")
            self.assertEqual(len(day["commit"]), 40)
            self.assertIn("/data/historical-sources/", day["source"])

    def test_no_backfilling_missing_dates_or_future_data(self):
        history.enrich(self.m, root=self.root)
        source = model.read(model.BASE / "data/historical-sources/2026-12-07.json")
        model._write_json(self.root / "data/snapshots/2026-12-07.json", source)
        model._write_json(self.root / "data/snapshots/2099-01-01.json", {})
        history.enrich(self.m, base=self.root, root=self.root)
        self.assertEqual([d["date"] for d in self.m["history"]], ["2026-12-07", self.m["asof"][:10]])
        history.enrich(self.m, base=self.root / "empty", root=self.root)
        self.assertEqual(len(self.m["history"]), 1)
        self.assertEqual(self.m["merchants"], [])
        self.assertFalse(any("merchant_id" in q for q in self.m["quotes"]))

    def test_do_not_publish_corrupt_snapshot(self):
        source = model.read(model.BASE / "data/historical-sources/2026-12-07.json")
        source["items"].pop()
        model._write_json(self.root / "data/snapshots/2026-12-07.json", source)
        with self.assertRaisesRegex(ValueError, "样本量"):
            history.enrich(self.m, base=self.root, root=self.root)
        self.assertFalse((self.root / "api/history.json").exists())

    def test_merchant_ids_and_link_coverage(self):
        history.enrich(self.m, root=self.root)
        linked = {q["merchant_id"] for q in self.m["quotes"] if q.get("merchant_id")}
        self.assertEqual(len(linked), len(self.m["merchants"]))
        for merchant in self.m["merchants"]:
            self.assertIn(merchant["id"], linked)
            self.assertGreaterEqual(len({r["date"] for r in merchant["history"]}), 2)
            self.assertEqual(merchant["latest"], self.m["asof"][:10])
            self.assertEqual(merchant["id"], history._identity(merchant))
        self.assertIsNone(history._identity({"shop_url":"https://example.org/market/shop/ab"}))
        self.assertNotEqual(history._identity({"shop":"same","shop_url":"https://cardnav.xyz/market/shop/a"}),
                            history._identity({"shop":"same","shop_url":"https://cardnav.xyz/market/shop/b"}))

    def test_archive_escapes_merchant_copy_and_exposes_exact_anchors(self):
        history.enrich(self.m, root=self.root)
        self.m["merchants"][0]["history"][0]["title"] = "<img src=x onerror=bad()>"
        html = history.archive(self.m)
        self.assertNotIn("<img src=x", html)
        self.assertIn("&lt;img src=x", html)
        for merchant in self.m["merchants"]:
            self.assertEqual(html.count('id="' + merchant["id"] + '"'), 1)
        self.assertIn('href="/assets/v5-archive.css"', html)


if __name__ == "__main__":
    unittest.main()
