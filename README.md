# Orphan Line Checker

Detect orphan lines — short lines (usually 1-3 words) stranded at the end of a paragraph — in academic PDF manuscripts. Helps authors and journal editors catch typographical issues before submission.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

---

## Features

- **Configurable threshold** — set the maximum character count for orphan detection (default: 12)
- **Smart filtering** — automatically skips formula lines, section headers, figure captions, references, footnotes, and hyphen-splits
- **Context-aware output** — shows each orphan line alongside its preceding line so you can decide whether to merge
- **Classification** — categorizes findings as `Orphan` (genuine orphan) or `Hyphen` (caused by word-wrapping)
- **Zero dependencies beyond PyPDF2** — lightweight and easy to install

---

## Installation

```bash
pip install -r requirements.txt
```

Requires Python 3.8 or later.

---

## Quick Start

Clone the repository and run with default settings (uses the bundled sample PDF):

```bash
git clone https://github.com/yourusername/orphan-line-checker.git
cd orphan-line-checker
python detect_orphan.py
```

---

## Usage

```bash
python detect_orphan.py --pdf path/to/your_paper.pdf --threshold 12
```

| Argument     | Description                                      | Default                              |
|--------------|--------------------------------------------------|--------------------------------------|
| `--pdf`      | Path to the target PDF file                      | `./test_pdfs/vaswani2017attention.pdf` |
| `--threshold`| Max character count for orphan detection (chars) | `12`                                 |

---

## Configuration

Edit the top of `detect_orphan.py` to change defaults permanently:

```python
PDF_PATH = './test_pdfs/vaswani2017attention.pdf'  # target PDF
CHAR_THRESHOLD = 12                                 # orphan threshold in chars
```

---

## Output Format

The script prints:

1. **Summary** — PDF path, threshold, total pages, total lines, orphan count
2. **Orphan table** — index, page, line number, character count, type, orphan text
3. **Previous-line context** — the line preceding each orphan, for manual review

**Type meanings:**

| Type    | Description                                              |
|---------|----------------------------------------------------------|
| `Orphan` | Genuine orphan line; review and decide whether to merge |
| `Hyphen` | Caused by a hyphenated word split at line end            |

---

## Algorithm Overview

The detector applies six successive filters to each short line (length <= threshold):

```
Short line found?
    │
    ├─ Is previous line hyphen-split?      → Hyphen  ✓
    │
    ├─ Is previous line a formula?         → Skip    ✓
    │
    ├─ Is current line a section header?   → Skip    ✓
    │
    ├─ Is current line a reference/footnote? → Skip  ✓
    │
    ├─ Is current line a math fragment?    → Skip    ✓
    │
    └─ Is current line a figure caption?   → Skip    ✓
                                             ↓
                                       Orphan  ✓
```

See [docs/algorithm.md](docs/algorithm.md) for a detailed discussion of the design rationale, trade-offs, and known limitations.

---

## Known Limitations

- **PDF extraction quality** — results depend on the text extraction accuracy of PyPDF2; scanned/image-based PDFs yield poor results
- **Multi-column layouts** — two-column papers are not yet specially handled; intra-column orphan logic works but cross-column bleed-through may produce noise
- **LaTeX source** — running on the LaTeX `.tex` source directly (before PDF compilation) would give cleaner results; a LaTeX-native mode is a planned extension
- **Threshold tuning** — 12 characters works well for 10-12pt body text in single-column; adjust for different fonts or column widths

---

## Contributing

Ideas for extension are welcome. See the issues tab or feel free to open a PR for:

- Batch mode: scan multiple PDFs at once
- JSON output for CI/CD integration
- LaTeX source file support
- Multi-column layout detection
- LLM-powered auto-rewrite suggestions (merge orphans)

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

## Chinese Version

For Chinese documentation, see [README_zh.md](README_zh.md).
