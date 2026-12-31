"""Offline regression tests. All writes are confined to temporary directories."""
import copy
import csv
from xml.etree import ElementTree
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import build_static
import extras_pages
import fetch_prices
import v5_data as model


class Classification(unittest.TestCase):
    def test_six_delivery_types_without_price_inference(self):
        # Examples of variant/title disagreement observed in the public feed,
        # interleaved with deliberately ambiguous edge cases, not market data.
        samples = [
            ("Plus 直充自己账号 质保 30 天", "未分类", model.DIRECT, True),
            ("官方代充自己账号 质保 30 天", "ChatGPT", model.DIRECT, True),
            ("Plus 正价代充，质保一个月", "代充", model.UNKNOWN, False),
            ("官方直充|月卡|质保30天订阅", "GPT(pro额度全体翻倍)", model.DIRECT, True),
            ("Plus 充值个人账号", "代充", model.DIRECT, False),
            ("Plus 直充本人号 无质保", "直充", model.DIRECT, False),
            ("Plus 直充，质保订阅，封号不质保", "直充", model.DIRECT, True),
            ("Plus 直充 质保1天", "直充", model.DIRECT, False),
            ("Plus 直充 质保30天 不退不换", "直充", model.DIRECT, False),
            ("Plus成品号（续费130）封号也质保30天", "G plus / Pro正规代充", model.FINISHED, False),
            ("3人拼车 成品号 质保30天", "官方代充", model.SHARED, False),
            ("家庭组车位 月卡", "会员", model.SHARED, False),
            ("半价资格直充 月卡 质保30天", "Plus", model.CONDITIONAL, False),
            ("Codex 250额度 充个人账号", "直充", model.CREDITS, False),
            ("Codex Plus 卡密 质保30天", "官方代充", model.UNKNOWN, False),
            ("Plus 月卡", "官方订阅", model.UNKNOWN, False),
            ("Plus 直充年卡 质保30天", "直充", model.UNKNOWN, False),
        ]
        for title, variant, delivery, direct in samples:
            for price in (1, 9999):
                with self.subTest(title=title, price=price):
                    got = model.classify(dict(title=title, variant=variant, price=price))
                    self.assertEqual((got["delivery"], got["direct"]), (delivery, direct))
                    self.assertFalse(got["verified"] or got["authorized"])
                    self.assertTrue(got["risk"])

    def test_warranty_is_not_subscription_period(self):
        self.assertEqual(model.warranty("Plus 30天月卡"), "未注明")
        self.assertEqual(model.warranty("Plus 质保订阅一个月"), "1个月")
        self.assertEqual(model.warranty("Plus 质保 30 天"), "30天")
        self.assertEqual(model.warranty("Plus 30天质保"), "30天")
        self.assertEqual(model.warranty("不提供质保"), "无质保")
        self.assertEqual(model.warranty("质保订阅，封号不质保"), "有质保，期限未明")

    def test_price_uses_decimal_rounding(self):
        self.assertEqual(model.median([116.63, 117]), 116.82)
        self.assertIsNone(model.median([]))
        self.assertEqual(model.summarize([]), {"min": None, "max": None, "median": None, "count": 0})


