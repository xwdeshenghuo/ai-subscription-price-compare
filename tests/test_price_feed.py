import os
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from price_feed import _change_items, collect_items, render_page, render_rss


class PriceFeedTest(unittest.TestCase):
    def test_only_real_changes(self):
        rows = [
            {"date": "2026-12-28", "median": 123.0, "count": 11,
             "min": 107, "max": 155},
            {"date": "2026-12-29", "median": 123.0, "count": 12,
             "min": 105, "max": 155},
            {"date": "2026-12-30", "median": 124.9, "count": 9,
             "min": 107, "max": 150},
        ]
        items = _change_items(rows, "chatgpt-plus", "ChatGPT Plus",
                              "https://shukaplanet.com/guide/price-history/")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["prev_median"], 123.0)
        self.assertEqual(items[0]["median"], 124.9)
        self.assertIn("上一采集日", items[0]["description"])

    def test_rss_valid_xml_and_page_no_email_form(self):
        items = collect_items()
        root = ET.fromstring(render_rss(items))
        self.assertEqual(root.tag, "rss")
        guids = [g.text for g in root.iter("guid")]
        self.assertEqual(len(guids), len(set(guids)))
        page = render_page(items)
        self.assertEqual(page.count("<h1>"), 1)
        self.assertIn("https://shukaplanet.com/price-changes.xml", page)
        self.assertNotIn('type="email"', page)


if __name__ == "__main__":
    unittest.main()
