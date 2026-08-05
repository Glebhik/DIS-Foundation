#!/usr/bin/env python3
"""
DIS Group — Amadeus Partner Package PDF Generator

Generates the final Amadeus partner documents from the current V2 sources.
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import markdown
from xhtml2pdf import pisa


PROJECT_ROOT = Path(__file__).resolve().parents[3]
PARTNERS_DIR = PROJECT_ROOT / "partners"
V2_DIR = PARTNERS_DIR / "v2"
AMADEUS_DIR = PARTNERS_DIR / "amadeus"
OUTPUT_DIR = AMADEUS_DIR / "final"

DOCUMENTS = [
    (
        V2_DIR / "COMPANY_PROFILE_V2.md",
        OUTPUT_DIR / "00_DIS_Group_Company_Profile.pdf",
        "standard",
    ),
    (
        AMADEUS_DIR / "COVER_LETTER.md",
        OUTPUT_DIR / "01_Amadeus_Cover_Letter.pdf",
        "letter",
    ),
    (
        V2_DIR / "EXECUTIVE_ONE_PAGER_V2.md",
        OUTPUT_DIR / "02_DIS_Group_Executive_One_Pager.pdf",
        "one-pager",
    ),
    (
        V2_DIR / "TECHNICAL_OVERVIEW.md",
        OUTPUT_DIR / "04_DIS_Travel_Technical_Overview.pdf",
        "standard",
    ),
]


CSS = """
@page {
    size: A4;
    margin: 1.55cm 2.0cm 1.75cm 2.0cm;
}

* {
    font-family: Helvetica, Arial, sans-serif;
    box-sizing: border-box;
}

body {
    color: #172033;
    font-size: 10.2pt;
    line-height: 1.45;
}

body.one-pager {
    font-size: 9.1pt;
    line-height: 1.28;
}

body.one-pager h1 {
    font-size: 18pt;
    margin-top: 0.18cm;
    margin-bottom: 0.18cm;
}

body.one-pager h2 {
    font-size: 11.5pt;
    margin-top: 0.24cm;
    margin-bottom: 0.10cm;
}

body.one-pager h3 {
    font-size: 9.8pt;
    margin-top: 0.16cm;
    margin-bottom: 0.06cm;
}

body.one-pager p {
    margin-top: 0.04cm;
    margin-bottom: 0.11cm;
}

body.one-pager ul,
body.one-pager ol {
    margin-top: 0.04cm;
    margin-bottom: 0.12cm;
}

body.one-pager li {
    margin-bottom: 0.04cm;
}

h1 {
    color: #0E2C54;
    font-size: 20pt;
    font-weight: bold;
    margin-top: 0.35cm;
    margin-bottom: 0.25cm;
    padding-bottom: 0.12cm;
    border-bottom: 2pt solid #0E2C54;
}

h2 {
    color: #0E2C54;
    font-size: 13.5pt;
    font-weight: bold;
    margin-top: 0.42cm;
    margin-bottom: 0.16cm;
    padding-bottom: 0.08cm;
    border-bottom: 0.6pt solid #D8E1EC;
}

h3 {
    color: #1E4F88;
    font-size: 10.8pt;
    font-weight: bold;
    margin-top: 0.26cm;
    margin-bottom: 0.10cm;
}

h4 {
    color: #374151;
    font-size: 9.8pt;
    font-weight: bold;
    margin-top: 0.20cm;
    margin-bottom: 0.08cm;
}

p {
    margin-top: 0.07cm;
    margin-bottom: 0.20cm;
    orphans: 2;
    widows: 2;
}

strong {
    color: #111827;
    font-weight: bold;
}

em {
    color: #566277;
}

hr {
    border: none;
    border-top: 0.7pt solid #D8E1EC;
    margin: 0.30cm 0;
}

ul,
ol {
    margin: 0.08cm 0 0.22cm 0.42cm;
    padding-left: 0.34cm;
}

li {
    margin-bottom: 0.08cm;
    line-height: 1.38;
}

blockquote {
    margin: 0.25cm 0;
    padding: 0.18cm 0.32cm;
    border-left: 3pt solid #2563EB;
    background-color: #F2F7FD;
    color: #243B5A;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin: 0.22cm 0;
    font-size: 8.7pt;
}

th {
    padding: 0.13cm 0.16cm;
    background-color: #0E2C54;
    color: #FFFFFF;
    border: 0.5pt solid #284A72;
    text-align: left;
}

td {
    padding: 0.12cm 0.16cm;
    border: 0.5pt solid #D8E1EC;
    vertical-align: top;
    line-height: 1.3;
}

code {
    font-family: Courier, monospace;
    font-size: 8.7pt;
    background-color: #F2F4F7;
}

pre {
    padding: 0.22cm;
    background-color: #F2F4F7;
    border-left: 3pt solid #2563EB;
    font-family: Courier, monospace;
    font-size: 8.2pt;
    white-space: pre-wrap;
}

