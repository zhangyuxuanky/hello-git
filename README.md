def is_valid_num(num_str, base):
    """校验输入数字是否符合指定进制"""
    digits = "0123456789ABCDEF"
    num_str = num_str.upper()
    has_dot = False
    for c in num_str:
        if c == '.':
            if has_dot:
                return False
            has_dot = True
        else:
            idx = digits.find(c)
            if idx == -1 or idx >= base:
                return False
    return True


def convert_to_decimal(num_str, base):
    """任意进制 → 十进制，返回结果和演算步骤"""
    digits = "0123456789ABCDEF"
    steps = []
    num_str = num_str.upper()
    if '.' in num_str:
        int_part_str, frac_part_str = num_str.split('.')
    else:
        int_part_str, frac_part_str = num_str, ""

    dec_int = 0
    for i, ch in enumerate(int_part_str):
        val = digits.index(ch)
        power = len(int_part_str) - 1 - i
        dec_int += val * (base ** power)
        steps.append(f"整数位：{ch} × {base}^{power} = {val * (base ** power)}")

    dec_frac = 0.0
    for i, ch in enumerate(frac_part_str):
        val = digits.index(ch)
        power = -(i + 1)
        dec_frac += val * (base ** power)
        steps.append(f"小数位：{ch} × {base}^{power} = {val * (base ** power)}")

    total = dec_int + dec_frac
    return total, steps


def convert_from_decimal(dec_num, target_base, precision=5):
    """十进制 → 目标进制，除基取余、乘基取整，返回结果和演算步骤"""
    digits = "0123456789ABCDEF"
    steps = []
    int_part = int(dec_num)
    frac_part = dec_num - int_part
    res_int = ""

    if int_part == 0:
        res_int = "0"
    else:
        temp = int_part
        while temp > 0:
            rem = temp % target_base
            steps.append(f"{temp} ÷ {target_base}  商={temp // target_base}，余数={rem} → {digits[rem]}")
            res_int = digits[rem] + res_int
            temp = temp // target_base

    res_frac = ""
    if frac_part > 1e-10:
        steps.append("-----小数部分（乘基取整）-----")
        for _ in range(precision):
            frac_part *= target_base
            take = int(frac_part)
            steps.append(f"{frac_part:.4f} × {target_base} = {frac_part * target_base:.4f}，取出整数 {take} → {digits[take]}")
            res_frac += digits[take]
            frac_part = frac_part - take
            if frac_part < 1e-10:
                break

    if res_frac:
        result = f"{res_int}.{res_frac}"
    else:
        result = res_int
    return result, steps


def base_convert(num_str, src_base, dst_base):
    """对外总接口：源进制转为目标进制
    返回：(转换结果字符串, 步骤列表)
    """
    if not is_valid_num(num_str, src_base):
        return None, ["输入非法，该数字不符合源进制规则！"]
    dec_val, step1 = convert_to_decimal(num_str, src_base)
    res_str, step2 = convert_from_decimal(dec_val, dst_base)
    all_steps = ["【第一步：转为十进制】"] + step1 + ["\n【第二步：十进制转为目标进制】"] + step2
    return res_str, all_steps


# 自测代码
if __name__ == "__main__":
    result, process = base_convert("1011.1", 2, 10)
    print("转换结果：", result)
    print("演算过程：")
    for line in process:
        print(line)