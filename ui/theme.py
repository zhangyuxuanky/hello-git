"""主题样式模块：集中管理配色、字体与 ttk 样式。

对应设计文档 §3.5 视觉规范，UI 负责人（feature/ui-layout）。
其他 UI 模块只从本模块取颜色/字体，不散落裸色值，便于统一调整。
"""

import tkinter as tk
from tkinter import ttk

# ---------------------------------------------------------------------------
# 配色（设计文档 §3.5）
# ---------------------------------------------------------------------------
BG_PAGE = "#F5F7FA"       # 页面背景
BG_HEADER = "#1F2937"     # 顶部标题栏深色背景
BG_CARD = "#FFFFFF"       # 卡片背景
PRIMARY = "#2F6FED"       # 主色（按钮 / 结果 / 进度）
PRIMARY_DARK = "#255BD1"  # 主色按下态
PRIMARY_LIGHT = "#E8F0FE" # 当前步骤高亮背景
SUCCESS = "#16A34A"       # 成功色（校验通过）
ERROR = "#DC2626"         # 错误色
TEXT = "#1F2937"          # 正文
TEXT_MUTED = "#6B7280"    # 次要文字
BORDER = "#E5E7EB"        # 卡片 / 表格边框
ROW_ALT = "#F9FAFB"       # 表格隔行底色

# ---------------------------------------------------------------------------
# 字体（设计文档 §3.5：Microsoft YaHei UI，正文 10–11pt，结果 28pt）
# ---------------------------------------------------------------------------
FONT_FAMILY = "Microsoft YaHei UI"
FONT_FALLBACK = ("Microsoft YaHei", "SimHei", "sans-serif")


def font(size=10, weight="normal"):
    """返回统一字体元组，正文默认 10pt。

    Args:
        size: 字号（pt）。
        weight: 'normal' 或 'bold'。
    """
    return (FONT_FAMILY, size, weight)


# ---------------------------------------------------------------------------
# ttk 样式初始化
# ---------------------------------------------------------------------------
def setup_styles(root):
    """配置全局 ttk 样式。在根窗口创建后、控件构建前调用一次。

    Args:
        root: tk.Tk 根窗口。
    """
    style = ttk.Style(master=root)
    # 使用支持原生主题的引擎，圆角/配色表现更接近设计稿
    for engine in ("clam", "vista", "default"):
        try:
            style.theme_use(engine)
            break
        except tk.TclError:
            continue

    style.configure(".", background=BG_PAGE, foreground=TEXT, font=font(10))

    style.configure("Card.TFrame", background=BG_CARD, relief="flat")
    style.configure("Page.TFrame", background=BG_PAGE)

    style.configure("Title.TLabel", background=BG_CARD, foreground=TEXT,
                    font=font(12, "bold"))
    style.configure("SubTitle.TLabel", background=BG_CARD, foreground=TEXT_MUTED,
                    font=font(10))
    style.configure("Caption.TLabel", background=BG_CARD, foreground=TEXT_MUTED,
                    font=font(9))

    style.configure("Primary.TButton", font=font(11, "bold"),
                    foreground="#FFFFFF", background=PRIMARY,
                    borderwidth=0, padding=(10, 8))
    style.map("Primary.TButton",
              background=[("active", PRIMARY_DARK), ("disabled", "#B9C7E8")],
              foreground=[("disabled", "#F3F4F6")])

    style.configure("Ghost.TButton", font=font(10), foreground=TEXT,
                    background=BG_CARD, borderwidth=1, padding=(8, 6))
    style.map("Ghost.TButton", background=[("active", "#F3F4F6")])

    style.configure("Playing.TButton", font=font(10, "bold"),
                    foreground="#FFFFFF", background=PRIMARY,
                    borderwidth=0, padding=(8, 6))

    style.configure("TCombobox", font=font(10), padding=4)
    style.configure("TEntry", font=font(11), padding=6)

    # 步骤表：三列（步骤 / 算式 / 说明），当前行整行高亮
    style.configure("Steps.Treeview", font=font(10), rowheight=28,
                    background=BG_CARD, fieldbackground=BG_CARD,
                    bordercolor=BORDER)
    style.configure("Steps.Treeview.Heading", font=font(10, "bold"),
                    background="#F3F4F6", foreground=TEXT_MUTED)
    style.map("Steps.Treeview",
              background=[("selected", PRIMARY_LIGHT)],
              # 选中行（当前步骤）必须同时指定前景色，否则会沿用白色文字，
              # 在浅蓝底上几乎看不清
              foreground=[("selected", PRIMARY)])

    style.configure("Result.TLabel", background=BG_CARD, foreground=PRIMARY,
                    font=font(28, "bold"))
    style.configure("VerifyOK.TLabel", background=BG_CARD, foreground=SUCCESS,
                    font=font(10, "bold"))
    style.configure("VerifyFail.TLabel", background=BG_CARD, foreground=ERROR,
                    font=font(10, "bold"))
    style.configure("Error.TLabel", background=BG_CARD, foreground=ERROR,
                    font=font(10))

    style.configure("Horizontal.TProgressbar", background=PRIMARY,
                    troughcolor="#E5E7EB", borderwidth=0, thickness=8)

    return style