.document-header {
    width: 100%;
    margin-bottom: 0.34cm;
    padding-bottom: 0.16cm;
    border-bottom: 2pt solid #0E2C54;
}

.document-header td {
    border: none;
    padding: 0;
    background-color: #FFFFFF;
}

.brand-name {
    color: #0E2C54;
    font-size: 14pt;
    font-weight: bold;
}

.document-meta {
    color: #7A8597;
    font-size: 7.6pt;
    text-align: right;
}

.document-footer {
    margin-top: 0.70cm;
    padding-top: 0.14cm;
    border-top: 0.5pt solid #D8E1EC;
    color: #8993A3;
    font-size: 7.2pt;
    text-align: center;
}
"""


UNICODE_MAP = {
    "✅": "✓",
    "🔄": "›",
    "📋": "▪",
    "▸": "›",
    "→": "→",
    "↑": "↑",
    "✗": "×",
    "—": "—",
    "–": "–",
    "’": "'",
    "‘": "'",
    "“": '"',
    "”": '"',
}


def normalise_markdown(text: str) -> str:
    """Clean Markdown before conversion."""

    text = text.replace("\r\n", "\n")

    for old, new in UNICODE_MAP.items():
        text = text.replace(old, new)

    # Convert decorative bullet symbols into real Markdown lists.
    text = re.sub(r"(?m)^[ \t]*[•▪]\s+", "- ", text)

    # Remove internal metadata lines.
    text = re.sub(
        r"(?mi)^\*(owner|status|last updated):.*?\*\s*$",
        "",
        text,
    )

    # Remove accidental duplicate heading immediately followed by
    # the same plain-text label.
    lines = text.splitlines()
    cleaned: list[str] = []
    previous_heading: str | None = None

    for line in lines:
        stripped = line.strip()

        heading_match = re.match(r"^#{1,6}\s+(.+?)\s*$", stripped)

        if heading_match:
            heading = heading_match.group(1).strip().lower()

            if previous_heading == heading:
                continue

            previous_heading = heading
            cleaned.append(line)
            continue

        if (
            previous_heading
            and stripped
            and stripped.lower() == previous_heading
        ):
            continue

        if stripped:
            previous_heading = None

        cleaned.append(line)

    text = "\n".join(cleaned)

    # Collapse excessive blank lines.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip() + "\n"


def markdown_to_html(
    markdown_text: str,
    document_title: str,
    document_type: str,
) -> str:
    markdown_text = normalise_markdown(markdown_text)

    body_html = markdown.markdown(
        markdown_text,
        extensions=[
            "tables",
            "fenced_code",
            "attr_list",
            "def_list",
            "sane_lists",
        ],
    )

    safe_title = html.escape(document_title)
    body_class = "one-pager" if document_type == "one-pager" else "standard"

    header = """
<table class="document-header">
    <tr>
        <td class="brand-name">DIS GROUP</td>
        <td class="document-meta">
            AMADEUS PARTNER PACKAGE &nbsp;|&nbsp; VERSION 2.0<br>
            CONFIDENTIAL &nbsp;|&nbsp; AUGUST 2026
        </td>
    </tr>
</table>
"""

    footer = """
<div class="document-footer">
    DIS Group &nbsp;|&nbsp; Prepared for Amadeus partnership discussion
    &nbsp;|&nbsp; partners@disgroup.ie &nbsp;|&nbsp; disgroup.ie
</div>
"""

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{safe_title}</title>
    <style>{CSS}</style>
</head>
<body class="{body_class}">
    {header}
    {body_html}
    {footer}
</body>
</html>
"""


def convert_document(
    markdown_path: Path,
    pdf_path: Path,
    document_type: str,
) -> bool:
    if not markdown_path.exists():
        print(f"  ERROR: source file not found: {markdown_path}")
        return False

    markdown_content = markdown_path.read_text(encoding="utf-8")

    title = (
        markdown_path.stem
        .replace("_V2", "")
        .replace("_", " ")
        .title()
    )

    html_content = markdown_to_html(
        markdown_content,
        title,
        document_type,
    )

    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    with pdf_path.open("wb") as output_file:
        result = pisa.CreatePDF(
            src=html_content,
            dest=output_file,
            encoding="UTF-8",
        )

    if result.err:
        print(f"  ERROR: PDF generation returned {result.err} error(s)")
        return False

    print(f"  OK: {pdf_path.name}")
    return True


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    errors = 0

    for source, destination, document_type in DOCUMENTS:
        print(f"Converting {source.relative_to(PROJECT_ROOT)} ...")

        if not convert_document(source, destination, document_type):
            errors += 1

    if errors:
        print(f"\nGeneration finished with {errors} error(s).")
        return 1

    print(f"\nAll Amadeus PDFs generated in:")
    print(OUTPUT_DIR)
    return 0


if __name__ == "__main__":
    sys.exit(main())
