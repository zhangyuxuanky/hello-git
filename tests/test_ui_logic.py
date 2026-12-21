"""界面层的纯逻辑测试（不创建窗口，可在无显示环境运行）。

覆盖 Issue #4 的回归点：反算校验是否通过应读取 verify_ok 字段，
而不是靠界面文案里有没有“通过”等关键词来猜。
运行：python -m unittest discover -s tests -v
"""

import unittest
from types import SimpleNamespace

from core.converter import convert
from ui.app import ConverterApp, verify_is_ok


class TestVerifyIsOk(unittest.TestCase):
    """Issue #4：同进制转换的校验应显示为通过。"""

    def test_same_base_is_ok(self):
        result = convert("1", 2, 2)
        self.assertTrue(result.ok)
        self.assertIn("同进制", result.verify_text)
        self.assertTrue(verify_is_ok(result))

    def test_normal_convert_is_ok(self):
        self.assertTrue(verify_is_ok(convert("101101", 2, 10)))
        self.assertTrue(verify_is_ok(convert("2.5", 10, 2)))

    def test_failed_verify_is_not_ok(self):
        fake = SimpleNamespace(
            verify_text="校验失败，请检查输入：反算得到 0，原值为 1",
            verify_ok=False,
        )
        self.assertFalse(verify_is_ok(fake))

    def test_legacy_result_without_flag(self):
        """没有 verify_ok 字段的旧版 core / 演示适配器退回到关键词判断。"""
        legacy_ok = SimpleNamespace(verify_text="同进制无需反算，结果保持为 1。")
        legacy_fail = SimpleNamespace(
            verify_text="校验失败，请检查输入：反算得到 0，原值为 1")
        self.assertTrue(verify_is_ok(legacy_ok))
        self.assertFalse(verify_is_ok(legacy_fail))


class TestBaseParsing(unittest.TestCase):
    """下拉框文字解析为进制整数。"""

    def test_base_of_label(self):
        self.assertEqual(ConverterApp._base_of("2（二进制）"), 2)
        self.assertEqual(ConverterApp._base_of("8（八进制）"), 8)
        self.assertEqual(ConverterApp._base_of("16（十六进制）"), 16)


if __name__ == "__main__":
    unittest.main()