"""主界面模块：三栏布局、事件绑定、步骤表与自动播放。

对应设计文档 §3.5 / §3.6，UI 负责人（feature/ui-layout）。

依赖方向：ui -> core。本模块通过 duck typing 读取 core.converter.convert()
返回的 ConversionResult（见设计文档 §3.3），不强依赖具体类定义，便于与算法
负责人并行开发。当 core 模块尚未就绪时，自动降级为内置的演示适配器，界面
仍可独立运行演示；core 到位后无缝切换为真实算法。
"""

import tkinter as tk
from tkinter import ttk, messagebox

from . import theme
from .widgets import Card, section_title, caption, StepTable, detail_box

# 支持的进制（设计文档 F1：先 2/8/10/16）
BASES = [
    (2, "2（二进制）"),
    (8, "8（八进制）"),
    (10, "10（十进制）"),
    (16, "16（十六进制）"),
]
BASE_LABEL = {2: "二进制", 8: "八进制", 10: "十进制", 16: "十六进制"}

PLAY_INTERVAL_MS = 800  # 自动播放间隔（设计文档 F7）

# 预设示例（设计文档 F11）
EXAMPLES = [
    ("101101 → 十进制", "101101", 2, 10),
    ("255 → 十六进制", "255", 10, 16),
    ("FF → 十进制", "FF", 16, 10),
    ("45 → 二进制", "45", 10, 2),
]


# ---------------------------------------------------------------------------
# 算法适配：优先使用 core.converter，缺失时用演示适配器保证 UI 可独立运行
# ---------------------------------------------------------------------------
def _load_converter():
    """尝试加载算法负责人实现的 convert()；失败返回演示适配器。"""
    try:
        from core.converter import convert
        return convert, False
    except (ImportError, ModuleNotFoundError):
        return _demo_convert, True


class _DemoStep:
    def __init__(self, index, title, expression, explanation):
        self.index = index
        self.title = title
        self.expression = expression
        self.explanation = explanation


class _DemoResult:
    """与 ConversionResult 同结构的演示结果，仅供 core 未就绪时使用。"""

    def __init__(self, ok, message="", method="", source_text="", source_base=0,
                 target_base=0, decimal_value=0, result_text="", steps=None,
                 verify_text="", verify_ok=False):
        self.ok = ok
        self.message = message
        self.method = method
        self.source_text = source_text
        self.source_base = source_base
        self.target_base = target_base
        self.decimal_value = decimal_value
        self.result_text = result_text
        self.steps = steps or []
        self.verify_text = verify_text
        self.verify_ok = verify_ok


def verify_is_ok(result) -> bool:
    """判断一次转换的反算校验是否应显示为“通过”。

    优先读取 core 返回的 verify_ok 布尔字段（同进制转换也视为通过）；
    旧版 core 或演示适配器没有该字段时，退回到文案关键词判断。
    """
    flag = getattr(result, "verify_ok", None)
    if flag is not None:
        return bool(flag)
    verify = getattr(result, "verify_text", "") or ""
    return ("通过" in verify or "一致" in verify or "演示" in verify
            or "同进制" in verify)


