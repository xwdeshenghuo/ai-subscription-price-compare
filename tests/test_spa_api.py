import unittest

import fetch_independent as fi


class SpaApiExtract(unittest.TestCase):
    def test_lowercase_plus(self):
        html = "<p>直充你自己账号，解锁官网plus全部功能。¥ 180 / 月</p>"
        hits = fi.extract(html, "plus")
        self.assertEqual([h["price_cny"] for h in hits], [180.0])

    def test_half_price_excluded_and_alt_rule(self):
        html = ("<p>正规 Plus 月卡与官方半价 Plus 月卡有什么区别？"
                "官方半价月卡（¥70）仅适用于有半价资格的账号；"
                "常规账号请直接选择正规质保月卡（¥132.50）。</p>")
        hits = fi.extract(html, "plus")
        self.assertEqual([h["price_cny"] for h in hits], [132.5])

    def test_alt_rule_not_used_when_main_hits(self):
        html = "<p>ChatGPT Plus ¥150 正规质保月卡（¥132.50）</p>"
        hits = fi.extract(html, "plus")
        self.assertEqual([h["price_cny"] for h in hits], [150.0])


class GoaiplusCatalog(unittest.TestCase):
    DATA = {
        "products": [
            {"id": "chatgpt", "name": "ChatGPT 会员充值", "visible": True,
             "method": "账号直充", "homeLabels": ["充到自己的账号", "质保一个月"]},
            {"id": "jpgpt", "name": "ChatGPT Plus 成品号", "visible": True,
             "method": "账号资料交付", "homeLabels": []},
            {"id": "gemini", "name": "Gemini Pro", "visible": True,
             "method": "账号直充", "homeLabels": []},
        ],
        "plans": [
            {"product_id": "chatgpt", "name": "Plus", "price_cents": 12000,
             "listed": True, "enabled": 1, "archived": False},
            {"product_id": "chatgpt", "name": "Pro 100", "price_cents": 66000,
             "listed": True, "enabled": 1, "archived": False},
            {"product_id": "chatgpt", "name": "ChatGPT Plus 1个月",
             "price_cents": 12000, "listed": False, "enabled": 0,
             "archived": True},
            {"product_id": "jpgpt", "name": "GPT Plus 一个月成品账号",
             "price_cents": 8000, "listed": True, "enabled": 1,
             "archived": False},
            {"product_id": "gemini", "name": "Gemini Pro",
             "price_cents": 12000, "listed": True, "enabled": 1,
             "archived": False},
        ],
    }

    def test_parse(self):
        offers = fi.parse_goaiplus(self.DATA)
        self.assertEqual([o["price_cny"] for o in offers["plus"]], [120.0])
        self.assertIn("账号直充", offers["plus"][0]["context"])
        self.assertIn("质保一个月", offers["plus"][0]["context"])
        self.assertEqual([o["price_cny"] for o in offers["gemini"]], [120.0])
        self.assertEqual(offers["claude"], [])


if __name__ == "__main__":
    unittest.main()
