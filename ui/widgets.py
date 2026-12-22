"""复用控件模块：卡片 Frame、分区标题、按钮、步骤表格等。

对应设计文档 §3.2 / §3.5，UI 负责人（feature/ui-layout）。
只做控件拼装与样式，不含业务逻辑。
"""

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from . import theme


class Card(ttk.Frame):
    """带圆角观感的白色卡片容器（ttk.Frame + 浅边框）。"""

    def __init__(self, master, **kwargs):
        super().__init__(master, style="Card.TFrame", **kwargs)


def section_title(parent, number, text, row, column=0, columnspan=1):
    """分区标题，如 '① 输入'。返回标题 Label。"""
    label = ttk.Label(parent, text=f"{number}  {text}",
                      style="Title.TLabel")
    label.grid(row=row, column=column, columnspan=columnspan,
               sticky="w", padx=16, pady=(14, 8))
    return label


def caption(parent, text, row, column=0, columnspan=1, style="Caption.TLabel"):
    """次要说明文字。"""
    label = ttk.Label(parent, text=text, style=style, wraplength=240,
                      justify="left")
    label.grid(row=row, column=column, columnspan=columnspan,
               sticky="w", padx=16)
    return label


class StepTable:
    """三列步骤表（步骤 / 算式 / 说明），当前行整行高亮，支持横纵滚动。

    ttk.Treeview 的单元格不会自动换行，因此这里按列宽用像素测量把“算式”
    与“说明”折成多行，并按最多行数调整行高，保证默认窗口下三列都能完整
    显示；窗口过窄时出现横向滚动条，步骤较多时使用纵向滚动条。

    对外接口：
        set_steps(steps)  载入 Step 列表（含 index/title/expression/explanation）
        highlight(index)  高亮第 index 个步骤（1 起），返回该步数据
        clear()           清空
    """

    # 各列默认像素宽度（合计约 500px，默认 1180×760 窗口下三列都能完整显示）
    STEP_WIDTH = 50
    EXPR_WIDTH = 170
    EXPLAIN_WIDTH = 280
    CELL_PADDING = 16   # 单元格左右留白估算
    ROW_PADDING = 10    # 行高在文字上下额外留出的像素

    def __init__(self, parent):
        self.parent = parent
        columns = ("step", "expression", "explanation")
        self.tree = ttk.Treeview(parent, columns=columns, show="headings",
                                 style="Steps.Treeview", selectmode="browse")
        self.tree.heading("step", text="步骤")
        self.tree.heading("expression", text="算式")
        self.tree.heading("explanation", text="说明")
        self.tree.column("step", width=self.STEP_WIDTH, minwidth=self.STEP_WIDTH,
                         anchor="center", stretch=False)
        self.tree.column("expression", width=self.EXPR_WIDTH, minwidth=150,
                         anchor="w", stretch=False)
        # 说明列随窗口变宽，但不缩到折行宽度以下（列总宽超过表格宽度时
        # 由横向滚动条兜底），避免已折好的文字再次被裁掉
        self.tree.column("explanation", width=self.EXPLAIN_WIDTH,
                         minwidth=self.EXPLAIN_WIDTH, anchor="w", stretch=True)

        self.tree.tag_configure("current", background=theme.PRIMARY_LIGHT,
                                foreground=theme.PRIMARY)
        self.tree.tag_configure("odd", background=theme.BG_CARD,
                                foreground=theme.TEXT)
        self.tree.tag_configure("even", background=theme.ROW_ALT,
                                foreground=theme.TEXT)

        self.vscroll = ttk.Scrollbar(parent, orient="vertical",
                                     command=self.tree.yview)
        self.hscroll = ttk.Scrollbar(parent, orient="horizontal",
                                     command=self.tree.xview)
        self.tree.configure(yscrollcommand=self.vscroll.set,
                            xscrollcommand=self.hscroll.set)

        self._font = tkfont.Font(font=theme.font(10))  # 用于按像素测量折行
        self._items = []      # 与 steps 对应的 tree item id
        self._steps = []      # 原始 Step 对象

    def grid(self, row, column, sticky="nsew", padx=(16, 8), pady=(0, 4)):
        """把表格与滚动条放入父容器网格（表格占 row，横向滚动条占 row+1）。"""
        self.tree.grid(row=row, column=column, sticky=sticky, padx=padx, pady=pady)
        self.vscroll.grid(row=row, column=column + 1, sticky="ns", pady=pady)
        self.hscroll.grid(row=row + 1, column=column, columnspan=2, sticky="ew",
                          padx=padx)

    def _wrap_cell(self, text, max_width):
        """把单元格文字按像素宽度折行（Treeview 单元格不会自动换行）。"""
        lines = []
        for paragraph in str(text).split("\n"):
            line = ""
            for ch in paragraph:
                if line and self._font.measure(line + ch) > max_width:
                    lines.append(line)
                    line = ch
                else:
                    line += ch
            lines.append(line)
        return "\n".join(lines)

    def _apply_rowheight(self, lines):
        """按折行后的最多行数设置行高，保证文字完整可见。"""
        line_height = self._font.metrics("linespace")
        row_height = max(28, lines * line_height + self.ROW_PADDING)
        ttk.Style(self.tree).configure("Steps.Treeview", rowheight=row_height)

    def set_steps(self, steps):
        """载入步骤数据。steps 为 Step 列表（duck typing：读四个属性）。"""
        self.clear()
        self._steps = list(steps)
        expr_width = self.EXPR_WIDTH - self.CELL_PADDING
        explain_width = self.EXPLAIN_WIDTH - self.CELL_PADDING
        max_lines = 1
        for pos, step in enumerate(self._steps):
            expression = self._wrap_cell(getattr(step, "expression", ""), expr_width)
            explanation = self._wrap_cell(getattr(step, "explanation", ""),
                                          explain_width)
            max_lines = max(max_lines,
                            expression.count("\n") + 1,
                            explanation.count("\n") + 1)
            iid = self.tree.insert(
                "", "end",
                values=(getattr(step, "index", pos + 1),
                        expression,
                        explanation),
                tags=("odd" if pos % 2 == 0 else "even",),
            )
            self._items.append(iid)
        self._apply_rowheight(max_lines)

    def highlight(self, index):
        """高亮第 index 步（1 起），并滚动到可见。返回对应 Step 或 None。"""
        # 按位置重置基础标签
        for pos, iid in enumerate(self._items):
            self.tree.item(iid, tags=("odd" if pos % 2 == 0 else "even",))
        if 1 <= index <= len(self._items):
            iid = self._items[index - 1]
            self.tree.item(iid, tags=("current",))
            self.tree.selection_set(iid)
            self.tree.see(iid)
            return self._steps[index - 1]
        self.tree.selection_clear()
        return None

    def clear(self):
        for iid in self._items:
            self.tree.delete(iid)
        self._items = []
        self._steps = []


def detail_box(parent, text, row, column=0, columnspan=1):
    """当前步骤详细来说明框（浅色底纹的多行文本）。"""
    frame = tk.Frame(parent, bg="#F8FAFC", highlightthickness=1,
                     highlightbackground=theme.BORDER)
    frame.grid(row=row, column=column, columnspan=columnspan,
               sticky="ew", padx=16, pady=(8, 14))
    label = tk.Label(frame, text=text, bg="#F8FAFC", fg=theme.TEXT,
                     font=theme.font(10), wraplength=280, justify="left",
                     anchor="w")
    label.pack(fill="both", padx=10, pady=8)
    return label
