import unittest
from datetime import datetime, timedelta
from offer_freshness import CST, freshness, explicit_stock
from fetch_prices import independent_items, priceai_items

class Quality(unittest.TestCase):
    def test_freshness(self):
        day = datetime(2026,12,31,12,tzinfo=CST)
        self.assertEqual(freshness("2026-12-30 12:00", day), "recent")
        self.assertEqual(freshness("2026-12-28 12:00", day), "stale")
        self.assertEqual(freshness("2027-01-01 12:00", day), "invalid")
        self.assertEqual(freshness("", day), "unknown")

    def test_stock_evidence(self):
        for text, exp in [("库存一般","库存一般"),("库存 0 件","缺货"),
                          ("库存待核实",""),("缺货 有货",""),("库存 2 件","2")]:
            self.assertEqual(explicit_stock(text), exp)

    def test_multi_category_exact_tier_and_month(self):
        now = datetime(2026,12,31,12,tzinfo=CST)
        snap = {"generated_at":"2026-12-31 11:00","merchants":[{"name":"Example","url":"https://example.com","status":200,
          "offers":{"claude":[
          {"price_cny":149,"context":"Claude Pro 1个月 ¥149 Max ¥900"},
          {"price_cny":199,"context":"Claude Max ¥199 1个月"},
          {"price_cny":100,"context":"Claude Pro ¥100 质保30天"},
          {"price_cny":149,"context":"Claude Pro 1个月 ¥149 Max ¥900"}]}}]}
        claims,_=independent_items(now=now,category="claude-pro",snapshot=snap)
        self.assertEqual([x["price"] for x in claims],[149])
        self.assertEqual(claims[0]["stock"],"")
        self.assertEqual(independent_items(now=now+timedelta(days=4),category="claude-pro",snapshot=snap)[0],[])

    def test_priceai_zero_stock_is_not_for_sale(self):
        self.assertEqual(priceai_items({"top_offers":[{"status":"in_stock","url":"https://example.com","stock_count":0,"price":100}]}, "test"), [])

    def test_priceai_invalid_rows_do_not_poison_valid_feed(self):
        now=datetime.now(CST).isoformat()
        offer={"status":"in_stock","url":"https://example.com/product","price":120,
               "currency":"CNY","captured_at":now,"stock_count":1}
        invalid=[{**offer,"captured_at":""},{**offer,"captured_at":"nonsense"},
                 {**offer,"price":"bad"},{**offer,"currency":"USD"},
                 {**offer,"url":"javascript:bad"},{**offer,"stock_count":-1}]
        results=priceai_items({"top_offers":invalid+[offer]},"test")
        self.assertEqual(len(results),1)
        self.assertEqual(results[0]["price"],120)

    def test_independent_plus_requires_exact_month_price(self):
        now=datetime(2026,12,31,12,tzinfo=CST)
        snap={"generated_at":"2026-12-31 11:00","merchants":[{"name":"Example","url":"https://example.com",
          "status":200,"offers":{"plus":[{"price_cny":178,"context":"ChatGPT Plus ¥178 起"},
               {"price_cny":129,"context":"ChatGPT Plus 1个月 ¥129 3个月 ¥387"},
               {"price_cny":387,"context":"ChatGPT Plus 1个月 ¥129 3个月 ¥387"},
               {"price_cny":166,"context":"Plus ¥166 /月"}]}}]}
        self.assertEqual([x["price"] for x in independent_items(now=now,snapshot=snap)[0]],[129,166])
