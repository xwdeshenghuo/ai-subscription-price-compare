import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import price_index_feed


class PriceIndexFeedTest(unittest.TestCase):
    def test_feed_valid_disclosure_and_latest_date(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "price-index.xml")
            price_index_feed.build(out_path=out)
            raw = open(out, encoding="utf8").read()
        root = ET.fromstring(raw)
        self.assertEqual(root.tag, "rss")
        channel = root.find("channel")
        items = channel.findall("item")
        self.assertGreaterEqual(len(items), 1)
        guids = [g.text for g in channel.iter("guid")]
        self.assertEqual(len(guids), len(set(guids)))
        desc = channel.findtext("description")
        for needle in ("¥128", "粘贴登录凭证", "质保30天",
                       "按剩余天数退/补", "封号不保", "介意交凭证的请勿下单"):
            self.assertIn(needle, desc)
        for forbidden in ("只需邮箱", "不用Session", "不用 Session"):
            self.assertNotIn(forbidden, raw)
        daily = price_index_feed.read_csv(
            os.path.join(price_index_feed.DATASET_DIR, "daily-medians.csv"))
        self.assertIn("数据更新至 " + daily[-1]["date"], desc)
        self.assertIn("https://shukaplanet.com/price-index.xml", raw)

    def test_autodiscovery_in_shell_and_index_page(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel in ("v5_site.py", "guide/price-index/index.html"):
            text = open(os.path.join(root, rel), encoding="utf8").read()
            self.assertIn('rel="alternate" type="application/rss+xml"', text, rel)
            self.assertIn("https://shukaplanet.com/price-index.xml", text, rel)


if __name__ == "__main__":
    unittest.main()
