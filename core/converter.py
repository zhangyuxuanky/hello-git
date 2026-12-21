"""进制转换核心模块。

设计原则：本模块不依赖 tkinter，只处理数据，可独立做单元测试。
对外主入口是 :func:`convert`，返回 :class:`ConversionResult`，
其中既包含最终结果，也包含可供界面逐步播放的 :class:`Step` 列表。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import List, Union

MIN_BASE = 2
MAX_BASE = 36
MAX_INPUT_LENGTH = 64
MAX_FRAC_DIGITS = 16

_DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_CHAR_TO_VALUE = {ch: i for i, ch in enumerate(_DIGITS)} | {
    ch: i for i, ch in enumerate(_DIGITS.lower())
}
VALUE_TO_CHAR = {i: ch for i, ch in enumerate(_DIGITS)}


@dataclass
class Step:
    """一个可展示的转换步骤。"""

    index: int          # 步骤序号，从 1 开始
    title: str          # 步骤标题，如 "第 1 次除法"
    expression: str     # 算式，如 "45 ÷ 2 = 22 …… 1"
    explanation: str    # 中文解释，展示在右侧说明区


@dataclass
class ConversionResult:
    """一次完整转换的结果。"""

    ok: bool
    message: str
    method: str
    source_text: str
    source_base: int
    target_base: int
    decimal_value: Union[int, float]
    result_text: str
    steps: List[Step] = field(default_factory=list)
    verify_text: str = ""
    # 反算校验是否通过（界面据此显示绿色 ✓ 或红色 ✗，不再靠文案关键词猜测）
    verify_ok: bool = False


def _failed(message: str, source_text: str, source_base: int, target_base: int) -> ConversionResult:
    """构造一个失败结果，统一字段格式，便于界面只处理一种对象。"""
    return ConversionResult(
        ok=False, message=message, method="", source_text=source_text,
        source_base=source_base, target_base=target_base,
        decimal_value=0, result_text="", steps=[], verify_text="",
    )


def _check_base(base: int, label: str) -> str:
    """检查进制是否在 2–36 之间，返回空串表示合法。"""
    if not isinstance(base, int) or isinstance(base, bool):
        return f"{label}必须是整数"
    if base < MIN_BASE or base > MAX_BASE:
        return "进制必须在 2–36 之间"
    return ""


def validate_input(text: str, base: int) -> tuple[str, str]:
    """校验并规范化输入字符串。

    依次检查空值、长度、符号位置、小数点数量与非法字符，
    返回 ``(规范化字符串, 错误信息)``；成功时错误信息为空串。
    非法字符会报告其在（去除首尾空格后的）字符串中的 1 基位置。
    """
    if text is None:
        return "", "请输入要转换的数值"
    cleaned = text.strip()
    if not cleaned:
        return "", "请输入要转换的数值"
    if len(cleaned) > MAX_INPUT_LENGTH:
        return "", f"输入过长，请控制在 {MAX_INPUT_LENGTH} 位以内"

    body = cleaned[1:] if cleaned[0] in "+-" else cleaned
    if not body:
        return "", "请输入要转换的数值"

    signs = [i for i, ch in enumerate(cleaned) if ch in "+-" and i != 0]
    if signs:
        return "", "符号只能出现在最前面"

    if body.count(".") > 1:
        return "", "小数点只能出现一次"
    if body == ".":
        return "", "请输入要转换的数值"
    if body.startswith(".") or body.endswith("."):
        # 允许 .5 与 5. 两种宽松写法，交给后续解析处理
        pass

    for i, ch in enumerate(cleaned, start=1):
        if ch in "+-" and i == 1:
            continue
        if ch == ".":
            continue
        value = _CHAR_TO_VALUE.get(ch)
        if value is None or value >= base:
            return "", f"第 {i} 个字符 '{ch}' 不是合法的 {base} 进制数字"

    return cleaned, ""


def _parse_to_fraction(text: str, base: int) -> Fraction:
    """把合法数字串解析为精确分数（按权相加），不依赖浮点误差。"""
    negative = text[0] == "-"
    body = text[1:] if text[0] in "+-" else text
    int_part, _, frac_part = body.partition(".")

    total = Fraction(0)
    for ch in int_part:
        if ch:
            total = total * base + _CHAR_TO_VALUE[ch]
    for i, ch in enumerate(frac_part, start=1):
        if ch:
            total += Fraction(_CHAR_TO_VALUE[ch], base ** i)
    return -total if negative else total


def _steps_expand(text: str, base: int, prefix: str = "") -> List[Step]:
    """生成“按权展开”的可展示步骤，每位一条，最后追加求和步骤。"""
    negative = text[0] == "-"
    body = text[1:] if text[0] in "+-" else text
    int_part, _, frac_part = body.partition(".")

    steps: List[Step] = []
    terms: List[Fraction] = []

    for i, ch in enumerate(int_part):
        if not ch:
            continue
        power = len(int_part) - 1 - i
        digit = _CHAR_TO_VALUE[ch]
        weight = Fraction(base ** power) if power >= 0 else Fraction(1, base ** (-power))
        product = digit * weight
        terms.append(product)
        steps.append(Step(
            0,
            f"{prefix}整数第 {i + 1} 位",
            f"{ch} × {base}^{power} = {_fmt(product)}",
            f"从右往左第 {power + 1} 位，位权是 {base}^{power} = {_fmt(weight)}，"
            f"该位数字 {digit} 乘以位权得到 {_fmt(product)}。",
        ))

    for i, ch in enumerate(frac_part, start=1):
        if not ch:
            continue
        digit = _CHAR_TO_VALUE[ch]
        weight = Fraction(1, base ** i)
        product = digit * weight
        terms.append(product)
        steps.append(Step(
            0,
            f"{prefix}小数第 {i} 位",
            f"{ch} × 1/{base}^{i} = {_fmt(product)}",
            f"小数点后第 {i} 位，位权是 1/{base}^{i} = {_fmt(weight)}，"
            f"该位数字 {digit} 乘以位权得到 {_fmt(product)}。",
        ))

    total = sum(terms, Fraction(0))
    if negative:
        total = -total
    expression = " + ".join(_fmt(t) for t in terms) if terms else "0"
    steps.append(Step(
        0,
        f"{prefix}求和得到十进制值",
        (f"-({expression}) = {_fmt(total)}" if negative else f"{expression} = {_fmt(total)}"),
        "把各位乘积相加；输入为负数时，最终结果为相反数。",
    ))
    return steps


def _fmt(value: Fraction) -> str:
    """把 Fraction 格式化为简洁字符串：整数不带小数点，小数去掉末尾 0。"""
    if value.denominator == 1:
        return str(value.numerator)
    result = format(float(value), ".12g")
    return result


def _steps_divide(numerator: int, base: int, prefix: str = "") -> tuple[str, List[Step]]:
    """整数部分除基取余，返回（结果数字串，步骤列表）。"""
    if numerator == 0:
        return "0", [Step(0, "零值直出", "0 → 0", "被除数为 0，无需除法，结果就是 0。")]
    steps: List[Step] = []
    digits_rev: List[str] = []
    current = numerator
    round_no = 1
    while current:
        quotient, remainder = divmod(current, base)
        steps.append(Step(
            index=0,
            title=f"{prefix}第 {round_no} 次除法",
            expression=f"{current} ÷ {base} = {quotient} …… {remainder}",
            explanation=f"商为 {quotient}，余数为 {remainder}；用商继续除以 {base}，直到商为 0。",
        ))
        digits_rev.append(VALUE_TO_CHAR[remainder])
        current = quotient
        round_no += 1
    result = "".join(reversed(digits_rev))
    steps.append(Step(
        index=0,
        title=f"{prefix}读取余数",
        expression=f"余数从下往上读：{result}",
        explanation="除基取余的余数要逆序排列（从最后一次余数读到第一次余数）。",
    ))
    return result, steps


def _to_base_fraction(frac: Fraction, base: int, max_digits: int = MAX_FRAC_DIGITS) -> tuple[str, List[Step]]:
    """小数部分乘基取整；达到精度上限时截断，返回（小数位串, 步骤列表）。"""
    if frac == 0:
        return "", []
    digits: List[str] = []
    steps: List[Step] = []
    current = frac
    for _ in range(max_digits):
        scaled = current * base
        digit = scaled.numerator // scaled.denominator
        digits.append(VALUE_TO_CHAR[digit])
        steps.append(
            Step(
                index=0,
                title="乘基取整",
                expression=f"{_fmt(current)} × {base} = {_fmt(scaled)}，取整数部分 {VALUE_TO_CHAR[digit]}",
                explanation=f"小数乘基后取整数部分 {VALUE_TO_CHAR[digit]} 作为结果下一位，剩余小数继续乘基。",
            )
        )
        current = scaled - digit
        if current == 0:
            break
    return "".join(digits), steps


def _renumber(steps: List[Step]) -> List[Step]:
    """重新编号，使步骤序号从 1 连续递增。"""
    for i, step in enumerate(steps, start=1):
        step.index = i
    return steps


def convert(source_text: str, source_base: int, target_base: int) -> ConversionResult:
    """执行一次完整进制转换。

    流程：校验输入 → 按权展开解析为精确十进制值 → 除基取余/乘基取整生成目标进制
    → 反算校验 → 组装步骤列表。

    参数：
        source_text: 源进制数字字符串，支持正负号、小数点、大小写字母。
        source_base: 源进制，2–36。
        target_base: 目标进制，2–36。

    返回：
        ConversionResult。失败时 ok=False 且 message 为可直接展示的中文提示。
    """
    for label, base in (("源进制", source_base), ("目标进制", target_base)):
        error = _check_base(base, label)
        if error:
            return _failed(error, source_text, source_base, target_base)

    cleaned, error = validate_input(source_text, source_base)
    if error:
        return _failed(error, source_text, source_base, target_base)

    value = _parse_to_fraction(cleaned, source_base)
    decimal_value: Union[int, float] = (
        value.numerator if value.denominator == 1 else float(value)
    )

    if source_base == target_base:
        result_text = cleaned.lstrip("+")
        return ConversionResult(
            ok=True, message="", method="同进制（无需转换）",
            source_text=cleaned, source_base=source_base, target_base=target_base,
            decimal_value=decimal_value, result_text=result_text,
            steps=[Step(1, "同进制直出", f"{cleaned} ({source_base}进制) → {cleaned} ({target_base}进制)",
                        "源进制与目标进制相同，数值不变。")],
            verify_text=f"同进制无需反算，结果保持为 {result_text}。",
            verify_ok=True,  # 同进制无需反算，直接视为校验通过
        )

    if source_base == 10:
        method = "除基取余"
        steps: List[Step] = []
    elif target_base == 10:
        method = "按权展开"
        steps = _steps_expand(cleaned, source_base)
    else:
        method = "先转十进制再转目标进制"
        steps = _steps_expand(cleaned, source_base, prefix="阶段一（转十进制）：")

    negative = value < 0
    abs_value = -value if negative else value
    integer_value = abs_value.numerator // abs_value.denominator
    fraction_value = abs_value - integer_value

    if target_base == 10:
        # 目标就是十进制：直接输出十进制写法，不再生成除基取余步骤。
        int_text = str(integer_value)
        frac_text, _ = _to_base_fraction(fraction_value, 10)
        extra_steps: List[Step] = []
    else:
        int_text, int_steps = _steps_divide(
            integer_value, target_base,
            prefix="阶段二（转目标进制）：" if source_base != 10 else "",
        )
        frac_text, frac_steps = _to_base_fraction(fraction_value, target_base)
        extra_steps = int_steps + frac_steps

    steps += extra_steps
    _renumber(steps)

    result_text = ("-" if negative else "") + int_text + (("." + frac_text) if frac_text else "")
    result_text = result_text.lstrip("+")

    # 反算校验：结果串再转回十进制，与原值比较；小数按 16 位截断时允许微小误差。
    back = _parse_to_fraction(result_text, target_base)
    diff = abs(back - value)
    tolerance = Fraction(1, target_base ** MAX_FRAC_DIGITS)
    if diff == 0:
        verify_ok = True
        verify_text = (
            f"反算校验通过：{result_text}（{target_base} 进制）= "
            f"{_fmt(value)}（十进制）"
        )
    elif diff <= tolerance:
        verify_ok = True
        verify_text = (
            f"反算校验通过（小数按 {MAX_FRAC_DIGITS} 位截断，误差在允许范围内）："
            f"{result_text}（{target_base} 进制）≈ {_fmt(value)}（十进制）"
        )
    else:
        verify_ok = False
        verify_text = f"校验失败，请检查输入：反算得到 {_fmt(back)}，原值为 {_fmt(value)}"

    return ConversionResult(
        ok=True, message="", method=method, source_text=cleaned,
        source_base=source_base, target_base=target_base,
        decimal_value=decimal_value, result_text=result_text,
        steps=steps, verify_text=verify_text, verify_ok=verify_ok,
    )


__all__ = [
    "Step", "ConversionResult", "convert", "validate_input",
    "MIN_BASE", "MAX_BASE", "MAX_INPUT_LENGTH", "MAX_FRAC_DIGITS",
]
