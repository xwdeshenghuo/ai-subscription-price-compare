import unittest
from datetime import datetime, timedelta, timezone

import fetch_independent as fi
import fetch_prices

CST = timezone(timedelta(hours=8))


def merchants(n, prefix="ctx"):
    return [{"name": f"s{i}", "url": f"https://s{i}.example/",
             "offers": {"plus": [{"price_cny": 120 + i,
                                  "context": f"{prefix}{i}"}]}}
            for i in range(n)]


class IndependentGuard(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 28, 15, 0, tzinfo=CST)
        self.old = {"generated_at": "2026-12-28 00:25",
                    "merchants": merchants(10)}

    def test_plus_count_dedupes_mirror(self):
        ms = merchants(3)
        ms[1]["offers"]["plus"][0]["context"] = "ctx0"
        self.assertEqual(fi.plus_count(ms), 2)

    def test_collapsed_round_keeps_fresh_old(self):
        self.assertTrue(fi.should_keep_old(3, self.old, self.now))

    def test_healthy_round_replaces(self):
        self.assertFalse(fi.should_keep_old(9, self.old, self.now))

    def test_expired_old_not_kept(self):
        old = {"generated_at": "2026-12-25 00:25",
               "merchants": merchants(10)}
        self.assertFalse(fi.should_keep_old(3, old, self.now))

    def test_no_old_snapshot(self):
        self.assertFalse(fi.should_keep_old(0, None, self.now))


class RefreshGate(unittest.TestCase):
    def args(self, **kw):
        base = {"no_independent": False, "with_independent": False,
                "with_categories": False}
        base.update(kw)
        return type("A", (), base)()

    def test_test_invocation_does_not_crawl(self):
        self.assertFalse(fetch_prices.should_refresh_independent(self.args()))

    def test_ci_full_round_refreshes(self):
        self.assertTrue(fetch_prices.should_refresh_independent(
            self.args(with_categories=True)))

    def test_no_independent_overrides(self):
        self.assertFalse(fetch_prices.should_refresh_independent(
            self.args(with_categories=True, no_independent=True)))


class ExtractPlusExclusions(unittest.TestCase):
    """AA线:其他产品线的 Plus 字样/优惠金额/官方折合价不是 Plus 售价。"""

    def prices(self, html, product="plus"):
        return [h["price_cny"] for h in fi.extract(html, product)]

    def test_google_one_carpool_not_plus(self):
        html = "<p>Google One 有空位 Google AI Plus 2T , 拼车 ¥ 96 / 年</p>"
        self.assertEqual(self.prices(html), [])

    def test_gemini_and_grok_plus_not_chatgpt_plus(self):
        html = ("<p>订阅 Gemini Plus ¥ 188 / 月</p>"
                "<p>Grok Plus 人工协助订阅 ¥ 98 订阅</p>")
        self.assertEqual(self.prices(html), [])

    def test_discount_amount_and_coupon_price_not_list_price(self):
        html = "<p>Plus ¥149起 领券最高立减 ¥100，Plus 券后 ¥138</p>"
        self.assertEqual(self.prices(html), [149.0])

    def test_official_converted_price_excluded(self):
        html = "<p>ChatGPT Plus ¥139/月 官方折合人民币约 ¥144 起</p>"
        self.assertEqual(self.prices(html), [139.0])

    def test_gemini_extraction_not_killed_by_plus_exclusions(self):
        html = "<p>Gemini Pro 官方直充 ¥ 159 / 月 Google 账号开通</p>"
        self.assertEqual(self.prices(html, "gemini"), [159.0])

    def test_real_plus_offer_kept(self):
        html = "<p>ChatGPT Plus 官方直充月卡 库存 14 ¥130.00</p>"
        self.assertEqual(self.prices(html), [130.0])


if __name__ == "__main__":
    unittest.main()
