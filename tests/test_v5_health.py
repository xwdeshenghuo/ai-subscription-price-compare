"""Collection failure tests use only local fixtures and temporary output paths."""
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import unittest

import fetch_prices as fetch
import v5_data as data
import v5_health as health


class Collection(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.site = self.root / "site"
        self.site.mkdir()
        self.target = self.site / "prices.json"
        self.original = (data.BASE / "prices.json").read_bytes()
        self.target.write_bytes(self.original)
        self.logs = self.root / "reports"
        self.stats = {"warnings": []}
        self.market = data.load()

    def test_timeout_omits_private_values(self):
        token = "PRIVATE-API-KEY"
        # 双源全挂才算采集失败:CardNav 超时后还有 PriceAI 兜底,必须一并 mock,
        # 否则测试会真跑兜底并重建全站,污染仓库并让后续用例误报。
        with patch.object(fetch, "fetch", side_effect=TimeoutError(token)), \
             patch.object(fetch, "fetch_priceai_products", side_effect=TimeoutError(token)), \
             patch.object(sys, "argv", ["fetch_prices.py", "--out", str(self.target),
                                         "--health-dir", str(self.logs), "--no-build"]):
            with self.assertRaises(TimeoutError):
                fetch.main()
        self.assertEqual(data.read(self.logs / "latest.json")["code"], "FETCH_FAILED")
        for record in self.logs.glob("*"):
            self.assertNotIn(token, record.read_text(encoding="utf-8"))
        self.assertEqual(self.original, self.target.read_bytes())

    def test_empty_partial_duplicate_and_stale(self):
        raw = self.market["raw"]
        now = datetime.fromisoformat(self.market["asof"])
        health.freshness(self.target, now + timedelta(hours=24))
        with self.assertRaisesRegex(health.Alert, "STALE"):
            health.freshness(self.target, now + timedelta(hours=37))
        raw["meta"]["crawled"] = 100
        with self.assertRaisesRegex(health.Alert, "REPEATED"):
            health.check(raw, self.target, 2, self.stats)
        raw["meta"]["crawled"] = 200
        raw["items"] = []
        with self.assertRaisesRegex(health.Alert, "NO_COMPARABLE"):
            health.check(raw, self.target, 2, self.stats)

    def test_same_sku_warning_and_block(self):
        raw = self.market["raw"]
        raw["meta"]["crawled"] = 200  # 降级样本时 crawled 可能 <140,本测试只验 SKU 变动
        q = next(q for q in raw["items"] if q["source"] == "cardnav" and not data.classify(q)["direct"])
        q["price"] *= 1.6
        health.check(raw, self.target, 2, self.stats)
        self.assertEqual(self.stats["changed_public_ranks"], [q["rank"]])
        q["price"] *= 4
        with self.assertRaisesRegex(health.Alert, "EXTREME_SKU"):
            health.check(raw, self.target, 2, self.stats)

    def test_comparable_median_anomaly(self):
        # 合成足够大的直充带质保样本,不依赖当日真实样本量(降级时可能只有 2 家)
        import copy
        raw = self.market["raw"]
        raw["meta"]["crawled"] = 200
        base = next(q for q in raw["items"]
                    if q["source"] == "cardnav" and data.classify(q)["direct"])
        clones = []
        for i in range(10):
            q = copy.deepcopy(base)
            q.update(shop=f"合成店{i}", shop_url=f"https://cardnav.example/shop/{i}",
                     url=f"https://shop.example/item/{i}", price=120.0, rank=100 + i)
            clones.append(q)
        raw["items"] = clones + [q for q in raw["items"] if q["source"] == "tracker"]
        previous = copy.deepcopy(raw)
        self.target.write_text(json.dumps(previous, ensure_ascii=False), encoding="utf-8")
        for q in raw["items"]:
            if q["source"] == "cardnav":
                q["price"] *= 4
        with self.assertRaisesRegex(health.Alert, "MEDIAN_SHOCK"):
            health.check(raw, self.target, 2, self.stats)

    def test_failed_build_does_not_publish(self):
        self.logs.mkdir()
        with patch.object(health, "BASE", self.site), \
             patch.object(health.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)):
            with self.assertRaisesRegex(health.Alert, "STATIC_BUILD_FAILED"):
                health.commit_snapshot({"invalid": True}, self.target, self.logs, True, self.stats)
        self.assertEqual(self.original, self.target.read_bytes())
        self.assertEqual(list(self.logs.iterdir()), [])

    def test_failing_cli_returns_nonzero_and_keeps_previous_file(self):
        # LibreOffice on Windows can expose its runtime directory as sys.executable.
        if (sys.platform == "win32" and Path(sys.executable).is_dir()
                and "libreoffice" in sys.executable.lower()):
            self.skipTest("LibreOffice exposes a directory instead of a Python executable")
        env = dict(os.environ, SHUKA_HEALTH_DIR=str(self.logs))
        bad = self.site / "invalid.json"
        bad.write_bytes(b"not-json-PRIVATE")
        result = subprocess.run([sys.executable, str(health.BASE / "fetch_prices.py"),
                                 "--check", "--out", str(bad)], capture_output=True, env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn(b"PRIVATE", result.stderr)
        self.assertEqual(bad.read_bytes(), b"not-json-PRIVATE")
        self.assertEqual(data.read(self.logs / "latest.json")["code"], "NO_VALID_SNAPSHOT")

    def test_no_logs_in_public_root(self):
        with self.assertRaisesRegex(health.Alert, "REPORT_INSIDE_SITE"):
            health.report_dir(health.BASE / "api" / "logs")


if __name__ == "__main__":
    unittest.main()
