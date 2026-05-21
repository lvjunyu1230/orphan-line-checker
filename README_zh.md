# Orphan Line Checker

检测学术论文 PDF 中段落末尾的孤行（orphan lines）——字符数过少的短行。帮助作者和期刊编辑在投稿前发现排版问题。

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

---

## 功能特点

- **可配置阈值** — 设置孤行检测的最大字符数阈值（默认：12）
- **智能过滤** — 自动跳过公式行、章节标题、图表标题、引用、脚注和连字符分隔行
- **上下文输出** — 展示每个孤行及其前一行内容，便于人工判断是否需要合并
- **分类标注** — 将发现结果分为 `Orphan`（真正的孤行）和 `Hyphen`（连字符导致的短行）
- **零外部依赖** — 仅依赖 PyPDF2，轻量易安装

---

## 安装

```bash
pip install -r requirements.txt
```

需要 Python 3.8 或更高版本。

---

## 快速开始

克隆仓库并使用默认设置运行（使用附带的示例 PDF）：

```bash
git clone https://github.com/yourusername/orphan-line-checker.git
cd orphan-line-checker
python detect_orphan.py
```

---

## 使用方法

```bash
python detect_orphan.py --pdf path/to/your_paper.pdf --threshold 12
```

| 参数          | 说明                           | 默认值                                    |
|---------------|--------------------------------|-----------------------------------------|
| `--pdf`       | 目标 PDF 文件路径               | `./test_pdfs/vaswani2017attention.pdf`   |
| `--threshold` | 孤行检测的字符数上限            | `12`                                    |

---

## 配置

修改 `detect_orphan.py` 顶部的默认值以永久更改设置：

```python
PDF_PATH = './test_pdfs/vaswani2017attention.pdf'  # 目标 PDF 路径
CHAR_THRESHOLD = 12                                 # 孤行阈值（字符数）
```

---

## 输出格式

脚本输出包含：

1. **汇总信息** — PDF 路径、阈值、总页数、总行数、孤行数量
2. **孤行表格** — 序号、页码、行号、字符数、类型、孤行文本
3. **上一行内容** — 每个孤行对应的前一行文本，用于判断是否真正需要修改

**类型说明：**

| 类型     | 说明                              |
|----------|----------------------------------|
| `Orphan` | 真正的孤行，需检查是否应该合并     |
| `Hyphen` | 因连字符分隔导致的短行             |

---

## 算法概览

检测器对每个短行（长度 <= 阈值）依次应用六层过滤：

```
发现短行？
    │
    ├─ 上一行以连字符结尾？           → Hyphen  ✓
    │
    ├─ 上一行是公式？                 → 跳过    ✓
    │
    ├─ 当前行是章节标题？             → 跳过    ✓
    │
    ├─ 当前行是引用/脚注？            → 跳过    ✓
    │
    ├─ 当前行是数学片段？             → 跳过    ✓
    │
    └─ 当前行是图表标题？             → 跳过    ✓
                                      ↓
                                Orphan  ✓
```

详细设计思路、权衡取舍和已知局限请参阅 [docs/algorithm.md](docs/algorithm.md)。

---

## 已知局限

- **PDF 提取质量** — 结果依赖 PyPDF2 的文本提取精度；扫描版/图片版 PDF 效果较差
- **多栏布局** — 双栏论文尚未专门处理；栏内孤行逻辑可用，但跨栏文本可能产生干扰
- **LaTeX 源文件** — 直接在 LaTeX `.tex` 源文件上运行（PDF 编译前）效果更干净；支持 LaTeX 源是计划中的扩展方向
- **阈值调整** — 12 字符适用于 10-12pt 单栏正文；不同字体或栏宽需适当调整

---

## 可扩展方向

欢迎贡献想法，可通过 issues 或 PR 参与：

- 批量模式：一次扫描多个 PDF
- JSON 输出：便于 CI/CD 集成
- LaTeX 源文件支持
- 多栏布局检测
- LLM 驱动的自动改写建议（合并孤行）

---

## 示例 PDF

`test_pdfs/vaswani2017attention.pdf` 为 [Vaswani et al., "Attention Is All You Need", NeurIPS 2017](https://arxiv.org/abs/1706.03762)，仅用于演示目的版权归原作者所有。

---

## 许可

本项目采用 MIT 许可证。详见 [LICENSE](LICENSE)。
