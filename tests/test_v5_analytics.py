"""From the repository root: python -m unittest discover -s tests -p test_v5_analytics.py"""
from pathlib import Path
import re
import unittest
import json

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

    def test_build_static_strip_then_inject_is_idempotent(self):
        # build_static's hand-written-page pass strips the v5-metrics/market
        # scripts before inject() and re-adds market-v5 before </body>.
        # That used to leave one extra empty marker pair per build.
        cfg = {"umami_website_id": "test"}
        page = analytics.inject(
            "<html><head><title>t</title></head><body>x</body></html>", cfg)
        seen = []
        for _ in range(3):
            page = re.sub(
                r'<script defer src="/assets/(?:v5-metrics|market-v5)\.js"></script>',
                "", page)
            page = analytics.inject(page, cfg)
            if 'src="/assets/market-v5.js"' not in page:
                page = page.replace(
                    "</body>",
                    '<script defer src="/assets/market-v5.js"></script></body>', 1)
            seen.append(page)
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[1], seen[2])
        self.assertEqual(page.count(analytics.MARKER), 1)
        self.assertEqual(page.count(analytics.END), 1)
        self.assertEqual(page.count("v5-metrics.js"), 1)
        self.assertEqual(page.count("market-v5.js"), 1)

    def test_empty_marker_pairs_from_old_builds_are_cleaned(self):
        cfg = {"umami_website_id": "test"}
        empty = "  %s\n  \n  \n  %s\n" % (analytics.MARKER, analytics.END)
        page = ("<html><head><title>t</title>\n" + empty + empty
                + "</head><body>x</body></html>")
        output = analytics.inject(page, cfg)
        self.assertEqual(output.count(analytics.MARKER), 1)
        self.assertEqual(output.count(analytics.END), 1)
        self.assertEqual(analytics.inject(output, cfg), output)

    def test_checked_in_pages_in_memory(self):
        root = Path(analytics.BASE)
        index = json.loads((root / "assets/search-v5.json").read_text(encoding="utf-8"))
        pages = [root / row[1].lstrip("/") / "index.html" for row in index]
        self.assertGreater(len(pages), 100)
        for path in pages:
            with self.subTest(page=path.relative_to(root)):
                original = path.read_text(encoding="utf-8")
                # Committed pages must not accumulate empty marker pairs.
                self.assertEqual(original.count(analytics.MARKER), 1)
                self.assertEqual(original.count(analytics.END), 1)
                output = analytics.inject(original, {"umami_website_id": "test"})
                self.assertEqual(analytics.inject(output, {"umami_website_id": "test"}), output)
                self.assertEqual(output.count('cloud.umami.is/script.js'), 1)
                self.assertEqual(output.count('v5-metrics.js'), 1)
                self.assertNotIn('"order_click"', output)
                self.assertNotIn('"tg_click"', output)


if __name__ == "__main__":
    unittest.main()
