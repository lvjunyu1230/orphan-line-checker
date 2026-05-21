#!/usr/bin/env python3
"""Detect orphan lines (lines with <=N chars at paragraph end) in PDF.
Filters out formula-related content."""

import argparse
import re
from pathlib import Path

try:
    from PyPDF2 import PdfReader
except ImportError:
    print("Error: PyPDF2 is not installed. Run: pip install -r requirements.txt")
    raise

PDF_PATH = './test_pdfs/vaswani2017attention.pdf'
CHAR_THRESHOLD = 12


def extract_text_by_page(pdf_path):
    reader = PdfReader(pdf_path)
    pages_text = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        pages_text.append({'page_num': i + 1, 'text': text})
    return pages_text


def split_into_lines(pages_text):
    all_lines = []
    for page in pages_text:
        lines = page['text'].split('\n')
        for line in lines:
            all_lines.append({'text': line, 'page': page['page_num']})
    return all_lines


def is_formula_line(text):
    text_stripped = text.strip()
    if not text_stripped:
        return False

    if re.search(r'\(Section\s+[IVX]+\s*[-]?\s*[A-Z]?\)', text_stripped, re.IGNORECASE):
        return False
    if re.search(r'\(Fig(ure)?\s+\d+\)', text_stripped, re.IGNORECASE):
        return False

    if re.search(r'\\begin\{(equation|align|displaymath)\}', text_stripped, re.IGNORECASE):
        return True
    if re.search(r'\\\[|\\\]', text_stripped):
        return True

    if re.match(r'^\s*\(\d+\)\s*$', text_stripped):
        return True

    if re.match(r'^where\s+[a-zA-Z]', text_stripped):
        return True

    math_chars = len(re.findall(r'[=()+\-*/<>≤≥∑∫√∂∇σμπ∫µνθαβγδ∇←→↑↓⇔⇑⇓Θ∇]', text_stripped))
    total_chars = len(text_stripped)

    if total_chars > 0 and math_chars / total_chars > 0.3:
        return True

    if re.search(r'[a-zA-Z]\s*[=±≤≥]\s*[a-zA-Z0-9(]', text_stripped):
        return True

    formula_patterns = [
        r'N\s*\(\s*[μσ]',
        r'log\s*\(',
        r'\^\s*[\{\(]',
        r'sum_|max_|min_|arg_',
    ]

    for pattern in formula_patterns:
        if re.search(pattern, text_stripped):
            return True

    return False


def is_header_line(text):
    text_stripped = text.strip()

    if text_stripped.isupper() and len(text_stripped) > 3:
        return True

    special_patterns = [
        r'^(TABLE|I{1,4}|IV|V|VI|VII|VIII|IX|X)\s+[A-Z]',
        r'^REFERENCES$',
        r'^APPENDIX',
        r'^ACKNOWLEDGMENT',
        r'^ABSTRACT',
        r'^Section\s+[IVX]+',
        r'^\([a-z]\)\s*$',
    ]

    for pattern in special_patterns:
        if re.match(pattern, text_stripped, re.IGNORECASE):
            return True

    return False


def is_reference_line(text, prev_text):
    if re.search(r'(IEEE|Transactions|Letters|arXiv|Conference|Journal|ACM)', prev_text):
        return True
    if re.match(r'^\d{4}\.?$', text.strip()):
        return True
    if re.search(r'10\.\d{4}', text.strip()):
        return True
    if re.match(r'^\d+\(\d+\):\d+', text.strip()):
        return True
    if re.match(r'^\d+\(\d+\):\d+,\s*\d{4}\.?$', text.strip()):
        return True
    if re.match(r'^\d+-\d+$', text.strip()):
        return True
    return False


def is_math_fragment(text, prev_text):
    text_stripped = text.strip()
    prev_stripped = prev_text.strip()

    if text_stripped.endswith(')'):
        return True

    if re.search(r'\),\s*[:a-zA-Z]', text_stripped):
        return True

    if text_stripped.startswith('(') and len(text_stripped) < 20:
        return True

    if re.search(r'[,:]$', prev_stripped):
        if re.search(r'[a-zA-Z][0-9]*', text_stripped) or re.search(r'[=]', text_stripped):
            return True

    if '=' in text_stripped and '=' in prev_stripped:
        return True

    formula_intro_patterns = [
        r'given\s+by\s*[:\(]',
        r'\bwhere\s+',
        r'\bdefined\s+as\s*[:\(]',
        r'\bequals\s*[:\(]',
        r'\bdenoted\s+by\s*[:\(]',
        r'\bby\s*:\s*$',
        r'\bare\s*:\s*$',
        r'\bserves\s*[:\(]',
    ]
    for pattern in formula_intro_patterns:
        if re.search(pattern, prev_stripped, re.IGNORECASE):
            return True

    if re.match(r'^[a-zA-Z][a-zA-Z0-9]*\s*=', text_stripped):
        return True

    if re.match(r'^[σμπ∑∫√∂∇△∆≤≥±→←↑↓⇔⇑⇓µνθαβγδΘ∇0-9−]+$', text_stripped):
        return True

    if re.match(r'^[σμπµ][a-zA-Z0-9]+$', text_stripped):
        return True

    return False


