import unittest
from datetime import datetime, timedelta, timezone

import fetch_independent as fi

CST = timezone(timedelta(hours=8))


def merchants(n, prefix="ctx"):
    return [{"name": f"s{i}", "url": f"https://s{i}.example/",
             "offers": {"plus": [{"price_cny": 120 + i,
                                  "context": f"{prefix}{i}"}]}}
            for i in range(n)]


class IndependentGuard(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 28, 15, 0, tzinfo=CST)
        self.old = {"generated_at": "2026-12-28 00:25",
                    "merchants": merchants(10)}

    def test_plus_count_dedupes_mirror(self):
        ms = merchants(3)
        ms[1]["offers"]["plus"][0]["context"] = "ctx0"
        self.assertEqual(fi.plus_count(ms), 2)

    def test_collapsed_round_keeps_fresh_old(self):
        self.assertTrue(fi.should_keep_old(3, self.old, self.now))

    def test_healthy_round_replaces(self):
        self.assertFalse(fi.should_keep_old(9, self.old, self.now))

    def test_expired_old_not_kept(self):
        old = {"generated_at": "2026-12-25 00:25",
               "merchants": merchants(10)}
        self.assertFalse(fi.should_keep_old(3, old, self.now))

    def test_no_old_snapshot(self):
        self.assertFalse(fi.should_keep_old(0, None, self.now))


if __name__ == "__main__":
    unittest.main()
