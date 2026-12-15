"""From the repository root: python -m unittest discover -s tests -p test_v5_analytics.py"""
from pathlib import Path
import unittest
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

import analytics


class AnalyticsInjection(unittest.TestCase):
    def test_no_provider_keeps_only_local_adapter(self):
        head = analytics.head_snippet({}, root="../../")
        self.assertIn('src="../../assets/v5-metrics.js"', head)
        self.assertNotIn("https://", head)
        self.assertEqual(analytics.CLICK_JS, "")

    def test_config_preserved_and_host_restricted(self):
        configured = analytics.load_config()["umami_website_id"] or "test"
        head = analytics.head_snippet({"umami_website_id": configured})
        self.assertIn('data-website-id="%s"' % configured, head)
        self.assertLess(head.index('v5-metrics.js'), head.index('cloud.umami.is/script.js'))
        self.assertIn('data-domains="shukaplanet.com,www.shukaplanet.com"', head)
        self.assertIn('data-exclude-search="true"', head)
        self.assertIn('data-exclude-hash="true"', head)
        self.assertIn('data-before-send="shukaBeforeSend"', head)

    def test_migrate_old_page_without_removing_application_code(self):
        ui = '<script>doSomething()</script>'
        legacy = """<head><script defer src="https://cloud.umami.is/script.js"
        data-website-id="old"></script></head><body><!-- shuka-analytics -->
        <script>
        (function(){
          document.addEventListener("click",function(){ send("order_click"); });
        })();
        </script>""" + ui + '</body>'
        cfg = {"cloudflare_beacon_token": "test", "umami_website_id": "new"}
        output = analytics.inject(legacy, cfg)
        self.assertEqual(analytics.inject(output, cfg), output)
        self.assertNotIn("order_click", output)
        self.assertNotIn('"old"', output)
        self.assertIn(ui, output)
        self.assertEqual(output.count("beacon.min.js"), 1)
        self.assertEqual(output.count("cloud.umami.is/script.js"), 1)
        self.assertEqual(output.count("assets/v5-metrics.js"), 1)
        self.assertIn('data-website-id="new"', output)
        self.assertNotIn('cloud.umami.is', analytics.inject(output, {}))

    def test_checked_in_pages_in_memory(self):
        root = Path(analytics.BASE)
        sitemap = ET.parse(root / "sitemap.xml")
        pages = [root / urlsplit(n.text).path.lstrip("/") / "index.html"
                 for n in sitemap.findall(".//{*}loc")]
        self.assertGreater(len(pages), 100)
        for path in pages:
            with self.subTest(page=path.relative_to(root)):
                original = path.read_text(encoding="utf-8")
                output = analytics.inject(original, {"umami_website_id": "test"})
                self.assertEqual(analytics.inject(output, {"umami_website_id": "test"}), output)
                self.assertEqual(output.count('cloud.umami.is/script.js'), 1)
                self.assertEqual(output.count('v5-metrics.js'), 1)
                self.assertNotIn('"order_click"', output)
                self.assertNotIn('"tg_click"', output)


if __name__ == "__main__":
    unittest.main()
