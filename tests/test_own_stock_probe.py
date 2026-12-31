import unittest
from own_stock_probe import parse_panel,sku_for,apply_observation,failed
from v5_data import catalog_stock,catalog_payment
from v5_site import buyable

class OwnProbe(unittest.TestCase):
    def test_exact_observation(self):
        o=parse_panel("153.36",["库存很多","自动发货"],["支付宝支付"],True)
        self.assertEqual(o["price"],153.36)
        self.assertEqual(o["stock_label"],"库存很多")
        self.assertIsNone(o["stock"])
        self.assertEqual(o["payment_methods"],["支付宝"])
        self.assertTrue(o["public_purchase_ready"])

    def test_manual_and_missing_stock(self):
        o=parse_panel("85",["人工发货"],["支付宝支付","微信支付"],True)
        self.assertEqual(o["stock_label"],"库存待核实")
        self.assertFalse(o["public_purchase_ready"])

    def test_explicit_sold_out_and_disabled(self):
        o=parse_panel("82.13",["缺货","自动发货"],["支付宝支付"],False)
        self.assertEqual(o["stock"],0)
        self.assertFalse(o["public_purchase_ready"])
        self.assertFalse(parse_panel("128",["库存一般"],[],True)["public_purchase_ready"])

    def test_failed_attempt_invalidates_current_offer(self):
        row={"price":128,"stock_label":"库存一般","stock_checked_at":"2026-12-31","payment_methods":["支付宝"],"payment_checked_at":"2026-12-31"}
        r=failed(row)
        self.assertEqual(r["price"],128)
        self.assertEqual(catalog_stock(r,"2026-12-31")[0],"unknown")
        self.assertEqual(catalog_payment(r,"2026-12-31"),[])

    def test_price_jump_is_reviewed(self):
        row={"price":128}
        r,s=apply_observation(row,parse_panel("900",["库存一般"],["支付宝支付"],True),"2026-12-31T15:00:00+08:00")
        self.assertEqual(s,"price_change_review")
        self.assertEqual(r["price"],128)
        self.assertFalse(r["public_purchase_ready"])

    def test_no_other_shop_or_paths(self):
        for url in ("https://other.example/goods/G36650209","https://www.16688.com.cn/goods/G999","https://www.16688.com.cn/goods/G36650209?x=1"):
            with self.assertRaises(ValueError): sku_for(url)
