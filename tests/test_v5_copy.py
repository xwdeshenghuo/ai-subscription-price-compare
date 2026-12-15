"""Check legacy bodies entirely in memory; never build into the repository."""
from html import escape
import importlib
import re
import unittest

import extras_pages
import v5_copy as copy
import v5_data


def samples():
    model = v5_data.load()
    stats = extras_pages._stats(model["quotes"], None, None)
    rendered = {}

    def page(route, title, desc, body, root):
        rendered[route] = (title, desc, body)

    for batch in (4, 5, *range(7, 19)):
        make = getattr(importlib.import_module(f"extras_batch{batch}"), f"build_batch{batch}")
        make(page, lambda *args: None, stats, model["quotes"], model["asof"][:10],
             escape, [("error", "description")], "")
    return model, rendered


class LegacyCopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.pages = samples()
        # Non-production values distinguish model-bound data from literals.
        values = {"chatgpt-plus": 123.45, "youtube-premium": 86.78, "gemini-pro": 100.11}
        for row in cls.model["products"] + cls.model["own"]:
            if row["id"] in values:
                row["price"] = values[row["id"]]

    def body(self, route):
        return copy.clean(route, self.pages[route][2], self.model)

    def test_no_promotions_or_unbound_slots(self):
        self.assertGreater(len(self.pages), 65)
        for path, (_, desc, raw) in self.pages.items():
            with self.subTest(path=path):
                result = copy.clean(path, raw, self.model)
                self.assertFalse(re.search(r"16688\.com\.cn/(goods|shop)/|data-price-field|data-catalog|售价定行业", result))
                self.assertNotIn("站长自营：Plus", result)
                self.assertNotIn("自营30天", result)
                self.assertNotIn("¥146", copy.summary(path, desc, self.model))
                self.assertEqual(result.count("<script>"), raw.count("<script>"))
                self.assertEqual(result.count("<input"), raw.count("<input"))
                self.assertEqual(result, copy.clean(path, result, self.model))

    def test_calculators_bind_only_the_designated_price_fields(self):
        total = self.body("tools/yearly-total/")
        self.assertIn('value="123.45"', total)
        self.assertIn('value="86.78"', total)
        self.assertIn("s*12", total)
        uses = self.body("tools/cost-per-use/")
        self.assertIn('value="123.45"', uses)
        self.assertIn('value="20"', uses)
        self.assertIn("(m/n).toFixed(2)", uses)
        two = self.body("tools/price-change/")
        self.assertIn("pct=d/o*100", two)
        self.assertEqual(two.count('value=""'), 2)
        subscription = self.body("tools/subscription-list/")
        self.assertIn("ChatGPT Plus,123.45,", subscription)
        self.assertIn("YouTube Premium,86.78,", subscription)

    def test_catalog_price_and_coverage_stay_separate(self):
        gemini = self.body("en/gemini-price/")
        self.assertIn("¥100.11", gemini)
        youtube = self.body("en/youtube-premium-check/")
        self.assertIn("¥86.78", youtube)
        self.assertNotIn("30-day", youtube)
        self.assertIn("/products/claude-pro/", self.body("guide/claude-pro-check/"))

    def test_post_keeps_editorial_prices_and_scripts(self):
        article = '<p>历史对照 ¥122</p><script>const month=122, rate=0.85;</script>'
        self.assertEqual(article, copy.clean("/posts/test/", article, self.model))
        old = article + "<p>更多实时报价见本站比价页：https://shukaplanet.com/</p>"
        self.assertEqual(article, copy.clean("https://shukaplanet.com/posts/test/", old, self.model))

    def test_ledger_csv_uses_javascript_line_escapes(self):
        body = self.body("tools/subscription-ledger/")
        self.assertIn(r"\nChatGPT Plus,,,,,,,示例行可删\n", body)
        self.assertNotIn("备注\nChatGPT", body)

    def test_platform_and_empty_market(self):
        raw = '<tr><td><a href="/products/gemini-pro/">Gemini</a></td><td>old</td><td>¥146</td></tr>'
        final = copy.clean("/platforms/gemini/", raw, self.model)
        self.assertIn("¥100.11", final)
        self.assertNotIn("¥146", final)
        missing = {**self.model, "summary": {"count": 0}}
        body = copy.clean("/tools/currency-converter/", self.pages["tools/currency-converter/"][2].replace(
            f"var MED={self.model['summary']['median']};", "var MED=None;"), missing)
        self.assertNotIn("var MED=None;", body)
        self.assertIn("a*f*(1+t/100)", body)
        self.assertIn("cur.addEventListener", body)


if __name__ == "__main__":
    unittest.main()
