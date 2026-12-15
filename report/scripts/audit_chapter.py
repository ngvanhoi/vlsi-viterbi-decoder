#!/usr/bin/env python3
"""Automated per-chapter audit script for v4 Markdown chapters against spec rules & rubric."""

from __future__ import annotations

import re
import sys
from pathlib import Path

BANNED_VERSION_RE = re.compile(r"\b(v8|v9c|v10[abc]|v11a)\b", re.IGNORECASE)
BANNED_TERMS: list[tuple[str, re.Pattern[str], str]] = [
    ("phân khối", re.compile(r"\bphân\s+khối\b", re.IGNORECASE), "Dùng 'khối' / 'khối con'"),
    ("đường sống sót", re.compile(r"\bđường\s+sống\s+sót\b", re.IGNORECASE), "Dùng 'survivor path'"),
    ("quyết định cứng", re.compile(r"\bquyết\s+định\s+cứng\b", re.IGNORECASE), "Dùng 'hard-decision'"),
    ("mức đỉnh", re.compile(r"\bmức\s+đỉnh\b", re.IGNORECASE), "Tránh dịch máy từ top-level"),
    ("dịch xuất / dịch lưu", re.compile(r"\bdịch\s+(?:xuất|lưu)\b", re.IGNORECASE), "Dùng 'trích' / 'cập nhật'"),
    ("thư viện công nghệ PDK", re.compile(r"\bthư\s+viện\s+công\s+nghệ\s+PDK\b", re.IGNORECASE), "Tách rõ 'bộ PDK và thư viện standard cell'"),
    ("Power VCD", re.compile(r"\bPower\s+VCD\b"), "Dùng 'phân tích công suất theo VCD'"),
    ("đặt – đi dây", re.compile(r"đặt\s*[–-]\s*đi\s+dây", re.IGNORECASE), "Dùng 'đặt và đi dây (Place & Route)'"),
    ("cấu trúc cánh bướm", re.compile(r"\bcấu\s+trúc\s+cánh\s+bướm\b", re.IGNORECASE), "Dùng 'lưới trellis' hoặc bỏ trước Chương 3"),
    ("PM cực tiểu", re.compile(r"\bPM[`']?\s*cực\s+tiểu\b", re.IGNORECASE), "Dùng 'PM nhỏ nhất'"),
    ("thời gian mở chốt", re.compile(r"\bthời\s+gian\s+mở\s+chốt\b", re.IGNORECASE), "Dùng 'Clock-to-Q'"),
    ("hành vi tiền định", re.compile(r"\bhành\s+vi\s+tiền\s+định\b", re.IGNORECASE), "Dùng 'deterministic' / 'xác định'"),
]
INFLATED_OR_VAGUE: list[tuple[str, re.Pattern[str]]] = [
    ("chuẩn công nghiệp", re.compile(r"\bchuẩn\s+công\s+nghiệp\b", re.IGNORECASE)),
    ("chặt chẽ", re.compile(r"\bchặt\s+chẽ\b", re.IGNORECASE)),
    ("tuyệt đối", re.compile(r"\btuyệt\s+đối\b", re.IGNORECASE)),
    ("hoàn hảo", re.compile(r"\bhoàn\s+hảo\b", re.IGNORECASE)),
    ("tốc độ cao", re.compile(r"\btốc\s+độ\s+cao\b", re.IGNORECASE)),
    ("đủ lớn", re.compile(r"\bđủ\s+lớn\b", re.IGNORECASE)),
    ("xấp xỉ", re.compile(r"\bxấp\s+xỉ\b", re.IGNORECASE)),
]
VN_DIACRITIC_RE = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.IGNORECASE)


