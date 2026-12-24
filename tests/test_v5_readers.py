"""Exercise the two daily add-on pages without changing the live site or search index."""
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import compare_sites_page as hub
import report_page as report
import v5_data


class ReaderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for module in (report, hub):
            change = patch.object(module, "BASE", self.root)
            change.start()
            self.addCleanup(change.stop)
        self.m = v5_data.load()
        self.day = self.m["asof"][:10]

    def test_routes_analytics_and_search_are_stable(self):
        home = self.root / "index.html"
        home.write_bytes(b"original homepage")
        search = self.root / "assets/search-v5.json"
        original = ["example", "/other/", "article", "description"]
        v5_data._write_json(search, [original])
        for _ in range(2):
            result = report.build_report(self.m["raw"], self.day)
            self.assertEqual(result, (report.SITE + "/reports/chatgpt-plus-price-report/", self.day, "daily", "0.9"))
            result = hub.build_hub(self.day)
            self.assertEqual(result, (hub.SITE + "/guide/ai-price-sites/", self.day, "weekly", "0.8"))
        self.assertEqual(home.read_bytes(), b"original homepage")
        entries = v5_data.read(search)
        self.assertIn(original, entries)
        for path, kind in ((report.PATH, "Dataset"), (hub.PATH, "FAQPage")):
            self.assertEqual(sum(e[1] == "/" + path for e in entries), 1)
            text = (self.root / path / "index.html").read_text(encoding="utf-8")
            self.assertEqual(text.count('data-website-id='), 1)
            self.assertEqual(text.count('class="trail"'), 1)
            self.assertNotIn("<style>", text)
            self.assertIn("利益披露", text)
            self.assertIn('class="toc"', text)
            graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', text)[1])
            expected_types = ["Dataset", "Article", "FAQPage", "BreadcrumbList"] if kind == "Dataset" else [kind, "BreadcrumbList"]
            self.assertEqual([node["@type"] for node in graph["@graph"]], expected_types)
            if kind == "FAQPage":
                for _, domain, *_ in hub.SITES:
                    self.assertIn(f'href="https://{domain}/"', text)
            else:
                self.assertIn(f'{len(self.m["quotes"])} 条严选报价', text)
                self.assertIn(f'{len(self.m["raw"]["items"])} 条初筛记录', text)
                self.assertIn("included=true", text)
                self.assertIn("direct=true", text)
                self.assertIn("核心结论速览", text)
                # Conversion: own CTA leads the conclusion (before the route
                # table) and repeats after the FAQ decision point.
                self.assertEqual(text.count("数卡星球自营 ChatGPT Plus"), 2)
                self.assertLess(text.index("数卡星球自营 ChatGPT Plus"),
                                text.index("<th>购买路线</th>"))
                self.assertGreater(text.rindex("数卡星球自营 ChatGPT Plus"),
                                   text.index("常见问题"))
                self.assertIn("ChatGPT Plus 国内怎么买更划算？", text)
                self.assertIn("ChatGPT Plus 月付还是年付划算？", text)
        md = (self.root / "reports/chatgpt-plus-price-report.md").read_text(encoding="utf-8")
        self.assertIn(f'{len(self.m["quotes"])} 条严选报价', md)
        self.assertEqual(report._stats(self.m["quotes"])["direct"], self.m["summary"])

    def test_ranges_do_not_mix_groups(self):
        rows = [dict(price=80, direct=False, shop="one"), dict(price=100, direct=False, shop="two"),
                dict(price=160, direct=True, shop="one")]
        s = report._stats(rows)
        self.assertEqual(s["bare"], dict(min=80, max=100, median=90, count=2))
        self.assertEqual(s["shops"], 2)
        self.assertEqual(report._quartiles(rows[:2]), "¥85–¥95")
        self.assertEqual(report._quartiles(rows[2:]), "¥160")
        self.assertEqual(report._quartiles([]), "—")

    def test_empty_and_no_direct_quotes(self):
        for quotes in ([], [q for q in self.m["quotes"] if not q["direct"]]):
            model = {**self.m, "quotes": quotes, "summary": v5_data.summarize([])}
            with patch.object(v5_data, "load", return_value=model):
                report.build_report(model["raw"], self.day)
            text = (self.root / report.PATH / "index.html").read_text(encoding="utf-8")
            self.assertNotIn("¥None", text)
            self.assertIn("本期没有符合" if quotes else "本期暂无符合", text)


if __name__ == "__main__":
    unittest.main()
