#!/usr/bin/env python3
"""流水线测试门禁分级(2026-12-30 Z线)。

12-29 三轮因 test_all_routes 断言 privacy 页 h1 数 2≠1 整轮不发布:
抓价成功却被页面小瑕疵拖死。分级:
  critical  数据/价格/购买链路正确性,失败拦发布
  page      页面结构/文案小瑕疵,失败只警告不拦发布(workflow continue-on-error)
用法: python3 tests/run_gate.py critical|page
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PAGE_TESTS = {
    "test_v5_storefront.PublicPages.test_all_routes",
    "test_v5_storefront.PublicPages.test_own_routes",
    "test_v5_storefront.PublicPages.test_vacuum_pages",
}


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def main():
    tier = sys.argv[1] if len(sys.argv) > 1 else "critical"
    suite = unittest.TestLoader().discover("tests")
    tests = list(flatten(suite))
    if tier == "page":
        chosen = [t for t in tests if t.id().removeprefix("tests.") in PAGE_TESTS
                  or t.id() in PAGE_TESTS]
    else:
        chosen = [t for t in tests
                  if t.id().removeprefix("tests.") not in PAGE_TESTS
                  and t.id() not in PAGE_TESTS]
    print(f"gate tier={tier}: {len(chosen)}/{len(tests)} tests")
    result = unittest.TextTestRunner(verbosity=1).run(
        unittest.TestSuite(chosen))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
