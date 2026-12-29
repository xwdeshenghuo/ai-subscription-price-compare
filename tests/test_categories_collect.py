"""多品类采集隔离回归(2026-12-30 Z线)。

根因:category-history.json 落盘为 {pid: [entry]},合并代码按 dict 写,
2026-12-26 建文件后每轮 TypeError,五品类冻结 4 天。
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import fetch_prices as fp


def _entry(pid, date, count=5):
    return {"id": pid, "name": pid, "source": "CardNav",
            "fetched_at": f"{date}T10:00:00+08:00", "count": count,
            "shops": 3, "all": {"median": 100.0},
            "direct": {"count": 2, "median": 110.0},
            "bare": {"count": 3, "median": 90.0}}


class MergeHistory(unittest.TestCase):
    def test_merge_into_existing_list_format(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base / "data").mkdir()
            (base / "data/category-history.json").write_text(json.dumps(
                {"version": 1, "categories": {
                    "claude-pro": [fp._category_history_entry(
                        _entry("claude-pro", "2026-12-26"))]}}),
                encoding="utf-8")
            out = fp._merge_category_history(
                base, {"claude-pro": _entry("claude-pro", "2026-12-30")})
            days = out["categories"]["claude-pro"]
            self.assertEqual([d["date"] for d in days],
                             ["2026-12-26", "2026-12-30"])


class CategoryIsolation(unittest.TestCase):
    def test_one_category_failure_keeps_prior_and_others_update(self):
        prior = {pid: _entry(pid, "2026-12-26")
                 for pid, *_ in fp.EXTRA_CATEGORIES}
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base / "data").mkdir()
            (base / "data/multi-category-prices.json").write_text(
                json.dumps({"categories": prior}), encoding="utf-8")

            def fake_one(pid, slug, name, floor, now, holder):
                if pid == "cursor-pro":
                    raise ValueError("过滤后无可用报价")
                return _entry(pid, now[:10])

            with mock.patch.object(fp, "_collect_one_category", fake_one), \
                 mock.patch.object(fp, "Path", wraps=Path) as _p, \
                 mock.patch.object(fp.time, "sleep", lambda *_: None):
                # collect_categories 以 __file__ 目录为 base;临时改指向 td
                orig = fp.__file__
                try:
                    fp.__file__ = str(base / "fetch_prices.py")
                    payload = fp.collect_categories(
                        out_path=str(base / "data/multi-category-prices.json"))
                finally:
                    fp.__file__ = orig
            cats = payload["categories"]
            self.assertEqual(cats["cursor-pro"]["fetched_at"][:10],
                             "2026-12-26")  # 失败品类保留旧数据如实披露
            self.assertNotEqual(cats["claude-pro"]["fetched_at"][:10],
                                "2026-12-26")  # 其余品类照常更新


if __name__ == "__main__":
    unittest.main()
