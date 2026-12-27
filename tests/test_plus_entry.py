import unittest
from report_page import plus_entry


class TestPlusEntry(unittest.TestCase):
    def test_delivery_and_warranty_are_independent(self):
        text = plus_entry([
            {"delivery": "本人账号直充", "warranty": "30天"},
            {"delivery": "本人账号直充", "warranty": "未注明"},
            {"delivery": "成品账号", "warranty": "30天"},
        ])
        self.assertIn("3 条报价中，2 条标为本人账号直充，其中 1 条", text)
        self.assertEqual(text.count("utm_source=github&"), 3)
        self.assertIn("自营", text)

    def test_no_data(self):
        self.assertIn("暂无报价", plus_entry([]))
