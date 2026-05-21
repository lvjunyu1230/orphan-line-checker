# Algorithm Design

## Overview

Orphan Line Checker detects short lines stranded at the end of a paragraph in academic PDFs. The core question is not "is this line short?" but "is this short line a typographical problem, or is it something legitimate?" Answering that requires a series of context-sensitive filters, because a short line can mean many things.

---

## Core Design Principle

**Rule-based over ML-based.** The filters use regular expressions and character-class heuristics. This keeps the tool deterministic, fast, and free of training data requirements. The trade-off is that the rule set must be hand-tuned and maintained as new edge cases surface.

---

## Step-by-Step Pipeline

### Step 1 — Text Extraction

PyPDF2 extracts raw text page by page. Each page becomes a list of lines. No attempt is made to reconstruct paragraphs across page boundaries at this stage; a line is the unit of analysis.

### Step 2 — Candidate Selection

A line becomes a candidate orphan if:

```
0 < len(text.strip()) <= CHAR_THRESHOLD
AND this is not the first line of the page
```

The first-line guard prevents title lines and page-opening sentences from being flagged. The threshold defaults to 12 characters (roughly 2-3 short words), which suits 10-12pt body text in single-column typesetting.

### Step 3 — Filter Chain

Each candidate runs through six filters in sequence. The first match wins:

| Order | Filter | Condition | Action |
|-------|--------|-----------|--------|
| 1 | Hyphen Split | `prev_text.rstrip().endswith('-')` | Classify as `Hyphen` |
| 2 | Formula Line | prev line contains equation markers | Skip |
| 3 | Section Header | current line is ALL-CAPS or matches header patterns | Skip |
| 4 | Reference/Footnote | current line matches citation/volume-page patterns | Skip |
| 5 | Math Fragment | current or prev line contains math expressions | Skip |
| 6 | Caption / Figure | line matches figure/table/stage patterns | Skip |

If none of the above match, the line is classified as a genuine `Orphan`.

---

## Filter Details

### 1. Hyphen Split

Triggered when the previous line ends with a hyphen (`-`). Word-wrapping at the right margin splits a word across two physical lines; the second fragment is typographically expected and not a defect.

```python
prev_stripped.rstrip().endswith('-')
```

### 2. Formula Line (Previous Line Check)

The previous line — not the candidate — is checked for formula characteristics, because text lines that precede a display equation are often short and formula-like. A line is classified as formula if any of the following is true:

- Contains LaTeX equation environment markers (`\begin{equation}`, `\[`, etc.)
- Matches a standalone equation number pattern: `^\(\d+\)\s*$`
- Starts with `where` followed by a variable name (parameter definitions)
- Contains `=` between two alphanumeric expressions
- Has math-symbol density > 30% (ratio of math characters to total characters)
- Matches common formula patterns: `N(μ,σ)`, `log(`, `^`, `sum_`, `max_`, `arg_`

### 3. Section Header

Matches patterns that indicate a section or special heading:

- ALL-CAPS line longer than 3 characters
- Roman numeral headings: `I Introduction`, `IV Related Work`, etc.
- Keywords: `REFERENCES`, `APPENDIX`, `ACKNOWLEDGMENT`, `ABSTRACT`
- Subsection patterns: `Section IV`, `(a)`, `(b)`

### 4. Reference and Footnote

Matches bibliographic fragments that legitimately appear as short lines:

- Volume(Issue):Page pattern: `23(5):2661`
- Page range: `2661-2670`
- DOI fragment: `10.1234`
- Year at line end: `2023.`

The previous-line context is also checked: if the previous line contains journal/publisher names (`IEEE`, `arXiv`, `ACM`, etc.), the current line is likely a reference entry.

### 5. Math Fragment

Detects when the short line is part of a multi-line mathematical expression. Key heuristics:

- Current line ends with `)` — continuation of a parenthetical formula
- Current line starts with `(` and is short — figure/equation reference
- Previous line ends with `,` or `:` and current line has math content
- Both lines contain `=` — formula continuation
- Previous line has formula-introduction phrases: `given by:`, `where`, `defined as:`, `denoted by:`
- Pure Greek letter / math symbol line: `σμπ∑∫√∂∇`
- Single variable with subscript: `σ2`, `μvis`

### 6. Caption and Figure

Matches labeling lines that are intentionally short:

- Figure references: `Fig. 1.`, `Figure 5.`
- Sub-figure markers: `(a)`, `(b)`, `(1)`
- Stage labels: `Stage I`, `Stage II`
- Section cross-references: `(Section IV-A)`
- All-caps flow-diagram labels: `VisualImages`, `HIGH_RECALL`

---

## Trade-offs and Design Decisions

### Why Check the Previous Line?

Many filters inspect the preceding line, not just the candidate itself. This is essential because orphan lines rarely exist in isolation — they inherit context from what precedes them. A short line after a formula is almost certainly a formula fragment; a short line after a hyphen is a hyphen split. Without this context, the false-positive rate becomes unacceptably high.

### Why Not Use NLP or ML?

NLP could theoretically learn paragraph boundaries and semantic coherence. However:

- Academic writing has specialized structures (equations, references, tables) that general-purpose models do not handle well without fine-tuning.
- Rule-based heuristics are transparent: you can audit exactly why a line was skipped or flagged.
- The tool is dependency-free beyond PyPDF2, making it portable and easy to integrate into CI pipelines.

### Why Not Merge Automatically?

The tool reports orphans for human review rather than auto-merging for several reasons:

- "Orphan" is sometimes intentional (e.g., a deliberately short last line for emphasis).
- Automated merging can break LaTeX commands embedded in lines.
- Manual review takes seconds and avoids introducing new errors.

---

## Known Limitations

1. **PDF extraction is lossy.** PyPDF2 extracts text from the rendered PDF, not the source. Hyphenated words are split, special characters may be garbled, and multi-column text may bleed across columns in the extraction. These artifacts directly affect detection accuracy.

2. **Multi-column layout.** Two-column journal formats are common in ACM/IEEE papers. The detector treats each physical text line independently; it has no built-in model of column layout. Intra-column orphans are detected correctly, but extraction artifacts from column boundaries may produce false positives.

3. **Threshold is font-size dependent.** A 12-character threshold works well for 10-12pt body text. At 9pt (common in IEEE transactions tables) or 14pt (presentations), the threshold should be adjusted.

4. **No paragraph boundary detection.** The tool cannot know whether two consecutive lines belong to the same paragraph. This means orphans at the very end of a section (where a heading or page break follows) are not distinguished from mid-paragraph orphans.

5. **Scanned / OCR PDFs.** Image-based PDFs yield no extractable text. The tool will either return empty results or extract garbled nonsense.

---

## Future Extensions

| Extension | Description | Difficulty |
|-----------|-------------|------------|
| LaTeX source mode | Parse `.tex` files directly via regular expressions | Medium |
| JSON output | `--format json` for machine-readable results | Easy |
| Batch mode | Scan all PDFs in a directory | Easy |
| Multi-column detection | Heuristic column-boundary detection | Hard |
| Auto-rewrite | Call LLM API to propose merged sentences | Medium |
| GUI | Simple web-based or desktop interface | Medium |
