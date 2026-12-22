#!/usr/bin/env python3
"""Deterministic Tier-1 audit script for report Markdown chapters (syntax, links, numbering, units, cross-refs)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Project config: internal git/branch tags & legacy paths that must not leak into the report
BANNED_VERSION_RE = re.compile(r"\b(v8|v9c|v10[abc]|v11a)\b", re.IGNORECASE)
OLD_PATH_RE = re.compile(r"\b(diagrams_v[34]|chapters_v[34])\b")
EMOJI_RE = re.compile(r"[✅❌🚀💡]")
PLACEHOLDER_RE = re.compile(r"\b(TODO|TBD|FIXME|XXX)\b")
DOUBLE_MINUS_RE = re.compile(r"\bgiảm\s+`?-\d")
LATEX_THOUSAND_COMMA_RE = re.compile(r"\b[1-9]\d*\{,\}\d{3}\b")
ISO_SPACE_RE = re.compile(r"\b\d+(?:,\d+)?(?:°C|V|MHz|mW|ns|ps|µm|µW|µs|Gbps|Mbps)\b")
EQ_NUM_RE = re.compile(r"\\qquad\s*\\text\{\((\d+)\.(\d+)\)\}")
VN_DIACRITIC_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)


def _strip_inline_code_and_escaped_dollar(line: str) -> str:
    s = re.sub(r"`[^`]*`", "", line)
    return s.replace(r"\$", "")


def audit_file(md_path: Path) -> tuple[list[str], list[str], set[str], set[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    cited_refs: set[str] = set()
    defined_refs: set[str] = set()

    lines = md_path.read_text(encoding="utf-8").splitlines()
    name = md_path.name
    base_dir = md_path.parent
    is_conclusion = "07_conclusion" in name
    is_references = "08_references" in name

    in_code = False
    in_fenced_math = False
    in_disp_math = False
    fig_nums: list[tuple[int, int, str]] = []
    tbl_nums: list[tuple[int, int, str]] = []
    eq_nums: list[tuple[int, int, str]] = []
    fig_refs: dict[str, int] = {}
    tbl_refs: dict[str, int] = {}
    fig_defs: dict[str, int] = {}
    tbl_defs: dict[str, int] = {}

    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_fenced_math:
                in_fenced_math = False
            elif in_code:
                in_code = False
            elif stripped == "```math":
                in_fenced_math = True
                if is_conclusion:
                    errors.append(f"{name}:{idx}: display equation not allowed in Conclusion chapter")
            else:
                in_code = True
            continue
        if in_fenced_math:
            if re.search(r"\\tag\{", line):
                errors.append(f"{name}:{idx}: '\\tag{{...}}' collapses vertically on GitHub/Chromium MathML (use '\\qquad \\text{{(X.Y)}}')")
            m_eq = EQ_NUM_RE.search(line)
            if m_eq:
                eq_nums.append((int(m_eq.group(1)), int(m_eq.group(2)), f"({m_eq.group(1)}.{m_eq.group(2)})"))
            for tm in re.finditer(r"\\(?:text|textbf|textit|textrm|textsf|texttt|mbox|hbox)\{([^{}]*)\}", line):
                if re.search(r"(?<!\\)_", tm.group(1)):
                    errors.append(f"{name}:{idx}: unescaped '_' inside \\text{{...}} in math block")
            continue
        if in_code:
            continue

        if stripped == "$$":
            in_disp_math = not in_disp_math
            continue
        if in_disp_math:
            if re.search(r"\\tag\{", line):
                errors.append(f"{name}:{idx}: '\\tag{{...}}' collapses vertically on GitHub/Chromium MathML (use '\\qquad \\text{{(X.Y)}}')")
            m_eq = EQ_NUM_RE.search(line)
            if m_eq:
                eq_nums.append((int(m_eq.group(1)), int(m_eq.group(2)), f"({m_eq.group(1)}.{m_eq.group(2)})"))
            continue

        # 1. Leak, placeholder, emoji, em-dash checks
        m_ver = BANNED_VERSION_RE.search(line)
        if m_ver:
            errors.append(f"{name}:{idx}: internal tag '{m_ver.group(0)}' not allowed")
        m_old = OLD_PATH_RE.search(line)
        if m_old:
            errors.append(f"{name}:{idx}: legacy path '{m_old.group(0)}' not allowed")
        m_ph = PLACEHOLDER_RE.search(line)
        if m_ph:
            errors.append(f"{name}:{idx}: unfinished placeholder '{m_ph.group(0)}'")
        m_em = EMOJI_RE.search(line)
        if m_em:
            errors.append(f"{name}:{idx}: decorative emoji '{m_em.group(0)}' not allowed")
        if "—" in line:
            warnings.append(f"{name}:{idx}: em-dash '—' found (prefer comma/colon/parentheses)")

        # 2. Syntax balance ($ / $$ / **) and mechanical math/unit errors
        no_code = _strip_inline_code_and_escaped_dollar(line)
        no_disp = re.sub(r"\$\$.*?\$\$", "", no_code)
        if no_disp.count("$") % 2 != 0:
            errors.append(f"{name}:{idx}: unbalanced '$' math delimiter")
        if no_code.count("**") % 2 != 0:
            errors.append(f"{name}:{idx}: unbalanced '**' bold delimiter")
        if re.search(r"\bum\^?2\b", no_code):
            errors.append(f"{name}:{idx}: ASCII 'um2' used instead of Unicode 'µm²'")
        if DOUBLE_MINUS_RE.search(line):
            errors.append(f"{name}:{idx}: double-negative wording ('giảm -N')")
        if LATEX_THOUSAND_COMMA_RE.search(line):
            errors.append(f"{name}:{idx}: mixed comma thousand separator '{{,}}' (use '.' for thousands)")
        for m_math in re.finditer(r"\$\$[^$\n]+\$\$|\$(?!\$)[^$\n]+\$", no_code):
            if re.search(r"\\([^A-Za-z\s])", m_math.group(0)):
                errors.append(
                    f"{name}:{idx}: punctuation backslash escape inside '$...$'/'$$...$$' breaks GitHub math (use \\lbrace/\\rbrace, backticks, or ```math)"
                )
            if re.search(r"\\tag\{", m_math.group(0)):
                errors.append(f"{name}:{idx}: '\\tag{{...}}' collapses vertically on GitHub/Chromium MathML (use '\\qquad \\text{{(X.Y)}}')")
        for m_iso in ISO_SPACE_RE.finditer(no_code):
            warnings.append(f"{name}:{idx}: missing space before unit in '{m_iso.group(0)}' (ISO 80000)")

        # 3. Headings
        if stripped.startswith("## ") or stripped.startswith("### "):
            if "`" in stripped:
                errors.append(f"{name}:{idx}: backtick in heading: {stripped}")
            if "$" in stripped:
                errors.append(f"{name}:{idx}: '$' in heading: {stripped}")
            if VN_DIACRITIC_RE.search(stripped):
                errors.append(f"{name}:{idx}: Vietnamese diacritic in English heading: {stripped}")

        # 4. Captions
        m_fig = re.match(r"^\*\*(Hình\s+(\d+)\.(\d+))([.:]?)\*\*\s*(.+)$", stripped)
        m_tbl = re.match(r"^\*\*(Bảng\s+([A-Z0-9]+)\.(\d+))([.:]?)\*\*\s*(.+)$", stripped)
        if m_fig:
            lbl, ch, num, _, desc = m_fig.groups()
            fig_nums.append((int(ch), int(num), lbl))
            fig_defs[lbl] = idx
            if "$" in desc or "*" in desc or "`" in desc:
                errors.append(f"{name}:{idx}: '$', '*' or backtick in Figure caption: {stripped}")
            if desc.endswith("."):
                errors.append(f"{name}:{idx}: trailing period in Figure caption: {stripped}")
            if len(desc) > 70:
                warnings.append(f"{name}:{idx}: caption too long ({len(desc)} chars > 70; move metrics/details to prose)")
        if m_tbl:
            lbl, ch, num, _, desc = m_tbl.groups()
            tbl_nums.append((int(ch) if ch.isdigit() else 0, int(num), lbl))
            tbl_defs[lbl] = idx
            if "$" in desc or "*" in desc or "`" in desc:
                errors.append(f"{name}:{idx}: '$', '*' or backtick in Table caption: {stripped}")
            if desc.endswith("."):
                errors.append(f"{name}:{idx}: trailing period in Table caption: {stripped}")
            if len(desc) > 70:
                warnings.append(f"{name}:{idx}: caption too long ({len(desc)} chars > 70; move metrics/details to prose)")

        # 5. Prose citations of Hình / Bảng and Bibliography [n]
        if not m_fig:
            for r in re.findall(r"\bHình\s+\d+\.\d+", line):
                fig_refs.setdefault(r, idx)
        if not m_tbl:
            for r in re.findall(r"\bBảng\s+[A-Z0-9]+\.\d+", line):
                tbl_refs.setdefault(r, idx)

        if is_references:
            m_ref_def = re.match(r"^\[(\d+)\]\s+", stripped)
            if m_ref_def:
                defined_refs.add(m_ref_def.group(1))
        else:
            no_math = re.sub(r"\$[^$]*\$", "", no_disp)
            for r in re.findall(r"(?<![A-Za-z0-9_}\]])\[(\d+)\]", no_math):
                cited_refs.add(r)

        # 6. Images and conclusion layout
        for im in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", line):
            img_path = (base_dir / im).resolve()
            if not img_path.exists():
                errors.append(f"{name}:{idx}: missing image file '{im}'")
            if is_conclusion:
                errors.append(f"{name}:{idx}: figure not allowed in Conclusion chapter")

        if is_conclusion:
            if stripped.startswith("|") and "---" in stripped:
                if idx < 4 or not lines[idx - 4].startswith("**Bảng 7.1.**"):
                    errors.append(f"{name}:{idx}: only the results summary (Bảng 7.1) is allowed in Conclusion")
            if stripped.startswith("$$"):
                errors.append(f"{name}:{idx}: display equation not allowed in Conclusion chapter")

        # 7. Display equation numbering
        m_eq = EQ_NUM_RE.search(line)
        if m_eq:
            eq_nums.append((int(m_eq.group(1)), int(m_eq.group(2)), f"({m_eq.group(1)}.{m_eq.group(2)})"))

    # Sequential numbering from 1 & citation before definition
    for kind, seq in (("Hình", fig_nums), ("Bảng", tbl_nums), ("Phương trình", eq_nums)):
        if seq and seq[0][1] != 1:
            errors.append(f"{name}: {kind} numbering must start at 1 (found {seq[0][2]})")
        for i in range(1, len(seq)):
            if seq[i][0] != seq[i - 1][0] or seq[i][1] != seq[i - 1][1] + 1:
                errors.append(f"{name}: non-contiguous {kind} number: {seq[i-1][2]} -> {seq[i][2]}")
    for lbl, def_ln in fig_defs.items():
        if lbl not in fig_refs:
            errors.append(f"{name}:{def_ln}: uncited {lbl}")
        elif fig_refs[lbl] > def_ln:
            warnings.append(f"{name}:{def_ln}: {lbl} cited (L{fig_refs[lbl]}) AFTER definition")
    for lbl, def_ln in tbl_defs.items():
        if lbl not in tbl_refs:
            errors.append(f"{name}:{def_ln}: uncited {lbl}")
        elif tbl_refs[lbl] > def_ln:
            warnings.append(f"{name}:{def_ln}: {lbl} cited (L{tbl_refs[lbl]}) AFTER definition")

    return errors, warnings, cited_refs, defined_refs


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: audit_chapter.py <chapter.md> [...]")
        return 2

    total_err = 0
    total_warn = 0
    all_cited: set[str] = set()
    all_defined: set[str] = set()
    has_refs_file = False
    has_body_file = False

    for arg in sys.argv[1:]:
        p = Path(arg)
        errs, warns, cited, defined = audit_file(p)
        if "08_references" in p.name:
            has_refs_file = True
            all_defined.update(defined)
        else:
            has_body_file = True
            all_cited.update(cited)

        total_err += len(errs)
        total_warn += len(warns)
        status = "PASS" if not errs and not warns else ("WARN" if not errs else "FAIL")
        print(f"[{status}] {p} | errors={len(errs)} | warnings={len(warns)}")
        for e in errs:
            print(f"  [ERR]  {e}")
        for w in warns:
            print(f"  [WARN] {w}")

    # Cross-file reference consistency check [n] <-> 08_references.md
    if has_refs_file and has_body_file:
        missing_defs = sorted(all_cited - all_defined, key=int)
        uncited_defs = sorted(all_defined - all_cited, key=int)
        for r in missing_defs:
            total_err += 1
            print(f"  [ERR]  cross-ref: citation [{r}] missing in 08_references.md")
        for r in uncited_defs:
            total_warn += 1
            print(f"  [WARN] cross-ref: reference [{r}] in 08_references.md is never cited")

    return 1 if total_err else 0


if __name__ == "__main__":
    raise SystemExit(main())
