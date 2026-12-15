#!/usr/bin/env python3
"""Render HUST-calibrated A4 preview PDF (exact margins & Times New Roman 13pt) to verify page count >= 60."""

from __future__ import annotations

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

REPORT_DIR = Path(__file__).resolve().parent.parent
CHAP_DIR = REPORT_DIR / "chapters"
PDF_OUT = REPORT_DIR / "Bao_cao_BTL_VLSI_Viterbi_Decoder_preview.pdf"


def _render_simple_math(md_text: str) -> str:
    # Convert display math $$...$$ and inline $...$ to readable HTML italics for accurate height measurement
    def repl_disp(m):
        body = html.escape(m.group(1).strip())
        return f'<div class="eq-block"><i>{body}</i></div>'

    def repl_inl(m):
        body = html.escape(m.group(1).strip())
        return f'<span class="eq-inline"><i>{body}</i></span>'

    s = re.sub(r"\$\$(.*?)\$\$", repl_disp, md_text, flags=re.DOTALL)
    s = re.sub(r"\$(?!\$)([^\$\n]+?)\$", repl_inl, s)
    return s


def main() -> None:
    sections_html = []

    front_titles = [
        "TRANG BÌA (BÁO CÁO BÀI TẬP LỚN THIẾT KẾ VLSI)",
        "LỜI CẢM ƠN",
        "MỤC LỤC",
        "DANH MỤC HÌNH VẼ",
        "DANH MỤC BẢNG BIỂU",
    ]
    for ft in front_titles:
        sections_html.append(f'<div class="front-page"><h2>{ft}</h2></div>')

    for p in sorted(CHAP_DIR.glob("*.md")):
        numbered = not p.name.startswith("00_") and "reference" not in p.name.lower()
        txt = p.read_text(encoding="utf-8")
        # Resolve relative diagram paths to absolute file:// URLs
        txt = txt.replace("](../diagrams/", f"](file://{(REPORT_DIR / 'diagrams').resolve()}/")
        if numbered:
            txt = re.sub(r"^# (.*)$", lambda m: f"# CHƯƠNG {m.group(1)}", txt, count=1, flags=re.MULTILINE)
        txt = _render_simple_math(txt)
        body = markdown.markdown(txt, extensions=["tables", "fenced_code"])
        sections_html.append(f'<div class="chapter">{body}</div>')

    full_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<style>
@page {{
  size: A4;
  margin: 2.0cm 2.5cm 2.0cm 3.5cm;
}}
body {{
  font-family: "Times New Roman", "Liberation Serif", Georgia, serif;
  font-size: 13pt;
  line-height: 1.15;
  color: #000;
  text-align: justify;
}}
.front-page {{
  page-break-after: always;
  text-align: center;
  padding-top: 8cm;
}}
.chapter {{
  page-break-before: always;
}}
h1 {{
  font-size: 14pt;
  font-weight: bold;
  text-align: center;
  text-transform: uppercase;
  margin-top: 6pt;
  margin-bottom: 12pt;
}}
h2 {{
  font-size: 13pt;
  font-weight: bold;
  margin-top: 10pt;
  margin-bottom: 4pt;
}}
h3 {{
  font-size: 13pt;
  font-weight: bold;
  font-style: italic;
  margin-top: 8pt;
  margin-bottom: 3pt;
}}
p {{
  margin-top: 3pt;
  margin-bottom: 4pt;
}}
img {{
  display: block;
  margin: 8pt auto 3pt auto;
  width: 14.2cm;
  max-width: 15.0cm;
  height: auto;
}}
table {{
  width: 100%;
  border-collapse: collapse;
  margin: 6pt 0 10pt 0;
  font-size: 11pt;
}}
th, td {{
  border: 0.6pt solid #666;
  padding: 3pt 5pt;
  text-align: left;
}}
th {{
  background: #E8EEF5;
  text-align: center;
}}
.eq-block {{
  text-align: center;
  margin: 6pt 0;
  font-size: 12.5pt;
}}
pre {{
  background: #F8FAFC;
  border: 0.6pt solid #CBD5E1;
  padding: 6pt;
  font-family: "Liberation Mono", Consolas, monospace;
  font-size: 9.5pt;
  white-space: pre-wrap;
}}
code {{
  font-family: "Liberation Mono", Consolas, monospace;
  font-size: 11.5pt;
}}
</style>
</head>
<body>
{"".join(sections_html)}
</body>
</html>"""

    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(full_html)
        tmp_path = Path(tmp.name)

    try:
        subprocess.run(
            [
                "google-chrome",
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--print-to-pdf={PDF_OUT}",
                f"file://{tmp_path}",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    finally:
        tmp_path.unlink(missing_ok=True)

    info = subprocess.check_output(["pdfinfo", str(PDF_OUT)], text=True)
    for line in info.splitlines():
        if line.startswith("Pages:"):
            print(line)


if __name__ == "__main__":
    main()