def is_hyphen_split(text, prev_text):
    prev_stripped = prev_text.rstrip()
    return prev_stripped.endswith('-')


def is_caption_or_figure(text, prev_text):
    text_stripped = text.strip()
    prev_stripped = prev_text.strip()

    if re.match(r'^(Fig|Figure)\.\s*\d', text_stripped, re.IGNORECASE):
        return True

    if re.match(r'^\([a-zA-Z0-9]\)\s+', text_stripped):
        return True

    if re.match(r'^Stage\s+[IVX\d]+', text_stripped, re.IGNORECASE):
        return True

    if re.match(r'^\(Section\s+[IVX]+\s*[-]?\s*[A-Z]?\)', text_stripped, re.IGNORECASE):
        return True

    if prev_stripped.endswith('Stage') and text_stripped and text_stripped[0].isupper():
        return True

    if (text_stripped.isupper() and
        len(text_stripped) > 0 and
        len(text_stripped) < 30 and
        ('_' in text_stripped or
         (text_stripped[0].isupper() and ' ' not in text_stripped))):
        return True

    return False


def detect_orphan_lines(lines, threshold=10):
    orphan_lines = []

    for i in range(len(lines)):
        line = lines[i]
        text = line['text'].strip()
        clean = re.sub(r'[^\w]', '', text)

        if 0 < len(text) <= threshold and i > 0:
            prev_text = lines[i - 1]['text'].strip()
            prev_clean = re.sub(r'[^\w]', '', prev_text)

            if len(prev_clean) <= threshold:
                continue

            if is_hyphen_split(text, prev_text):
                orphan_lines.append({
                    'line_num': i + 1,
                    'page': line['page'],
                    'orphan_text': text,
                    'char_count': len(text),
                    'prev_line': prev_text,
                    'type': ['Hyphen']
                })
                continue

            if is_formula_line(prev_text):
                continue

            if is_header_line(text):
                continue

            if is_reference_line(text, prev_text):
                continue

            if is_math_fragment(text, prev_text):
                continue

            if is_caption_or_figure(text, prev_text):
                continue

            orphan_lines.append({
                'line_num': i + 1,
                'page': line['page'],
                'orphan_text': text,
                'char_count': len(text),
                'prev_line': prev_text,
                'type': ['Orphan']
            })

    return orphan_lines


def print_table(orphans):
    print(f"\n{'#':<3} {'Pg':<3} {'Ln':<4} {'Ch':<3} {'Type':<8} Orphan Text")
    print("-" * 80)

    for i, orphan in enumerate(orphans):
        orphan_type = ','.join(orphan['type'])
        orphan_text = orphan['orphan_text']
        print(f"{i+1:<3} {orphan['page']:<3} {orphan['line_num']:<4} {orphan['char_count']:<3} {orphan_type:<8} {orphan_text}")

    print("\n" + "=" * 80)
    print("PREVIOUS LINE (for each orphan)")
    print("=" * 80)

    for i, orphan in enumerate(orphans):
        print(f"\n[{i+1}] Line {orphan['line_num']} (Page {orphan['page']}):")
        print(f"    Previous: \"{orphan['prev_line']}\"")


def main():
    parser = argparse.ArgumentParser(
        description='Orphan Line Checker — detect orphan lines in academic PDFs'
    )
    parser.add_argument(
        '--pdf',
        default=PDF_PATH,
        help=f'Path to the target PDF file (default: {PDF_PATH})'
    )
    parser.add_argument(
        '--threshold',
        type=int,
        default=CHAR_THRESHOLD,
        help=f'Max character count for orphan detection (default: {CHAR_THRESHOLD})'
    )
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        print(f"Error: PDF not found: {pdf_path}")
        print("Run with --pdf path/to/your_paper.pdf")
        return

    print("=" * 90)
    print("ORPHAN LINE DETECTION REPORT")
    print("=" * 90)

    pages = extract_text_by_page(str(pdf_path))
    lines = split_into_lines(pages)
    orphans = detect_orphan_lines(lines, args.threshold)

    print(f"\nPDF: {pdf_path.resolve()}")
    print(f"Threshold: {args.threshold} chars")
    print(f"Total Pages: {len(pages)}")
    print(f"Total Lines: {len(lines)}")
    print(f"Orphan Lines Found: {len(orphans)}")

    if orphans:
        print_table(orphans)
    else:
        print("\nNo orphan lines found.")


if __name__ == '__main__':
    main()
