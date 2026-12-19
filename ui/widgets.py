"""复用控件模块：卡片 Frame、分区标题、按钮、步骤表格等。

对应设计文档 §3.2 / §3.5，UI 负责人（feature/ui-layout）。
只做控件拼装与样式，不含业务逻辑。
"""

import tkinter as tk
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
    """三列步骤表（步骤 / 算式 / 说明）+ 垂直滚动条，当前行整行高亮。

    对外接口：
        set_steps(steps)  载入 Step 列表（含 index/title/expression/explanation）
        highlight(index)  高亮第 index 个步骤（1 起），返回该步数据
        clear()           清空
    """

    def __init__(self, parent):
        self.parent = parent
        columns = ("step", "expression", "explanation")
        self.tree = ttk.Treeview(parent, columns=columns, show="headings",
                                 style="Steps.Treeview", selectmode="browse")
        self.tree.heading("step", text="步骤")
        self.tree.heading("expression", text="算式")
        self.tree.heading("explanation", text="说明")
        self.tree.column("step", width=56, anchor="center", stretch=False)
        self.tree.column("expression", width=210, anchor="w")
        self.tree.column("explanation", width=260, anchor="w")

        self.tree.tag_configure("current", background=theme.PRIMARY_LIGHT,
                                foreground=theme.PRIMARY)
        self.tree.tag_configure("odd", background=theme.BG_CARD)
        self.tree.tag_configure("even", background=theme.ROW_ALT)

        self.scrollbar = ttk.Scrollbar(parent, orient="vertical",
                                       command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        self._items = []      # 与 steps 对应的 tree item id
        self._steps = []      # 原始 Step 对象

    def grid(self, row, column, sticky="nsew", padx=(16, 8), pady=(0, 8)):
        """把表格与滚动条放入父容器网格。"""
        self.tree.grid(row=row, column=column, sticky=sticky, padx=padx, pady=pady)
        self.scrollbar.grid(row=row, column=column + 1, sticky="ns",
                            pady=pady)

    def set_steps(self, steps):
        """载入步骤数据。steps 为 Step 列表（duck typing：读四个属性）。"""
        self.clear()
        self._steps = list(steps)
        for pos, step in enumerate(self._steps):
            iid = self.tree.insert(
                "", "end",
                values=(getattr(step, "index", pos + 1),
                        getattr(step, "expression", ""),
                        getattr(step, "explanation", "")),
                tags=("odd" if pos % 2 == 0 else "even",),
            )
            self._items.append(iid)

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