def _demo_convert(source_text, source_base, target_base):
    """演示用极简转换：能跑通界面流程，步骤较简略。core 到位后不再使用。"""
    try:
        digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        text = source_text.strip().upper()
        if not text:
            return _DemoResult(False, message="请输入要转换的数值")
        neg = text.startswith("-")
        if neg:
            text = text[1:]
        value = 0
        for ch in text:
            d = digits.find(ch)
            if d < 0 or d >= source_base:
                return _DemoResult(
                    False, message=f"字符 '{ch}' 不是合法的 {source_base} 进制数字")
            value = value * source_base + d
        if neg:
            value = -value
        n = abs(value)
        steps = []
        if n == 0:
            steps.append(_DemoStep(1, "结果为零", "0", "无需转换，结果为 0"))
            out = "0"
        else:
            exprs = []
            while n:
                q, r = divmod(n, target_base)
                exprs.append((n, q, r, digits[r]))
                n = q
            for i, (a, q, r, c) in enumerate(exprs, 1):
                steps.append(_DemoStep(
                    i, f"第 {i} 次除法", f"{a} ÷ {target_base} = {q} …… {r}",
                    f"商 {q}，余数 {r}（记作 {c}）"))
            out = "".join(x[3] for x in reversed(exprs))
            steps.append(_DemoStep(
                len(steps) + 1, "读取余数", "余数从下往上读",
                f"倒序读取得到 {out}"))
        if neg:
            out = "-" + out
        return _DemoResult(
            True,
            method="除基取余（演示数据）" if source_base == 10
                   else "先转十进制再转目标进制（演示数据）",
            source_text=source_text, source_base=source_base,
            target_base=target_base, decimal_value=value, result_text=out,
            steps=steps,
            verify_text=f"演示模式：{out}（{BASE_LABEL.get(target_base, target_base)}）"
                        f"对应十进制 {value}",
            verify_ok=True,
        )
    except Exception as exc:  # 兜底：任何异常都转成界面可读的提示
        return _DemoResult(False, message=f"转换失败：{exc}")


