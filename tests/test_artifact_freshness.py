"""提交产物新鲜度门禁(2026-12-30 Y线)。

背景:W线发现提交版 sitemap 过期(生成器能出 306 条、提交版 226 条);
Y线全扫又发现 archive 时间序列停在 2026-12-23、embed 兜底价写死旧价、
sitemap lastmod 被构建日虚增。本测试在每日流水线 build 后运行,
断言各生成产物与源数据同日/同口径,过期即红,不靠人工巡查。

注意:多品类采集失败时 categories 数据允许停在旧日(保留旧数据发布
优于整轮失败),门禁只断言页面如实披露该日期,不因源站故障卡死发布。
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding="utf8")


def load(rel):
    return json.loads(read(rel))


def sitemap_text():
    # sitemap.xml 已是分片索引(2027-01-01 批次6),页面 URL 在各分片里
    return "".join(p.read_text(encoding="utf8")
                   for p in sorted(ROOT.glob("sitemap-*.xml")))


class ArtifactFreshness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prices = load("prices.json")
        cls.fetched = cls.prices["meta"]["fetched_at"]
        cls.date = cls.fetched[:10]

    def test_median_and_stats_same_day(self):
        for rel in ("api/median.json", "api/stats.json", "api/daily.json"):
            self.assertEqual(load(rel)["date"], self.date, rel)

    def test_history_asof_matches_fetch(self):
        hist = load("api/history.json")
        self.assertEqual(hist["asof"], self.fetched)
        self.assertEqual(hist["history"][-1]["date"], self.date)

    def test_archive_timeseries_not_stale(self):
        hist = load("api/history.json")
        last = hist["history"][-1]
        csv_lines = read("archive/price-timeseries/plus.csv").strip().splitlines()
        self.assertEqual(csv_lines[0], "date,count,min,median,max")
        self.assertEqual(len(csv_lines) - 1, len(hist["history"]))
        self.assertTrue(csv_lines[-1].startswith(last["date"] + ","),
                        csv_lines[-1])
        page = read("archive/price-timeseries/index.html")
        self.assertIn('"temporalCoverage":"%s/%s"'
                      % (hist["history"][0]["date"], last["date"]), page)
        self.assertIn("结论句（带日期与样本）：%s" % last["date"], page)

    def test_badge_matches_median(self):
        badge = load("badge/plus.json")
        median = load("api/median.json")["direct_warranty"]["median_cny"]
        self.assertIn("中位¥%g" % median, badge["message"])

    def test_merchants_same_fetch(self):
        merchants = load("merchant/merchants.json")
        self.assertEqual(merchants["fetched_at"][:10], self.date)
        self.assertTrue(merchants["merchants"])

    def test_llms_freshness_header(self):
        for rel in ("llms.txt", "llms-full.txt"):
            head = read(rel)[:600]
            self.assertIn("最后生成 %s" % self.date, head, rel)

    def test_sitemap_covers_all_published_routes(self):
        locs = set(re.findall(r"<loc>https://shukaplanet\.com([^<]*)</loc>",
                              sitemap_text()))
        routes = {item[1] for item in load("assets/search-v5.json")}
        self.assertEqual(locs, routes)

    def test_sitemap_product_lastmod_is_data_date(self):
        entries = dict(re.findall(
            r"<loc>(https://shukaplanet\.com[^<]*)</loc><lastmod>([^<]+)</lastmod>",
            sitemap_text()))
        cats = load("api/categories.json")
        cat_date = cats["fetched_at"][:10]
        # Plus 数据为当日采集,lastmod 应为当日
        self.assertEqual(
            entries["https://shukaplanet.com/products/chatgpt-plus/"], self.date)
        # 品类产品 lastmod 不得晚于品类数据与自营核价中较新者,
        # 更不得在品类数据过期时虚报构建日
        if cat_date < self.date:
            for pid in cats["categories"]:
                lm = entries.get("https://shukaplanet.com/products/%s/" % pid)
                if lm:
                    self.assertLess(lm, self.date,
                                    "%s lastmod %s 虚增(品类数据 %s)"
                                    % (pid, lm, cat_date))

    def test_category_pages_disclose_data_date(self):
        cats = load("api/categories.json")
        cat_date = cats["fetched_at"][:10]
        for pid in cats["categories"]:
            page = ROOT / "products" / pid / "index.html"
            if page.is_file():
                self.assertIn(cat_date, page.read_text(encoding="utf8"),
                              "%s 页未披露品类数据日期 %s" % (pid, cat_date))

    def test_embed_fallback_has_no_hardcoded_price(self):
        page = read("embed/price-today.html")
        self.assertNotRegex(page, r'id="median">\d')
        self.assertNotRegex(page, r'id="meta">\d{4}-\d{2}-\d{2}')


if __name__ == "__main__":
    unittest.main()
