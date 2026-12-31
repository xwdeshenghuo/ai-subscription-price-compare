"""Multi-source fallback: CardNav pagination block degrades, PriceAI supplements."""
import json
import sys
import tempfile
import urllib.error
from pathlib import Path
from unittest.mock import patch
import unittest

import fetch_prices as fetch


def row(rank, price=120.0):
    return (f'<tr><th data-label="序号">{rank}</th>'
            f'<td><a href="https://shop.example/item/{rank}" class="product-link">'
            f'Plus 直充质保30天 {rank}</a>'
            f'<span class="flat-category-label">直充</span></td>'
            f'<td class="flat-price-cell">¥{price}</td>'
            f'<td><span class="stock-badge-in-stock">有货</span></td>'
            f'<td><a class="merchant-link merchant-text" href="/market/shop/s{rank}">店{rank}</a>'
            f'<span class="shop-platform-label-text">16688</span></td></tr>')


PAGE1 = "<table><tr><th>表头</th></tr>" + "".join(row(i) for i in range(1, 101)) + "</table>"
PRICEAI = {"chatgpt-plus-recharge": {"slug": "chatgpt-plus-recharge", "top_offers": [
    {"status": "in_stock", "url": "https://other.example/plus", "source_id": "ldxp-x",
     "source_store_name": "PriceAI店", "title": "Plus 卡付直充 30天质保", "price": 107,
     "currency": "CNY", "captured_at": __import__("datetime").datetime.now(fetch.CST).isoformat()}]}}


class Fallback(unittest.TestCase):
    def run_collect(self, fake_fetch):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name) / "prices.json"
        argv = ["fetch_prices.py", "--out", str(out), "--no-build", "--pages", "5",
                "--health-dir", str(Path(tmp.name) / "logs")]
        with patch.object(fetch, "fetch", side_effect=fake_fetch), \
             patch.object(fetch, "fetch_priceai_products", return_value=PRICEAI), \
             patch.object(fetch.time, "sleep", return_value=None), \
             patch.object(sys, "argv", argv):
            fetch.main()
        return json.loads(out.read_text(encoding="utf-8"))

    def test_page2_403_degrades_to_page1_plus_priceai(self):
        def fake(url):
            if "page=" in url:
                raise urllib.error.HTTPError(url, 403, "Forbidden", None, None)
            return PAGE1
        data = self.run_collect(fake)
        self.assertEqual(data["meta"]["pages_fetched"], 1)
        self.assertIn("403", data["meta"]["degraded"])
        self.assertEqual(data["meta"]["priceai_items"], 1)
        self.assertTrue(any(i["source"] == "priceai" for i in data["items"]))
        self.assertGreaterEqual(len(data["items"]), 100)

    def test_cardnav_down_falls_back_to_priceai_only(self):
        def fake(url):
            raise urllib.error.HTTPError(url, 403, "Forbidden", None, None)
        data = self.run_collect(fake)
        self.assertEqual(data["meta"]["pages_fetched"], 0)
        self.assertTrue(any(i["source"] == "priceai" for i in data["items"]))

    def test_cardnav_timeout_falls_back_to_priceai_only(self):
        # 非403单源故障(超时/5xx)同样不得拖垮整轮
        def fake(url):
            raise urllib.error.URLError("timed out")
        data = self.run_collect(fake)
        self.assertEqual(data["meta"]["pages_fetched"], 0)
        self.assertTrue(any(i["source"] == "priceai" for i in data["items"]))

    def test_cardnav_empty_page1_falls_back_to_priceai_only(self):
        data = self.run_collect(lambda url: "<html>改版空页</html>")
        self.assertEqual(data["meta"]["pages_fetched"], 0)
        self.assertTrue(any(i["source"] == "priceai" for i in data["items"]))


if __name__ == "__main__":
    unittest.main()


class PriceAILowStock(unittest.TestCase):
    def test_low_stock_kept_with_count(self):
        product = {"top_offers": [
            {"status": "low_stock", "url": "https://a.example/1", "source_id": "x",
             "source_store_name": "A", "title": "Plus 直充", "price": 108,
             "stock_count": 1, "currency":"CNY", "captured_at": __import__("datetime").datetime.now(fetch.CST).isoformat()},
            {"status": "out_of_stock", "url": "https://a.example/2", "source_id": "y",
             "source_store_name": "B", "title": "Plus 直充", "price": 109,
             "stock_count": 0}]}
        items = fetch.priceai_items(product, "ChatGPT Plus 正价代充")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["stock"], "1")


class IndependentItems(unittest.TestCase):
    def test_fresh_snapshot_merged_and_mirror_deduped(self):
        from datetime import datetime, timedelta
        now = datetime.now(fetch.CST)
        items, at = fetch.independent_items(now=now)
        # 仓库内快照若已超 48h 则为空;新鲜时镜像原文只计一次
        if items:
            self.assertTrue(all(i["source"] == "independent" for i in items))
            shops = [i["shop"] for i in items]
            self.assertFalse("瑶瑶ai训练师" in shops and "奶糖小店" in shops
                             and len(items) > 10)
        stale, _ = fetch.independent_items(now=now + timedelta(days=30))
        self.assertEqual(stale, [])


class StockBadgeNumeric(unittest.TestCase):
    def test_numeric_stock_count_parsed(self):
        # 2026-12-23 源站改版:库存徽标显示数字量而非有货文案
        html = ("<table><tr><th>表头</th></tr>"
                + row(1).replace(">有货</span>", ">79</span>")
                + row(2).replace("stock-badge-in-stock\">有货",
                                 "stock-badge-out-of-stock\">缺货")
                + "</table>")
        items = fetch.parse_rows(html)
        self.assertEqual(items[0]["stock"], "79")
        self.assertEqual(items[1]["stock"], "缺货")


class FetchRetry(unittest.TestCase):
    def test_transient_failure_retried_then_succeeds(self):
        calls = {"n": 0}
        class Resp:
            headers = {}
            def read(self): return "ok".encode()
            def __enter__(self): return self
            def __exit__(self, *a): return False
        def flaky(req, timeout=None):
            calls["n"] += 1
            if calls["n"] < 3:
                raise urllib.error.URLError("timed out")
            return Resp()
        with patch.object(fetch.urllib.request, "urlopen", side_effect=flaky), \
             patch.object(fetch.time, "sleep", return_value=None):
            self.assertEqual(fetch.fetch("https://example.com"), "ok")
        self.assertEqual(calls["n"], 3)

    def test_403_challenge_not_retried(self):
        calls = {"n": 0}
        def blocked(req, timeout=None):
            calls["n"] += 1
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", None, None)
        with patch.object(fetch.urllib.request, "urlopen", side_effect=blocked), \
             patch.object(fetch.time, "sleep", return_value=None):
            with self.assertRaises(urllib.error.HTTPError):
                fetch.fetch("https://example.com")
        self.assertEqual(calls["n"], 1)
