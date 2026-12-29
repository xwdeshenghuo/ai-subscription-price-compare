import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import merchant_feed as mf

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone(timedelta(hours=8)))
FRESH = (NOW - timedelta(hours=1)).isoformat()
STALE = (NOW - timedelta(hours=100)).isoformat()

GOOD = {"product": "ChatGPT Plus 月卡 直充带质保", "price": 125,
        "currency": "CNY", "stock": 10,
        "url": "https://shop.example.com/product/plus",
        "updated_at": FRESH, "warranty": "质保30天", "mode": "直充带质保"}


class SpecFeed(unittest.TestCase):
    def run_feed(self, items, pool=()):
        return mf.dry_run({"items": items}, "示例商家",
                          feed_url="https://shop.example.com/api/catalog.json",
                          pool_items=pool, check_robots=False, now=NOW)

    def test_good_row_accepted(self):
        r = self.run_feed([GOOD])
        self.assertEqual(r["counts"], {"rows": 1, "accepted": 1,
                                       "rejected": 0, "duplicates": 0})
        self.assertEqual(r["accepted"][0]["source"], "商家feed")

    def test_placeholder_and_currency_rejected(self):
        r = self.run_feed([dict(GOOD, price=0.1),
                           dict(GOOD, price=20, currency="USD",
                                url="https://shop.example.com/product/usd")])
        self.assertEqual(r["counts"]["rejected"], 2)

    def test_cross_domain_url_rejected(self):
        r = self.run_feed([dict(GOOD, url="https://www.16688.com.cn/goods/X")])
        self.assertEqual(r["counts"]["rejected"], 1)
        self.assertIn("不同域", r["rejected"][0]["errors"][0])

    def test_stale_and_bad_mode_rejected(self):
        r = self.run_feed([dict(GOOD, updated_at=STALE),
                           dict(GOOD, mode="保证不封号",
                                url="https://shop.example.com/product/b")])
        self.assertEqual(r["counts"]["rejected"], 2)

    def test_duplicate_rows_and_pool_dedupe(self):
        pool = [{"url": "https://shop.example.com/product/plus"}]
        r = self.run_feed([GOOD, GOOD], pool=pool)
        self.assertEqual(r["counts"]["rejected"], 1)   # feed 内重复行
        self.assertEqual(r["counts"]["duplicates"], 1)  # 与池同 URL
        self.assertEqual(r["counts"]["accepted"], 0)


class CatalogApiFeed(unittest.TestCase):
    DATA = {
        "products": [{"id": "chatgpt", "name": "ChatGPT 会员充值",
                      "visible": True, "method": "账号直充",
                      "homeLabels": ["质保一个月"]}],
        "plans": [{"product_id": "chatgpt", "name": "Plus",
                   "price_cents": 12000, "listed": True, "enabled": 1,
                   "archived": False}],
    }

    def test_goaiplus_shape(self):
        r = mf.dry_run(self.DATA, "GOAIPlus",
                       product_url="https://goaiplus.shop/product/chatgpt",
                       feed_url="https://goaiplus.shop/api/catalog",
                       check_robots=False, now=NOW)
        self.assertEqual(r["shape"], "catalog-api")
        self.assertEqual(r["counts"]["accepted"], 1)
        self.assertEqual(r["accepted"][0]["price"], 120.0)
        self.assertEqual(r["accepted"][0]["mode"], "直充带质保")


class RobotsGate(unittest.TestCase):
    def fake(self, text):
        return lambda url: (200, text)

    def test_explicit_allow(self):
        ok, ev = mf.robots_allows(
            "https://goaiplus.shop/api/catalog",
            fetch=self.fake("User-agent: *\nDisallow: /api/\n"
                            "Allow: /api/catalog$\n"))
        self.assertTrue(ok)
        self.assertIn("/api/catalog", ev)

    def test_disallow_only_blocked(self):
        ok, _ = mf.robots_allows(
            "https://x.example.com/api/catalog",
            fetch=self.fake("User-agent: *\nDisallow: /api/\n"))
        self.assertFalse(ok)

    def test_no_rule_blocked(self):
        ok, _ = mf.robots_allows(
            "https://x.example.com/feed.json",
            fetch=self.fake("User-agent: *\nDisallow: /admin/\n"))
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
