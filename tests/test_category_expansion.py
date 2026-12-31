"""X线数据规模扩张:新品类配置与 PriceAI Top 报价并入去重。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import fetch_prices as fp


def _row(url, shop="店A", price=100.0):
    return {"rank": 1, "shop": shop, "shop_url": "https://cardnav.xyz/market/shop/x",
            "title": "ChatGPT Go 月卡质保30天直充", "variant": "ChatGPT",
            "price": price, "currency": "CNY", "stock": "5", "score": None,
            "score_type": "product", "platform": "链动小铺", "source": "cardnav",
            "url": url, "refreshed": None}


class CategoryExpansionTest(unittest.TestCase):
    def test_new_categories_have_priceai_fallback(self):
        pids = {c[0] for c in fp.EXTRA_CATEGORIES}
        for pid in ("chatgpt-go", "claude-max", "codex-credits", "perplexity-pro"):
            self.assertIn(pid, pids)
            self.assertIn(pid, fp.PRICEAI_CATEGORY_SLUGS)

    def test_ab_categories_have_product_definition_and_fallback(self):
        # AB线:采集品类必须同时有产品定义(报告页/产品页不404)与 PriceAI fallback
        import v5_data
        pids = {c[0] for c in fp.EXTRA_CATEGORIES}
        catalog_ids = {p["id"] for p in v5_data.load()["products"]}
        for pid in ("chatgpt-pro-100", "chatgpt-pro-200", "claude-max-5x",
                    "gemini-ultra-5x", "gemini-ultra-20x", "gemini-plus"):
            self.assertIn(pid, pids)
            self.assertIn(pid, fp.PRICEAI_CATEGORY_SLUGS)
            self.assertIn(pid, catalog_ids)
            self.assertIn(pid, v5_data.BRANDS)

    def test_priceai_top_merged_and_deduped_by_url(self):
        cardnav_rows = [_row("https://wzyp.cn/item/a"), _row("https://wzyp.cn/item/b", "店B", 110.0)]
        product = {"slug": "chatgpt-go", "top_offers": [
            {"status": "in_stock", "url": "https://wzyp.cn/item/a", "price": 100,
             "source_id": "ldxp-x", "source_store_name": "店A", "title": "重复条",
             "stock_count": 3, "currency":"CNY","captured_at": __import__("datetime").datetime.now(fp.CST).isoformat()},
            {"status": "in_stock", "url": "https://wzyp.cn/item/c", "price": 90,
             "source_id": "ldxp-y", "source_store_name": "店C", "title": "ChatGPT Go 直充质保30天",
             "stock_count": 2, "currency":"CNY","captured_at": __import__("datetime").datetime.now(fp.CST).isoformat()},
            {"status": "out_of_stock", "url": "https://wzyp.cn/item/d", "price": 80,
             "source_id": "ldxp-z", "source_store_name": "店D", "title": "缺货条",
             "stock_count": 0, "currency":"CNY","captured_at": __import__("datetime").datetime.now(fp.CST).isoformat()},
        ]}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "multi.json"
            with mock.patch.object(fp, "EXTRA_CATEGORIES",
                                   [("chatgpt-go", "gpt-go", "ChatGPT Go", 15.0)]), \
                 mock.patch.object(fp, "fetch", return_value="<html/>"), \
                 mock.patch.object(fp, "parse_rows", return_value=list(cardnav_rows)), \
                 mock.patch.object(fp, "fetch_priceai_products",
                                   return_value={"chatgpt-go": product}), \
                 mock.patch.object(fp, "chain_store_items", return_value=[]), \
                 mock.patch.object(fp, "_merge_category_history", return_value=None):
                payload = fp.collect_categories(out_path=str(out))
        cat = payload["categories"]["chatgpt-go"]
        self.assertEqual(cat["crawled"], 3)  # 2 CardNav + 1 PriceAI 新增,重复/缺货不计
        self.assertEqual(cat["count"], 3)
        self.assertEqual(cat["shops"], 3)
        self.assertEqual(cat["all"]["min"], 90.0)


    def test_history_merge_accepts_list_format(self):
        # 回归:落盘 categories 是 list,合并不得崩(曾致多品类停更 4 天)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "data").mkdir()
            (base / "data/category-history.json").write_text(json.dumps(
                {"version": 1, "categories": {"claude-pro": [
                    {"date": "2026-12-26", "count": 89}]}}), encoding="utf-8")
            cm = {"fetched_at": "2026-12-30T01:00:00+08:00", "source": "CardNav",
                  "count": 95, "shops": 90, "all": {"median": 100},
                  "direct": {"count": 10, "median": 110},
                  "bare": {"count": 85, "median": 90}}
            out = fp._merge_category_history(base, {"claude-pro": cm})
            days = out["categories"]["claude-pro"]
            self.assertEqual([d["date"] for d in days],
                             ["2026-12-26", "2026-12-30"])


if __name__ == "__main__":
    unittest.main()
