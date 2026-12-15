# Pull Request 说明草稿（算法负责人 → 组长）

> 用途：本地 `feature/algorithm` 分支已就绪、`git push` 联网后执行完成后，把下方「PR 标题」和「PR 正文」原样复制到 GitHub 新建 PR 页面即可。源分支 `feature/algorithm` → 目标分支 `main`。

---

## 一、联网后建 PR 前的操作（在本机仓库目录执行）

```bash
cd C:/Users/zrc/hello-git
git push -u origin feature/algorithm
```

推送成功后打开仓库网页 → **Pull requests** → **New pull request** → 源分支选 `feature/algorithm`、目标分支选 `main` → 填入下方标题与正文 → 提交 → 通知组长审核。

---

## 二、PR 标题（复制这一段）

```
feat(core): 完成进制转换核心算法与单元测试
```

## 三、PR 正文（复制这一段，从下方横线以下开始）

---

### 本次改动

完成算法负责人负责的**领域层核心模块**，遵循「算法不依赖界面」原则，`core/` 不导入 `tkinter`，可独立单元测试。本次合并进 `main` 的内容：

| 文件 | 说明 |
|---|---|
| `core/converter.py` | 进制转换核心：`convert()` 统一入口、`ConversionResult` / `Step` 数据结构、按权展开 / 除基取余 / 乘基取整、输入校验、反算校验（352 行） |
| `core/__init__.py` | 包初始化 |
| `tests/test_converter.py` | 32 个单元测试，覆盖需求文档 T01–T15 及小数/负数/边界/对接契约（173 行） |
| `docs/测试用例表.md` | 20 组输入—预期—实际对照表 |
| `docs/实验报告文字版-算法负责人.md` | 可直接粘贴进实验报告的文字版 |
| `docs/截图/*.png` | 4 张 VS Code 实操截图（代码、分支、测试结果、提交状态） |
| `.gitignore` | 忽略 `__pycache__/`、`.pyc`、虚拟环境等 |

共 10 个文件、647 行新增。基于 `origin/main`（含需求文档 PR #1）开挖，未夹带无关提交或编译缓存。

### 算法要点

- **任意进制 → 十进制**：按权展开，`result = result * base + digit`；内部用 `Fraction` 精确分数避免浮点误差。
- **十进制 → 任意进制**：整数除基取余、小数乘基取整；非十进制互转统一走「源进制 → 十进制 → 目标进制」两段，步骤全部保留供界面播放。
- **每一步都可展示**：成功结果携带连续编号的 `Step` 列表（标题 / 算式 / 说明），界面只需渲染，无需了解转换细节。
- **输入校验**：空值、首尾空格、长度、符号位置、多个小数点、非法字符（报出具体位置）；`convert()` 内建反算校验。

### 测试结果

运行 `python -m unittest discover -s tests -v`：

```
Ran 32 tests in 0.001s
OK
```

32 个用例全部通过，含 T01–T15、小数（1A.8₁₆↔26.5₁₀）、负数、前导零、大小写字母与错误输入校验。

### 与前端对接约定

前端只需调用 `convert(source_text, source_base, target_base)` 并判断 `result.ok`：

- `ok=True`：把 `result.steps` 逐项填入三列步骤表，`result.result_text` 做最终结果，`result.verify_text` 显示校验说明；
- `ok=False`：只展示 `result.message`（中文提示），不要读取其他字段；
- 输入字母大小写均可，输出统一大写；无限循环小数按 16 位截断。

### 请组长审核的要点

1. `core/converter.py` 是否完全符合《Project_Requirements_and_Design.md》第 3.4 节算法与第 3.3 节数据结构契约；
2. 32 个测试是否覆盖了需求的边界情形；
3. 与前端对接的字段约定（`ConversionResult` 各字段）是否清晰可执行；
4. 是否有需要补充的算法分支再补测试。

> 备注：本地开发时曾出现网络代理无法访问 GitHub 的情况，push 与建 PR 待联网后完成；本次提交的截图记录了本地真实运行结果，供审核参考。

---

> 复制时从「### 本次改动」开始，到「供审核参考。」结束；标题单独一行复制。
