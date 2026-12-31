"""Dated own-stock and payment observations must not become live guarantees."""
import unittest
from build_static import parse_stock, own_stock
from v5_data import catalog_stock, catalog_payment, load
from v5_site import buyable, payment_label

class OfferDataConsistency(unittest.TestCase):
    def test_stock_labels(self):
        for label in ("库存一般", "库存很多", "库存低", "余 2 件", 2):
            self.assertEqual(parse_stock(label)[0], "in")
        for label in (0, "0", "余 0 件", "缺货"):
            self.assertEqual(parse_stock(label)[0], "out")
        for label in (None, "", "库存待核实", "以商品页为准"):
            self.assertEqual(parse_stock(label)[0], "unknown")

    def test_stale_or_unconfirmed_stock(self):
        item = {"stock": None, "stock_label": "库存一般", "stock_checked_at": "2026-12-31"}
        self.assertEqual(catalog_stock(item, "2026-12-31"), ("in", "库存一般", None))
        self.assertEqual(catalog_stock(item, "2027-01-01")[0], "unknown")
        self.assertEqual(catalog_stock({"updated": "2026-12-31", "stock": 3}, "2026-12-31")[0], "unknown")
        self.assertEqual(own_stock({"stock": "库存一般", "stock_checked_at": "2026-12-31", "verified_live": False}, "2026-12-31")[0], "in")

    def test_payment_evidence(self):
        row = {"payment_methods": ["支付宝"], "payment_checked_at": "2026-12-31"}
        self.assertEqual(catalog_payment(row, "2026-12-31"), ["支付宝"])
        self.assertEqual(catalog_payment(row, "2027-01-01"), [])
        self.assertIn("待核实", payment_label({}))

    def test_shared_state(self):
        m = load()
        p = next(p for p in m["own"] if p["id"] == "chatgpt-plus")
        qs = [q for q in m["quotes"] if q["own"] and q["platform"] == "16688"]
        if p["stock_state"] == "out":
            self.assertFalse(qs)
        else:
            self.assertEqual(len(qs), 1)
            q=qs[0]
            self.assertEqual((q["price"], q["stock_text"], q["url"]), (p["price"], p["stock"], p["url"]))
        for p in m["own"]:
            if p["stock_state"] != "in":
                self.assertFalse(buyable(p))