def audit_file(md_path: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    lines = md_path.read_text(encoding="utf-8").splitlines()
    name = md_path.name
    base_dir = md_path.parent
    is_conclusion = "07_conclusion" in name
    is_overview = "01_overview" in name
    is_theory = "02_theory_and_flow" in name

    in_code = False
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
            in_code = not in_code
            continue
        if in_code:
            continue

        # 1. Internal git tags
        m_ver = BANNED_VERSION_RE.search(line)
        if m_ver:
            errors.append(f"{name}:{idx}: C7 banned internal tag '{m_ver.group(0)}'")

        # 2. Headings checks
        if stripped.startswith("## ") or stripped.startswith("### "):
            if "`" in stripped:
                errors.append(f"{name}:{idx}: C6 backtick in heading: {stripped}")
            if "$" in stripped:
                errors.append(f"{name}:{idx}: C6 '$' math in heading: {stripped}")
            if VN_DIACRITIC_RE.search(stripped):
                errors.append(f"{name}:{idx}: C6 Vietnamese diacritic in English heading: {stripped}")

        # 3. Captions checks
        m_fig = re.match(r"^\*\*(Hình\s+(\d+)\.(\d+))([.:]?)\*\*\s*(.+)$", stripped)
        m_tbl = re.match(r"^\*\*(Bảng\s+([A-Z0-9]+)\.(\d+))([.:]?)\*\*\s*(.+)$", stripped)
        if m_fig:
            lbl, ch, num, _, desc = m_fig.groups()
            fig_nums.append((int(ch), int(num), lbl))
            fig_defs[lbl] = idx
            if "$" in desc or "*" in desc:
                errors.append(f"{name}:{idx}: C6 '$' or '*' in Figure caption: {stripped}")
            if desc.endswith("."):
                errors.append(f"{name}:{idx}: C6 trailing period in Figure caption: {stripped}")
        if m_tbl:
            lbl, ch, num, _, desc = m_tbl.groups()
            tbl_nums.append((int(ch) if ch.isdigit() else 0, int(num), lbl))
            tbl_defs[lbl] = idx
            if "$" in desc or "*" in desc:
                errors.append(f"{name}:{idx}: C6 '$' or '*' in Table caption: {stripped}")
            if desc.endswith("."):
                errors.append(f"{name}:{idx}: C6 trailing period in Table caption: {stripped}")

        # 4. References to Hình / Bảng in prose (exclude caption line itself)
        if not m_fig:
            for r in re.findall(r"\bHình\s+\d+\.\d+", line):
                fig_refs.setdefault(r, idx)
        if not m_tbl:
            for r in re.findall(r"\bBảng\s+[A-Z0-9]+\.\d+", line):
                tbl_refs.setdefault(r, idx)

        # 5. Image links
        for im in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", line):
            img_path = (base_dir / im).resolve()
            if not img_path.exists():
                errors.append(f"{name}:{idx}: C6 missing image file '{im}'")
            if is_conclusion:
                errors.append(f"{name}:{idx}: C6 figure not allowed in Conclusion chapter")

        # 6. Tables & equations disallowed in Conclusion
        if is_conclusion:
            if stripped.startswith("|") and "---" in stripped:
                errors.append(f"{name}:{idx}: C6 table not allowed in Conclusion chapter")
            if stripped.startswith("$$"):
                errors.append(f"{name}:{idx}: C6 display equation not allowed in Conclusion chapter")

        # 7. Display equation numbering
        m_eq = re.search(r"\\tag\{(\d+)\.(\d+)\}", line)
        if m_eq:
            eq_nums.append((int(m_eq.group(1)), int(m_eq.group(2)), f"({m_eq.group(1)}.{m_eq.group(2)})"))

        # 8. Terminology & vague words
        for label, pat, fix in BANNED_TERMS:
            if pat.search(line):
                errors.append(f"{name}:{idx}: C6 banned term '{label}' -> {fix}")
        for label, pat in INFLATED_OR_VAGUE:
            if pat.search(line):
                warnings.append(f"{name}:{idx}: C6 vague/inflated wording '{label}'")

        # 9. ASCII unit um2 outside LaTeX \text{...} or code
        if re.search(r"\bum2\b", line):
            errors.append(f"{name}:{idx}: C6 ASCII 'um2' used instead of Unicode 'µm²'")

        # 10. Long run-on sentences in prose lines
        if stripped and not stripped.startswith(("#", "|", "![", "**Hình", "**Bảng", "$$", ">", "*", "-")):
            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", stripped) if s.strip()]
            for s in sents:
                wc = len(s.split())
                if wc > 75:
                    warnings.append(f"{name}:{idx}: C6 long sentence ({wc} words > 75): '{s[:70]}...'")

    # Sequential numbering & citation before definition
    for kind, seq in (("Hình", fig_nums), ("Bảng", tbl_nums), ("Phương trình", eq_nums)):
        for i in range(1, len(seq)):
            if seq[i][:2] <= seq[i - 1][:2] and seq[i][0] == seq[i - 1][0]:
                errors.append(f"{name}: C6 non-increasing {kind} number: {seq[i-1][2]} -> {seq[i][2]}")
    for lbl, def_ln in fig_defs.items():
        if lbl not in fig_refs:
            errors.append(f"{name}:{def_ln}: C6 uncited {lbl}")
        elif fig_refs[lbl] > def_ln:
            warnings.append(f"{name}:{def_ln}: C2 {lbl} cited (L{fig_refs[lbl]}) AFTER figure")
    for lbl, def_ln in tbl_defs.items():
        if lbl not in tbl_refs:
            errors.append(f"{name}:{def_ln}: C6 uncited {lbl}")
        elif tbl_refs[lbl] > def_ln:
            warnings.append(f"{name}:{def_ln}: C2 {lbl} cited (L{tbl_refs[lbl]}) AFTER table")

    # Overview & Theory ordering & premature internal signal checks
    if is_overview or is_theory:
        if is_overview and "Hình 1.1" in fig_defs and "Bảng 1.1" in tbl_defs and fig_defs["Hình 1.1"] > tbl_defs["Bảng 1.1"]:
            errors.append(f"{name}: C2 Hình 1.1 (L{fig_defs['Hình 1.1']}) must appear BEFORE Bảng 1.1 (L{tbl_defs['Bảng 1.1']})")
        fig_blk_ln = fig_defs.get("Hình 3.2", 10**9)
        for idx, line in enumerate(lines, 1):
            if idx < fig_blk_ln:
                if re.search(r"\bpm_s00\b", line):
                    errors.append(f"{name}:{idx}: C2 premature internal signal 'pm_s00' before Block Diagram")
                if re.search(r"\bnhánh\s+[AB]\b", line):
                    errors.append(f"{name}:{idx}: C2 premature branch name before Block Diagram")

    # Visual-First checks across design, optimization & physical design chapters
    full_text = "\n".join(lines)
    if "03_detailed_design" in name:
        p_blk = full_text.find("fig_1_2_top_block.png")
        p_tbl1 = full_text.find("**Bảng 3.1.**")
        p_tim = full_text.find("fig_2_1_top_timing.png")
        if p_blk == -1 or p_tbl1 == -1 or p_tim == -1 or not (p_blk < p_tbl1 < p_tim):
            errors.append(f"{name}: C2 Visual-First violated: fig_1_2_top_block.png must precede Bảng 3.1 and fig_2_1_top_timing.png")
    if "05_synthesis_and_opt" in name:
        p_arch = full_text.find("fig_5_2_opt_arch.png")
        p_list = full_text.find("1. **Thu gọn độ rộng Path Metric")
        if p_arch == -1 or p_list == -1 or p_arch > p_list:
            errors.append(f"{name}: C2 Visual-First violated: fig_5_2_opt_arch.png must precede detailed optimization list in 5.3.1")
    if "06_physical_design_ppa" in name:
        p_cts_img = full_text.find("fig_5_9_cts.png")
        p_cts_tbl = full_text.find("**Bảng 6.1.**")
        if p_cts_img == -1 or p_cts_tbl == -1 or p_cts_img > p_cts_tbl:
            errors.append(f"{name}: C2 Visual-First violated: fig_5_9_cts.png must precede Bảng 6.1 in 6.1.5")

    return errors, warnings


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: audit_chapter.py <chapter.md> [...]")
        return 2
    total_err = 0
    total_warn = 0
    for arg in sys.argv[1:]:
        p = Path(arg)
        errs, warns = audit_file(p)
        total_err += len(errs)
        total_warn += len(warns)
        status = "PASS" if not errs and not warns else ("WARN" if not errs else "FAIL")
        print(f"[{status}] {p} | errors={len(errs)} | warnings={len(warns)}")
        for e in errs:
            print(f"  [ERR]  {e}")
        for w in warns:
            print(f"  [WARN] {w}")
    return 1 if total_err else 0


if __name__ == "__main__":
    raise SystemExit(main())
