import unittest

import independent_layers as il


class ClassifyContext(unittest.TestCase):
    def test_direct_and_warranty(self):
        layer, d, w = il.classify_context(
            "Plus ¥129", "不要密码·充你自己的号 30 天质保·掉会员补整月 Plus ¥129")
        self.assertEqual(layer, il.LAYER_DIRECT_WARRANTY)
        self.assertTrue(d and w)

    def test_bare_warranty_nav_is_not_commitment(self):
        # 导航栏「质保规则」不是质保承诺
        layer, d, w = il.classify_context(
            "Plus ¥139", "价格 开通流程 质保规则 订单查询 充到你自己的账号 Plus ¥139")
        self.assertEqual(layer, il.LAYER_UNKNOWN)
        self.assertTrue(d)
        self.assertFalse(w)

    def test_warranty_negation_scope(self):
        # 封号不在质保范围 ≠ 无质保；质保30天仍算承诺
        layer, _, w = il.classify_context(
            "Plus ¥149", "适用账号：没有任何套餐的免费账号 质保 30 天："
            "中途掉订阅按剩余天数退款 封号、停用不在质保范围 Plus ¥149")
        self.assertEqual(layer, il.LAYER_DIRECT_WARRANTY)
        self.assertTrue(w)

    def test_no_warranty_wording(self):
        layer, _, w = il.classify_context(
            "Plus ¥120", "本人账号直充 无质保 Plus ¥120")
        self.assertEqual(layer, il.LAYER_UNKNOWN)
        self.assertFalse(w)

    def test_finished_only_from_narrow(self):
        # 宽窗口提到同站其他 SKU 成品号不误判；窄窗口明示才算
        layer, _, _ = il.classify_context(
            "Plus ¥168 官方直充 30天质保", "ChatGPT成品号 Claude成品号 Plus ¥168 官方直充 30天质保")
        self.assertEqual(layer, il.LAYER_DIRECT_WARRANTY)
        layer, _, _ = il.classify_context("Plus成品号 ¥88", "Plus成品号 ¥88")
        self.assertEqual(layer, il.LAYER_FINISHED)

    def test_daichong_alone_is_not_direct_evidence(self):
        layer, d, _ = il.classify_context("Plus代充 ¥149 30天质保", "Plus代充 ¥149起，30天质保")
        self.assertEqual(layer, il.LAYER_UNKNOWN)
        self.assertFalse(d)


class LayeredStats(unittest.TestCase):
    def test_join_and_unknown_breakdown(self):
        pool = [
            {"shop": "A", "price": 128.0, "source": "independent"},
            {"shop": "B", "price": 139.0, "source": "independent"},
            {"shop": "C", "price": 179.0, "source": "independent"},
            {"shop": "D", "price": 60.0, "source": "cardnav"},
        ]
        snap = {"generated_at": "2026-12-30 02:07", "merchants": [
            {"name": "A", "offers": {"plus": [
                {"price_cny": 128.0, "context": "Plus ¥128",
                 "context_wide": "直充本人账号 订阅期质保 Plus ¥128"}]}},
            {"name": "B", "offers": {"plus": [
                {"price_cny": 139.0, "context": "Plus ¥139",
                 "context_wide": "充到你自己的账号 Plus ¥139"}]}},
        ]}
        st = il.layered_stats(pool, snap)
        self.assertEqual(st["total"], 3)
        self.assertEqual(st["layers"][il.LAYER_DIRECT_WARRANTY]["median"], 128.0)
        self.assertEqual(st["layers"][il.LAYER_FINISHED], None)
        self.assertEqual(st["layers"][il.LAYER_UNKNOWN]["count"], 2)
        self.assertEqual(st["unknown_direct_only"], 1)
        self.assertEqual(st["no_context"], 1)  # C 连不上原文计入未知不丢弃


if __name__ == "__main__":
    unittest.main()