class Sources(unittest.TestCase):
    def test_live_snapshot_agrees_with_legacy_summary_interface(self):
        m = model.load()
        self.assertTrue(m["quotes"])
        self.assertTrue(all(q["delivery"] in model.GROUPS for q in m["quotes"]))
        self.assertTrue(all(q["delivery"] == model.DIRECT and "质保" in q["title"]
                            for q in m["quotes"] if q["direct"]))
        self.assertTrue(all(not p["authorized"] for p in m["products"]))
        st = extras_pages._stats(m["quotes"], build_static.normalize_category, build_static.mode_of)
        self.assertEqual((st["warr_n"], st["warr_med"], st["warr_lo"], st["warr_hi"]),
                         tuple(m["summary"][k] for k in ("count", "median", "min", "max")))
        self.assertEqual(len(m["own"]), len(m["own_data"]["products"]))
        self.assertTrue(all(p["id"] and p["source"] and p["authorization"] for p in m["own"]))

    def test_conflict_blocks_publication(self):
        m = model.load()
        row = next(o for o in m["raw"]["items"] if o.get("platform") == "16688" and o.get("source") == "tracker")
        row["price"] += 1
        with self.assertRaisesRegex(ValueError, "报价冲突"):
            model.load(data=m["raw"])

    def test_refuse_invalid_price_and_link(self):
        for key, value in [("price", float("nan")), ("price", -1), ("url", "javascript:alert(1)")]:
            data = model.read(model.BASE / "prices.json")
            data["items"][0][key] = value
            with self.assertRaises(ValueError):
                model.load(data=data, kept=data["items"])

    def test_export_round_trip_and_price_change(self):
        m = model.load()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            seed = model.read(model.BASE / "api" / "latest.json")
            model._write_json(root / "api" / "latest.json", seed)
            model.export(m, root)
            model.export(m, root)
            self.assertFalse(model.validate(m, root)["errors"])
            before = (root / "api/daily.json").read_bytes()
            manual = copy.deepcopy(m["own_data"])
            gemini = next(o for o in manual["products"] if "Gemini" in o["name"])
            gemini["price"] += 1
            old_read = model.read
            with patch.object(model, "read", side_effect=lambda p:manual if p.name == "own_products.json" else old_read(p)):
                edited = model.load()
            model.export(edited, root)
            self.assertNotEqual(before, (root / "api/daily.json").read_bytes())
            daily = model.read(root / "api/daily.json")
            self.assertEqual(daily["yearly_total_cny"]["gemini_cny"], gemini["price"] * 12)
            with (root / "data/sheets_import.csv").open(encoding="utf-8", newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))), len(m["quotes"]))
            daily["today_direct_warranty_median_cny"] = -1
            model._write_json(root / "api/daily.json", daily)
            with self.assertRaisesRegex(ValueError, "daily.json"):
                model.validate(edited, root)

    def test_partial_collection_never_replaces_last_good_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prices.json"
            path.write_text("old", encoding="utf-8")
            # 双源全挂(CardNav空页+PriceAI feed非JSON)才整轮失败且不覆盖旧数据;
            # 单源故障走 fallback,见 test_fetch_fallback
            with patch.object(sys, "argv", ["fetch_prices.py", "--out", str(path), "--no-build",
                                            "--health-dir", directory]), \
                 patch.object(fetch_prices, "fetch", return_value="<html></html>"):
                with self.assertRaises(Exception):
                    fetch_prices.main()
            self.assertEqual(path.read_text(encoding="utf-8"), "old")

    def test_feeds_and_tools_use_current_values_without_writing_pages(self):
        m = model.load()
        capture = {}
        # Isolate just this batch. Never invoke the downstream site generator.
        with patch.object(extras_pages, "_write", side_effect=capture.__setitem__), \
             patch.dict(sys.modules, {"extras_batch4": Mock()}):
            sys.modules["extras_batch4"].build_batch4.side_effect = StopIteration
            with self.assertRaises(StopIteration):
                extras_pages.build_extras(m["raw"], m["quotes"], m["asof"][:10],
                    lambda t, d, html, root, url: html, build_static.esc,
                    build_static.normalize_category, build_static.mode_of, [])
        for name in ("feed.xml", "daily-card.svg"):
            ElementTree.fromstring(capture[name])
            self.assertIn("¥" + str(m["summary"]["median"]), capture[name])
        for name in ("examples/query_prices.py", "examples/tg_price_bot.py"):
            compile(capture[name], name, "exec")
        plus = next(p for p in m["own"] if p["id"] == "chatgpt-plus")
        self.assertIn('value="%s"' % plus["price"], capture["tools/annual-cost/index.html"])

    def test_tracker_needs_explicit_shop_sku_and_price(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "ledger.md"
            p.write_text("## 实查更新 2026-12-14\n链动 其他商品 ¥86\n链动 Plus 菲区 ¥129.50\n"
                         "## 实查更新 2026-12-01\n链动 Plus 成品账号 ¥80", encoding="utf-8")
            records = fetch_prices.parse_tracker(p)["items"]
            self.assertEqual([(q["title"], q["price"]) for q in records], [("Plus 菲区", 129.5)])

    def test_stopped_tracker_does_not_block_catalog_price(self):
        # bijia-tracker stopped 2026-12-09; its stale Plus price must not
        # conflict with a later audited catalog price change.
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "ledger.md"
            p.write_text("## 实查更新 2026-12-09\n16688 ChatGPT Plus ¥122\n链动 Plus 菲区 ¥128",
                         encoding="utf-8")
            tracker = fetch_prices.load_tracker(str(p))
            plus = next(p for p in model.load()["own"] if p["id"] == "chatgpt-plus")
            self.assertEqual([q["price"] for q in tracker["items"]], [plus["price"]])

    def test_tracker_does_not_claim_stock_when_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(fetch_prices, "DEFAULT_TRACKER", Path(directory) / "absent"):
                tracker = fetch_prices.load_tracker()
            self.assertTrue(tracker["items"])
            for row in tracker["items"]:
                if row["platform"]=="16688":
                    item=next(p for p in model.load()["own"] if p["id"]=="chatgpt-plus")
                    self.assertEqual(model.classify(row)["warranty"], item["warranty"])
                    self.assertEqual(row["refreshed"], item["collected_at"])
                    self.assertEqual(row["price"], item["price"])
                    if item["warranty"]=="30天":
                        self.assertTrue(model.classify(row)["direct"])
                self.assertEqual(row["stock"], item["stock"] if row["platform"]=="16688" and item["stock_state"] != "unknown" else "")
                self.assertFalse(row["verified_live"])


if __name__ == "__main__":
    unittest.main()