class ConverterApp:
    """进位制转换步骤演示器主窗口。"""

    def __init__(self, root, convert_func=None):
        """构建界面。

        Args:
            root: tk.Tk 根窗口。
            convert_func: 可选的 convert 函数；不传则自动加载 core.converter。
        """
        self.root = root
        self.convert_func, self.demo_mode = (
            (convert_func, False) if convert_func else _load_converter()
        )

        self.root.title("进位制转换步骤演示器 · 计算机科学导论 · 002 班第 20 组")
        self.root.geometry("1180x760")
        self.root.minsize(1000, 680)
        self.root.configure(bg=theme.BG_PAGE)

        theme.setup_styles(self.root)

        # 状态
        self.result = None
        self.current_step = 0
        self.total_steps = 0
        self.playing = False
        self.after_id = None

        self._build_header()
        self._build_body()
        self._build_footer()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    # 界面构建
    # ------------------------------------------------------------------
    def _build_header(self):
        bar = tk.Frame(self.root, bg=theme.BG_HEADER, height=64)
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)
        tk.Label(bar, text="进位制转换步骤演示器", bg=theme.BG_HEADER,
                 fg="#FFFFFF", font=theme.font(16, "bold")).pack(
                     side="left", padx=(24, 0))
        right_text = "计算机科学导论 · 002 班第 20 组"
        if self.demo_mode:
            right_text += "  ·  [演示模式：core 模块未就绪]"
        tk.Label(bar, text=right_text, bg=theme.BG_HEADER,
                 fg="#9CA3AF", font=theme.font(9)).pack(side="right", padx=(0, 24))

    def _build_body(self):
        body = ttk.Frame(self.root, style="Page.TFrame")
        body.pack(fill="both", expand=True, side="top", padx=16, pady=16)
        body.columnconfigure(0, weight=0, minsize=280)   # 左：输入
        body.columnconfigure(1, weight=1, minsize=360)   # 中：步骤
        body.columnconfigure(2, weight=0, minsize=300)   # 右：结果
        body.rowconfigure(0, weight=1)

        self._build_input_panel(body)
        self._build_steps_panel(body)
        self._build_result_panel(body)

    def _build_input_panel(self, parent):
        card = Card(parent)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        section_title(card, "①", "输入", 0)
        caption(card, "数值", 1)
        self.entry_value = ttk.Entry(card)
        self.entry_value.grid(row=2, column=0, sticky="ew", padx=16, pady=(2, 10))
        card.columnconfigure(0, weight=1)

        caption(card, "源进制", 3)
        self.combo_source = ttk.Combobox(
            card, values=[label for _, label in BASES], state="readonly")
        self.combo_source.current(0)
        self.combo_source.grid(row=4, column=0, sticky="ew", padx=16, pady=(2, 10))

        caption(card, "目标进制", 5)
        self.combo_target = ttk.Combobox(
            card, values=[label for _, label in BASES], state="readonly")
        self.combo_target.current(3)
        self.combo_target.grid(row=6, column=0, sticky="ew", padx=16, pady=(2, 12))

        self.btn_convert = ttk.Button(card, text="开始转换",
                                      style="Primary.TButton",
                                      command=self.on_convert)
        self.btn_convert.grid(row=7, column=0, sticky="ew", padx=16, pady=(0, 12))

        caption(card, "示例（点击自动填入并转换）", 8)
        for i, (label, value, sb, tb) in enumerate(EXAMPLES):
            btn = ttk.Button(
                card, text=label, style="Ghost.TButton",
                command=lambda v=value, s=sb, t=tb: self._apply_example(v, s, t))
            btn.grid(row=9 + i // 2, column=0, sticky="ew", padx=16,
                     pady=2)  # 纵向排列，宽卡片内更清晰

        self.input_hint = ttk.Label(
            card, text="提示：先选进制，再输入数值。\n非法字符会给出中文提示。",
            style="Caption.TLabel", justify="left")
        self.input_hint.grid(row=9 + len(EXAMPLES) // 2 + 1, column=0,
                             sticky="w", padx=16, pady=(10, 16))

    def _build_steps_panel(self, parent):
        card = Card(parent)
        card.grid(row=0, column=1, sticky="nsew", padx=8)
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=0)
        card.rowconfigure(1, weight=1)
        section_title(card, "②", "转换步骤", 0)
        self.method_label = ttk.Label(card, text="", style="SubTitle.TLabel")
        self.method_label.grid(row=0, column=0, sticky="e", padx=16, pady=(14, 8))

        self.step_table = StepTable(card)
        # 步骤表占 row=1，横向滚动条由 StepTable 放在 row=2
        self.step_table.grid(row=1, column=0)

        caption(card, "当前步骤", 3)
        self.detail_label = detail_box(card, "尚未开始转换。", 4)

    def _build_result_panel(self, parent):
        card = Card(parent)
        card.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        card.columnconfigure(0, weight=1)
        section_title(card, "③", "结果", 0)

        self.result_label = ttk.Label(card, text="—", style="Result.TLabel")
        self.result_label.grid(row=1, column=0, sticky="w", padx=16, pady=(4, 0))
        self.relation_label = ttk.Label(card, text="等待输入…",
                                        style="SubTitle.TLabel",
                                        wraplength=260, justify="left")
        self.relation_label.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 12))

        ttk.Separator(card, orient="horizontal").grid(
            row=3, column=0, sticky="ew", padx=16, pady=4)
        caption(card, "反算校验", 4)
        self.verify_label = ttk.Label(card, text="", style="SubTitle.TLabel",
                                      wraplength=260, justify="left")
        self.verify_label.grid(row=5, column=0, sticky="w", padx=16)

        ttk.Separator(card, orient="horizontal").grid(
            row=6, column=0, sticky="ew", padx=16, pady=8)
        caption(card, "转换方法", 7)
        self.method_text = ttk.Label(card, text="", style="SubTitle.TLabel",
                                     wraplength=260, justify="left")
        self.method_text.grid(row=8, column=0, sticky="w", padx=16)

        ttk.Separator(card, orient="horizontal").grid(
            row=9, column=0, sticky="ew", padx=16, pady=8)
        caption(card, "本次转换", 10)
        self.info_text = tk.Label(card, text="", bg=theme.BG_CARD,
                                  fg=theme.TEXT, font=theme.font(10),
                                  justify="left", anchor="w")
        self.info_text.grid(row=11, column=0, sticky="w", padx=16, pady=(2, 16))

    def _build_footer(self):
        bar = ttk.Frame(self.root, style="Page.TFrame")
        bar.pack(fill="x", side="bottom", padx=16, pady=(0, 16))
        self.btn_prev = ttk.Button(bar, text="上一步", style="Ghost.TButton",
                                   command=self.on_prev, state="disabled")
        self.btn_next = ttk.Button(bar, text="下一步", style="Ghost.TButton",
                                   command=self.on_next, state="disabled")
        self.btn_play = ttk.Button(bar, text="▶ 自动播放",
                                   style="Playing.TButton",
                                   command=self.on_autoplay, state="disabled")
        self.btn_reset = ttk.Button(bar, text="重置", style="Ghost.TButton",
                                    command=self.on_reset, state="disabled")
        for w in (self.btn_prev, self.btn_next, self.btn_play, self.btn_reset):
            w.pack(side="left", padx=(0, 8))

        self.progress = ttk.Progressbar(bar, mode="determinate", maximum=100)
        self.progress.pack(side="left", fill="x", expand=True, padx=(16, 8))
        self.progress_label = ttk.Label(bar, text="进度 0 / 0",
                                        style="SubTitle.TLabel")
        self.progress_label.pack(side="right", padx=(8, 0))

    # ------------------------------------------------------------------
    # 事件处理
    # ------------------------------------------------------------------
    @staticmethod
    def _base_of(combobox_value):
        """从下拉框文字 '2（二进制）' 解析出进制整数。"""
        return int(str(combobox_value).split("（", 1)[0].strip())

    def on_convert(self):
        """开始转换：取值 -> 调用 core -> 渲染步骤表与结果。"""
        self._stop_playback()
        text = self.entry_value.get().strip()
        source_base = self._base_of(self.combo_source.get())
        target_base = self._base_of(self.combo_target.get())

        try:
            result = self.convert_func(text, source_base, target_base)
        except Exception as exc:
            self._clear_result(f"当前输入无效：{exc}")
            messagebox.showerror("转换失败", str(exc),
                                 parent=self.root)
            self.entry_value.focus_set()
            return

        # 用 duck typing 读取 ConversionResult（设计文档 §3.3）
        if not getattr(result, "ok", False):
            message = getattr(result, "message", "未知错误")
            # 输入非法时清空上一次的结果与步骤，避免旧结果被误当成当前结果
            self._clear_result(f"当前输入无效：{message}")
            messagebox.showerror("输入有误", message,
                                 parent=self.root)
            self.entry_value.focus_set()
            return

        self.result = result
        self.total_steps = len(getattr(result, "steps", []))
        self.current_step = 1 if self.total_steps else 0
        self.step_table.set_steps(getattr(result, "steps", []))
        self._render_result()
        self._goto_step(1 if self.total_steps else 0)

    def _render_result(self):
        r = self.result
        self.result_label.config(text=str(getattr(r, "result_text", "—")))
        sb = getattr(r, "source_base", "?")
        tb = getattr(r, "target_base", "?")
        self.relation_label.config(
            text=f"{BASE_LABEL.get(sb, sb)} {getattr(r, 'source_text', '')}"
                 f"  =  {BASE_LABEL.get(tb, tb)} {getattr(r, 'result_text', '')}")
        verify = getattr(r, "verify_text", "")
        if verify:
            ok = verify_is_ok(r)
            self.verify_label.config(
                text=("✓ " if ok else "✗ ") + verify,
                style="VerifyOK.TLabel" if ok else "VerifyFail.TLabel")
        self.method_text.config(text=getattr(r, "method", ""))
        self.info_text.config(
            text=(f"源进制：{sb}\n目标进制：{tb}\n"
                  f"十进制值：{getattr(r, 'decimal_value', '—')}\n"
                  f"步骤数：{self.total_steps}"))
        self.method_label.config(text=getattr(r, "method", ""))

    def _clear_result(self, relation_text="等待输入…"):
        """清空结果区、反算校验、步骤表与进度（输入非法时调用）。"""
        self.result = None
        self.total_steps = 0
        self.current_step = 0
        self.step_table.clear()
        self.result_label.config(text="—")
        self.relation_label.config(text=relation_text)
        self.verify_label.config(text="", style="SubTitle.TLabel")
        self.method_text.config(text="")
        self.method_label.config(text="")
        self.info_text.config(text="")
        self.detail_label.config(text="当前输入无效，未生成转换步骤。")
        self.progress["value"] = 0
        self.progress_label.config(text="进度 0 / 0")
        for btn in (self.btn_prev, self.btn_next, self.btn_play, self.btn_reset):
            btn.config(state="disabled")

    def _goto_step(self, index):
        """跳转到第 index 步（1 起），更新高亮、说明、进度与按钮状态。"""
        if not self.result or self.total_steps == 0:
            self.current_step = 0
        else:
            self.current_step = max(1, min(index, self.total_steps))
        step = self.step_table.highlight(self.current_step)
        if step is not None:
            self.detail_label.config(
                text=f"第 {self.current_step} 步 · {getattr(step, 'title', '')}\n"
                     f"{getattr(step, 'explanation', '')}")
        else:
            self.detail_label.config(text="无步骤。")

        if self.total_steps:
            pct = self.current_step / self.total_steps * 100
        else:
            pct = 0
        self.progress["value"] = pct
        self.progress_label.config(
            text=f"进度 {self.current_step} / {self.total_steps}")

        active = "normal" if self.total_steps else "disabled"
        self.btn_prev.config(state="normal" if self.current_step > 1 else "disabled")
        self.btn_next.config(state="normal"
                             if self.current_step < self.total_steps else "disabled")
        self.btn_play.config(state=active)
        self.btn_reset.config(state=active)

    def on_next(self):
        self._goto_step(self.current_step + 1)

    def on_prev(self):
        self._goto_step(self.current_step - 1)

    def on_autoplay(self):
        """自动播放 / 暂停切换，每 800ms 前进一步，到末尾自动停止。"""
        if self.playing:
            self._stop_playback()
            return
        if self.total_steps == 0:
            return
        if self.current_step >= self.total_steps:
            self._goto_step(1)  # 播放结束后再点，从头开始
        self.playing = True
        self.btn_play.config(text="⏸ 暂停")
        self._tick()

    def _tick(self):
        if not self.playing:
            return
        if self.current_step < self.total_steps:
            self._goto_step(self.current_step + 1)
            self.after_id = self.root.after(PLAY_INTERVAL_MS, self._tick)
        else:
            self._stop_playback()

    def _stop_playback(self):
        self.playing = False
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except (ValueError, tk.TclError):
                pass
            self.after_id = None
        self.btn_play.config(text="▶ 自动播放")

    def on_reset(self):
        """重置：停止播放、回到第 1 步、保留步骤表与结果。"""
        self._stop_playback()
        self._goto_step(1 if self.total_steps else 0)

    def _apply_example(self, value, source_base, target_base):
        """填入预设示例并自动转换（设计文档 F11）。"""
        self.entry_value.delete(0, "end")
        self.entry_value.insert(0, value)
        # 下拉框按数值定位到对应项
        labels = [label for base, label in BASES]
        if source_base in dict(BASES):
            self.combo_source.current(labels.index(dict(BASES)[source_base]))
        if target_base in dict(BASES):
            self.combo_target.current(labels.index(dict(BASES)[target_base]))
        self.on_convert()

    def _on_close(self):
        """窗口关闭前取消定时器，避免回调访问已销毁控件。"""
        self._stop_playback()
        self.root.destroy()


def main():
    """独立启动入口（供 UI 模块自测；正式入口由组长的 main.py 负责）。"""
    root = tk.Tk()
    ConverterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
