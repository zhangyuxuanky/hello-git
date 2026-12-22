"""core.converter 单元测试。

覆盖需求文档第 4.2 节全部 15 个用例，并补充小数、负数、步骤生成与校验文案断言。
运行：python -m unittest discover -s tests -v
"""

import unittest

from core.converter import ConversionResult, Step, convert, validate_input


class TestDesignDocCases(unittest.TestCase):
    """需求文档 T01–T15。"""

    def assert_ok(self, source, src_base, dst_base, expected_text, expected_decimal=None):
        result = convert(source, src_base, dst_base)
        self.assertTrue(result.ok, f"{source}({src_base}) -> {dst_base} 失败: {result.message}")
        self.assertEqual(result.result_text, expected_text)
        if expected_decimal is not None:
            self.assertEqual(result.decimal_value, expected_decimal)
        return result

    def test_t01_binary_to_decimal(self):
        self.assert_ok("101101", 2, 10, "45", 45)

    def test_t02_decimal_to_binary(self):
        self.assert_ok("45", 10, 2, "101101")

    def test_t03_decimal_to_hex(self):
        self.assert_ok("255", 10, 16, "FF")

    def test_t04_hex_to_decimal(self):
        self.assert_ok("FF", 16, 10, "255", 255)

    def test_t05_octal_to_decimal(self):
        self.assert_ok("777", 8, 10, "511", 511)

    def test_t06_zero(self):
        self.assert_ok("0", 10, 2, "0", 0)

    def test_t07_leading_zeros(self):
        self.assert_ok("000101", 2, 10, "5", 5)

    def test_t08_negative(self):
        self.assert_ok("-1011", 2, 10, "-11", -11)

    def test_t09_uppercase_36(self):
        self.assert_ok("ZZ", 36, 10, "1295", 1295)

    def test_t10_lowercase_36(self):
        self.assert_ok("zz", 36, 10, "1295", 1295)

    def test_t11_illegal_digit(self):
        result = convert("102", 2, 10)
        self.assertFalse(result.ok)
        self.assertIn("'2'", result.message)
        self.assertIn("合法的 2 进制", result.message)

    def test_t12_empty_input(self):
        result = convert("", 10, 2)
        self.assertFalse(result.ok)
        self.assertEqual(result.message, "请输入要转换的数值")

    def test_t13_invalid_source_base(self):
        result = convert("10", 1, 2)
        self.assertFalse(result.ok)
        self.assertEqual(result.message, "进制必须在 2–36 之间")

    def test_t14_invalid_target_base(self):
        result = convert("10", 10, 37)
        self.assertFalse(result.ok)
        self.assertEqual(result.message, "进制必须在 2–36 之间")

    def test_t15_same_base(self):
        self.assert_ok("1", 2, 2, "1", 1)


class TestFractionAndNegative(unittest.TestCase):
    """小数与负数的乘基取整、按权展开。"""

    def test_hex_fraction_to_decimal(self):
        result = convert("1A.8", 16, 10)
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.result_text, "26.5")
        self.assertEqual(result.decimal_value, 26.5)

    def test_decimal_fraction_to_hex(self):
        self.assertEqual(convert("26.5", 10, 16).result_text, "1A.8")

    def test_decimal_fraction_to_binary(self):
        self.assertEqual(convert("2.5", 10, 2).result_text, "10.1")

    def test_terminating_binary_fraction(self):
        self.assertEqual(convert("0.625", 10, 2).result_text, "0.101")

    def test_negative_fraction(self):
        result = convert("-101.1", 2, 10)
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.result_text, "-5.5")

    def test_fraction_step_exists(self):
        result = convert("2.5", 10, 2)
        self.assertTrue(any("乘基取整" in step.title for step in result.steps))


class TestValidation(unittest.TestCase):
    """输入校验细节。"""

    def test_trim_whitespace(self):
        cleaned, error = validate_input("  1011  ", 2)
        self.assertEqual(error, "")
        self.assertEqual(cleaned, "1011")

    def test_sign_in_middle(self):
        _, error = validate_input("1-01", 2)
        self.assertEqual(error, "符号只能出现在最前面")

    def test_two_dots(self):
        _, error = validate_input("1.2.3", 10)
        self.assertEqual(error, "小数点只能出现一次")

    def test_only_dot(self):
        _, error = validate_input(".", 10)
        self.assertEqual(error, "请输入要转换的数值")

    def test_too_long(self):
        _, error = validate_input("1" * 65, 2)
        self.assertIn("64 位以内", error)

    def test_illegal_char_position(self):
        result = convert("1G", 16, 10)
        self.assertFalse(result.ok)
        self.assertIn("第 2 个字符", result.message)


class TestStepsAndContract(unittest.TestCase):
    """与前端对接的数据结构契约。"""

    def test_result_dataclass_fields(self):
        result = convert("45", 10, 2)
        self.assertIsInstance(result, ConversionResult)
        for field in ("ok", "message", "method", "source_text", "source_base",
                      "target_base", "decimal_value", "result_text", "steps", "verify_text"):
            self.assertTrue(hasattr(result, field), field)

    def test_steps_are_sequential_and_complete(self):
        for source, src, dst in (("101101", 2, 10), ("45", 10, 2), ("1A", 16, 8)):
            result = convert(source, src, dst)
            self.assertTrue(result.steps)
            self.assertEqual([s.index for s in result.steps], list(range(1, len(result.steps) + 1)))
            for step in result.steps:
                self.assertIsInstance(step, Step)
                self.assertTrue(step.title and step.expression and step.explanation)

    def test_method_labels(self):
        self.assertEqual(convert("1011", 2, 10).method, "按权展开")
        self.assertEqual(convert("11", 10, 2).method, "除基取余")
        self.assertEqual(convert("1A", 16, 8).method, "先转十进制再转目标进制")

    def test_verify_text(self):
        for source, src, dst in (("101101", 2, 10), ("45", 10, 2), ("1A", 16, 8), ("2.5", 10, 2)):
            result = convert(source, src, dst)
            self.assertIn("反算校验通过", result.verify_text)

    def test_failed_result_has_empty_steps(self):
        result = convert("102", 2, 10)
        self.assertFalse(result.ok)
        self.assertEqual(result.steps, [])
        self.assertEqual(result.result_text, "")

    def test_verify_ok_flag(self):
        """Issue #4 回归：同进制与普通转换的 verify_ok 都应为 True。"""
        for source, src, dst in (("1", 2, 2), ("101101", 2, 10),
                                 ("45", 10, 2), ("2.5", 10, 2), ("1A", 16, 8)):
            result = convert(source, src, dst)
            self.assertTrue(result.ok, result.message)
            self.assertTrue(result.verify_ok, result.verify_text)
        result = convert("1", 2, 2)
        self.assertIn("同进制", result.verify_text)
        self.assertFalse(convert("102", 2, 10).verify_ok)


if __name__ == "__main__":
    unittest.main()
