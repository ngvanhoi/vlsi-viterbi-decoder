#!/usr/bin/env python3
"""
Build HUST-formatted .docx report from per-chapter Markdown files,
transplanting the cover page from Bao_cao_HW2_Viterbi.docx into
'Mẫu ĐATN_2019_version 1_1.docx' with:
- Valid OOXML OMML equations (no nested <m:oMath>, proper <m:rPr> before <w:rPr>)
- Tab-aligned display equations (no wrapper tables)
- Strict OOXML table/cell property ordering (CT_TblPrBase / CT_TcPrInner)
- Native Word STYLEREF + SEQ caption fields (NFC 'Hình' and 'Bảng') + _Toc bookmarks
- Pre-populated real TOC, Danh mục hình vẽ, Danh mục bảng biểu (zero template leftovers)
"""

from __future__ import annotations

import argparse
import copy
import posixpath
import re
import struct
import sys
import unicodedata
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import latex2mathml.converter
import mathml2omml
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"

TBLPR_ORDER = [
    "tblStyle", "tblpPr", "tblOverlap", "bidiVisual",
    "tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc",
    "tblCellSpacing", "tblInd", "tblBorders", "shd",
    "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription",
]

TCPR_ORDER = [
    "cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge",
    "tcBorders", "shd", "noWrap", "tcMar", "textDirection",
    "tcFitText", "vAlign", "hideMark", "headers",
]

PPR_ORDER = [
    "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr",
    "widowControl", "numPr", "suppressLineNumbers", "pBdr", "shd",
    "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap",
    "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN",
    "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind",
    "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc",
    "textDirection", "textAlignment", "textboxTightWrap", "outlineLvl",
    "divId", "cnfStyle", "rPr", "sectPr", "pPrChange",
]


def _insert_in_schema_order(parent, child, order_list: List[str]) -> None:
    local = child.tag.split("}")[-1]
    # Remove existing element with same tag if present
    for old in list(parent):
        if old.tag == child.tag:
            parent.remove(old)
    if local not in order_list:
        parent.append(child)
        return
    target_rank = order_list.index(local)
    for idx, existing in enumerate(list(parent)):
        ex_local = existing.tag.split("}")[-1]
        if ex_local in order_list and order_list.index(ex_local) > target_rank:
            parent.insert(idx, child)
            return
    parent.append(child)


# ---------------------------------------------------------------------------
# 1. Valid LaTeX -> OMML Converter (zero nested <m:oMath>, valid <m:r> order)
# ---------------------------------------------------------------------------

def _preprocess_latex(tex: str) -> str:
    s = tex.strip()
    # MathML ignores ordinary whitespace. Preserve explicit TeX spacing as text.
    for cmd, space in ((r"\,", " "), (r"\:", " "), (r"\;", " "), (r"\quad", " ")):
        s = s.replace(cmd, r"\text{" + space + "}")
    s = s.replace(r"\big(", "(").replace(r"\big)", ")")
    s = s.replace(r"\Big(", "(").replace(r"\Big)", ")")
    # Keep multi-letter identifiers and operators upright as one OMML run.
    s = re.sub(r"\\mathrm\{([A-Za-z0-9]+)\}", r"\\text{\1}", s)
    s = re.sub(r"\\arg\s*\\min(?![a-zA-Z])", r"\\text{arg min}", s)
    s = re.sub(r"\\min(?![a-zA-Z])", r"\\text{min}", s)
    # Keep decimal commas inside numbers, without list punctuation spacing.
    s = re.sub(r"(\d+)\{,\}(\d+)", r"\\text{\1,\2}", s)
    # Preserve Verilog literals (e.g., 1'\text{b}0, 4'\text{hF}) as upright text instead of math primes
    s = re.sub(r"(\d+)'\\text\{([bhd])\}\s*([0-9a-fA-F_xXzZ]+)", r"\\text{\1'\2\3}", s)
    s = re.sub(r"(\d+)'\\text\{([bhd][0-9a-fA-F_xXzZ]*)\}", r"\\text{\1'\2}", s)
    # Normalize temperature degrees (^{\circ}\text{C} or ^\circ\text{C}) to upright °C
    s = re.sub(r"\^\s*(?:\{\s*\\circ\s*\}|\\circ)\s*\\text\{\s*C\s*\}", r"\\text{°C}", s)
    return s


_BAR_LIM_CHARS = {"―", "¯", "‾", "\u2015", "\u00af", "\u203e", "\u0304", "\u0305"}


def _normalize_omml(omath: etree._Element, orig_tex: str, font_size_pt: Optional[float] = None) -> None:
    """Normalize converted OMML for Word/LibreOffice fidelity and strict schema ordering."""
    # Unwrap any accidental inner <m:oMath> if mathml2omml ever nested one
    for inner in list(omath.findall(f".//{{{M_NS}}}oMath")):
        parent = inner.getparent()
        if parent is not None:
            idx = list(parent).index(inner)
            for j, c in enumerate(list(inner)):
                parent.insert(idx + j, c)
            parent.remove(inner)

    # 1. Unescape literal \_ inside <m:t> nodes (e.g., bm\_00 -> bm_00)
    for t in omath.iter(f"{{{M_NS}}}t"):
        if t.text and r"\_" in t.text:
            t.text = t.text.replace(r"\_", "_")

    # 2. Convert horizontal-bar <m:limUpp> into native Word <m:bar> (top overline)
    for lim_upp in list(omath.findall(f".//{{{M_NS}}}limUpp")):
        lim = lim_upp.find(f"{{{M_NS}}}lim")
        e_el = lim_upp.find(f"{{{M_NS}}}e")
        if lim is None or e_el is None:
            continue
        lim_text = "".join(t.text or "" for t in lim.iter(f"{{{M_NS}}}t")).strip()
        if lim_text and all(ch in _BAR_LIM_CHARS for ch in lim_text):
            bar = etree.Element(f"{{{M_NS}}}bar")
            bar_pr = etree.SubElement(bar, f"{{{M_NS}}}barPr")
            pos = etree.SubElement(bar_pr, f"{{{M_NS}}}pos")
            pos.set(f"{{{M_NS}}}val", "top")
            bar.append(e_el)
            parent = lim_upp.getparent()
            if parent is not None:
                idx = list(parent).index(lim_upp)
                parent.insert(idx, bar)
                parent.remove(lim_upp)

    # 3. Fix \binom fraction bar: set <m:fPr><m:type m:val="noBar"/></m:fPr>
    if r"\binom" in orig_tex:
        for frac in omath.findall(f".//{{{M_NS}}}f"):
            fpr = frac.find(f"{{{M_NS}}}fPr")
            if fpr is None:
                fpr = etree.Element(f"{{{M_NS}}}fPr")
                frac.insert(0, fpr)
            mtype = fpr.find(f"{{{M_NS}}}type")
            if mtype is None:
                mtype = etree.SubElement(fpr, f"{{{M_NS}}}type")
            mtype.set(f"{{{M_NS}}}val", "noBar")

    # 4. Fix <m:r> schema order: <m:rPr> MUST come BEFORE <w:rPr>, which comes BEFORE <m:t>
    half_pts = str(int(round(font_size_pt * 2))) if font_size_pt is not None else None
    for r in omath.findall(f".//{{{M_NS}}}r"):
        wrpr = r.find(f"{{{W_NS}}}rPr")
        if wrpr is None:
            wrpr = etree.Element(f"{{{W_NS}}}rPr")
            mrpr = r.find(f"{{{M_NS}}}rPr")
            if mrpr is not None:
                idx = list(r).index(mrpr) + 1
                r.insert(idx, wrpr)
            else:
                r.insert(0, wrpr)
        if wrpr.find(f"{{{W_NS}}}rFonts") is None:
            rf = etree.SubElement(wrpr, f"{{{W_NS}}}rFonts")
            rf.set(f"{{{W_NS}}}ascii", "Cambria Math")
            rf.set(f"{{{W_NS}}}hAnsi", "Cambria Math")
        if half_pts is not None:
            sz = wrpr.find(f"{{{W_NS}}}sz")
            if sz is None:
                sz = etree.SubElement(wrpr, f"{{{W_NS}}}sz")
            sz.set(f"{{{W_NS}}}val", half_pts)
            sz_cs = wrpr.find(f"{{{W_NS}}}szCs")
            if sz_cs is None:
                sz_cs = etree.SubElement(wrpr, f"{{{W_NS}}}szCs")
            sz_cs.set(f"{{{W_NS}}}val", half_pts)


def latex_to_omml_element(tex: str, font_size_pt: Optional[float] = None) -> Optional[etree._Element]:
    cleaned = _preprocess_latex(tex)
    try:
        mml = latex2mathml.converter.convert(cleaned)
        omml_str = mathml2omml.convert(mml)
        # mathml2omml.convert() already returns <m:oMath>...</m:oMath>
        wrapper_xml = (
            f'<root xmlns:m="{M_NS}" xmlns:w="{W_NS}">{omml_str}</root>'
        )
        root = etree.fromstring(wrapper_xml.encode("utf-8"))
        omath = root.find(f"{{{M_NS}}}oMath")
        if omath is None:
            omath = etree.Element(f"{{{M_NS}}}oMath")
            for child in list(root):
                omath.append(child)
        else:
            # Detach from temporary wrapper and re-parse with proper namespaces
            omath = etree.fromstring(
                etree.tostring(omath, encoding="utf-8")
            )

        _normalize_omml(omath, tex, font_size_pt=font_size_pt)
        return omath
    except Exception as exc:
        if _RENDER_OMML:
            raise RuntimeError(f"OMML conversion failed for '{tex}': {exc}") from exc
        print(f"[WARN] OMML conversion failed for '{tex}': {exc}", file=sys.stderr)
        return None


# ---------------------------------------------------------------------------
# 2. Inline Markdown + Math Renderer
# ---------------------------------------------------------------------------

INLINE_TOKEN_RE = re.compile(
    r"(`[^`]+`"
    r"|\$(?!\$)(?:\\.|[^$\\])+\$"
    r"|\*\*(?:[^*]|\*(?!\*))+\*\*"
    r"|\*(?:[^*])+\*)"
)


_RENDER_OMML = False
_INCLUDE_ALL_TOT = False


def append_inline_runs(
    paragraph,
    text: str,
    font_size_pt: Optional[float] = None,
    force_bold: bool = False,
    force_italic: bool = False,
    is_heading_or_caption: bool = False,
) -> None:
    pos = 0
    for m in INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            _add_text_run(paragraph, text[pos : m.start()], font_size_pt, force_bold, force_italic)
        tok = m.group(0)
        if tok.startswith("$") and tok.endswith("$"):
            if _RENDER_OMML:
                if is_heading_or_caption:
                    _add_text_run(paragraph, _clean_plain_math(tok), font_size_pt, force_bold, force_italic)
                else:
                    omath = latex_to_omml_element(tok[1:-1], font_size_pt=font_size_pt)
                    if omath is None:
                        raise RuntimeError(f"OMML conversion returned None for inline math: {tok}")
                    paragraph._p.append(omath)
            else:
                _add_text_run(paragraph, tok, font_size_pt, force_bold, force_italic)
        elif tok.startswith("**") and tok.endswith("**"):
            append_inline_runs(
                paragraph, tok[2:-2], font_size_pt, True, force_italic,
                is_heading_or_caption=is_heading_or_caption,
            )
        elif tok.startswith("*") and tok.endswith("*"):
            append_inline_runs(
                paragraph, tok[1:-1], font_size_pt, force_bold, True,
                is_heading_or_caption=is_heading_or_caption,
            )
        elif tok.startswith("`") and tok.endswith("`"):
            _add_text_run(paragraph, tok[1:-1], font_size_pt, force_bold, force_italic)
        pos = m.end()
    if pos < len(text):
        _add_text_run(paragraph, text[pos:], font_size_pt, force_bold, force_italic)


def _add_text_run(paragraph, s: str, font_size_pt: Optional[float], bold: bool, italic: bool) -> None:
    if not s:
        return
    # Keep references and measured values together when the line wraps.
    if paragraph.style.name == "Normal" and font_size_pt is None:
        s = re.sub(r"\b(Hình|Bảng) (?=\d+\.\d+)", r"\1" + "\u00a0", s)
        s = re.sub(r"(?<=\d) (?=(?:ps|ns|µs|mW|µW|MHz|FF|µm²?)\b)", "\u00a0", s)
    r = paragraph.add_run(s)
    r.font.name = "Times New Roman"
    if font_size_pt is not None:
        r.font.size = Pt(font_size_pt)
    if bold:
        r.bold = True
    if italic:
        r.italic = True


# ---------------------------------------------------------------------------
# 3. OOXML Schema-Safe Helpers (Tables, Equations, Bookmarks, SEQ Captions)
# ---------------------------------------------------------------------------

def _set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    _insert_in_schema_order(tcPr, shd, TCPR_ORDER)


def _set_table_borders(table, color: str = "666666", sz: str = "4") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    _insert_in_schema_order(tblPr, borders, TBLPR_ORDER)


def _set_cell_margins(cell, top: int = 50, bottom: int = 50, left: int = 75, right: int = 75) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'  <w:top w:w="{top}" w:type="dxa"/>'
        f'  <w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'  <w:left w:w="{left}" w:type="dxa"/>'
        f'  <w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    _insert_in_schema_order(tcPr, tcMar, TCPR_ORDER)


def _set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def _set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def _add_update_fields_setting(doc: Document) -> None:
    """Insert <w:updateFields w:val="true"/> in valid CT_Settings schema order (before hdrShapeDefaults/footnotePr/compat/rsids/mathPr)."""
    settings = doc.settings.element
    existing = settings.find(qn("w:updateFields"))
    if existing is not None:
        settings.remove(existing)
    uf = OxmlElement("w:updateFields")
    uf.set(qn("w:val"), "true")
    after_update_fields = {
        "hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars",
        "rsids", "mathPr", "attachedSchema", "themeFontLang", "clrSchemeMapping",
        "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures", "forceUpgrade",
        "captions", "readModeInkLockDown", "smartTagType", "shapeDefaults",
        "doNotEmbedSmartTags", "decimalSymbol", "listSeparator", "docId",
    }
    for idx, child in enumerate(list(settings)):
        local = child.tag.split("}")[-1]
        if local in after_update_fields:
            settings.insert(idx, uf)
            return
    settings.append(uf)


def _png_dimensions(path: Path) -> Optional[Tuple[int, int]]:
    """Read (width, height) from a PNG IHDR chunk without extra dependencies."""
    try:
        with path.open("rb") as f:
            hdr = f.read(24)
        if len(hdr) >= 24 and hdr[:8] == b"\x89PNG\r\n\x1a\n" and hdr[12:16] == b"IHDR":
            w, h = struct.unpack(">II", hdr[16:24])
            if w > 0 and h > 0:
                return w, h
    except OSError:
        pass
    return None


def _add_display_equation(
    doc: Document,
    tex: str,
    eq_num: Optional[str],
    keep_with_next: bool = False,
) -> None:
    """Render display equation as raw LaTeX ($$...$$) or OMML in a single Normal paragraph using center (7.5cm) & right (15.0cm) tabs."""
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_together = True
    p.paragraph_format.keep_with_next = keep_with_next
    p.paragraph_format.tab_stops.add_tab_stop(Cm(7.5), WD_TAB_ALIGNMENT.CENTER)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(15.0), WD_TAB_ALIGNMENT.RIGHT)

    r_t1 = p.add_run()
    r_t1.add_tab()

    if _RENDER_OMML:
        omath = latex_to_omml_element(tex, font_size_pt=12.0)
        if omath is None:
            raise RuntimeError(f"OMML conversion returned None for display math: {tex}")
        p._p.append(omath)
    else:
        r = p.add_run(f"$${tex}$$")
        r.font.name = "Times New Roman"

    if eq_num:
        r_t2 = p.add_run()
        r_t2.add_tab()
        r_num = p.add_run(f"({eq_num})")
        r_num.font.name = "Times New Roman"
        r_num.font.size = Pt(12)


def _append_field_run(p, instr: str, cached_text: str, bold: bool = False, italic: bool = False, size_pt: float = 12.0) -> None:
    def _mk_rpr():
        rpr = OxmlElement("w:rPr")
        rf = OxmlElement("w:rFonts")
        rf.set(qn("w:ascii"), "Times New Roman")
        rf.set(qn("w:hAnsi"), "Times New Roman")
        rpr.append(rf)
        if bold:
            rpr.append(OxmlElement("w:b"))
        if italic:
            rpr.append(OxmlElement("w:i"))
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(size_pt * 2)))
        rpr.append(sz)
        return rpr

    r_beg = OxmlElement("w:r")
    r_beg.append(_mk_rpr())
    fc1 = OxmlElement("w:fldChar")
    fc1.set(qn("w:fldCharType"), "begin")
    r_beg.append(fc1)
    p._p.append(r_beg)

    r_ins = OxmlElement("w:r")
    r_ins.append(_mk_rpr())
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r_ins.append(it)
    p._p.append(r_ins)

    r_sep = OxmlElement("w:r")
    r_sep.append(_mk_rpr())
    fc2 = OxmlElement("w:fldChar")
    fc2.set(qn("w:fldCharType"), "separate")
    r_sep.append(fc2)
    p._p.append(r_sep)

    r_val = OxmlElement("w:r")
    r_val.append(_mk_rpr())
    t = OxmlElement("w:t")
    t.text = cached_text
    r_val.append(t)
    p._p.append(r_val)

    r_end = OxmlElement("w:r")
    r_end.append(_mk_rpr())
    fc3 = OxmlElement("w:fldChar")
    fc3.set(qn("w:fldCharType"), "end")
    r_end.append(fc3)
    p._p.append(r_end)


def _el_text(el: etree._Element) -> str:
    """Extract concatenated <w:t> text without python-docx itertext duplication."""
    return "".join(t.text or "" for t in el.findall(f".//{{{W_NS}}}t"))


def _clean_plain_math(text: str) -> str:
    """Convert inline $...$ LaTeX tokens to clean plain text for TOC/TOF/TOT display."""
    def _sub(m: re.Match) -> str:
        s = m.group(1)
        s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
        s = re.sub(r"\\mathrm\{([^}]*)\}", r"\1", s)
        s = re.sub(r"\\mathbf\{([^}]*)\}", r"\1", s)
        s = re.sub(r"\\overline\{([^}]*)\}", lambda om: om.group(1) + "\u0304", s)
        for cmd, rep in [
            (r"\le", "≤"), (r"\ge", "≥"), (r"\ne", "≠"), (r"\approx", "≈"),
            (r"\times", "×"), (r"\cdot", "·"), (r"\rightarrow", "→"), (r"\to", "→"),
            (r"\oplus", "⊕"), (r"\lor", "∨"), (r"\land", "∧"), (r"\forall", "∀"),
            (r"\mu", "µ"), (r"\sum", "Σ"), (r"\min", "min"), (r"\max", "max"),
            (r"\Delta", "Δ"), (r"\alpha", "α"), (r"\beta", "β"),
            (r"\dots", "…"), (r"\in", "∈"), (r"\quad", " "), (r"\;", " "), (r"\,", " "),
        ]:
            s = s.replace(cmd, rep)
        s = s.replace(r"\_", "_").replace("\\ ", " ")
        s = re.sub(r"(?<!\\)[{}]", "", s)
        s = s.replace(r"\{", "{").replace(r"\}", "}")
        return re.sub(r"\s+", " ", s).strip()

    cleaned = re.sub(r"\$([^$]+)\$", _sub, text)
    return cleaned.replace("**", "").replace("*", "").replace("`", "")


class StateTracker:
    def __init__(self) -> None:
        self.bmk_id = 100
        self.chap_num = 0
        self.h2_idx = 0
        self.h3_idx = 0
        self.fig_idx_in_chap = 0
        self.tbl_idx_in_chap = 0
        self.toc_entries: List[Tuple[int, str, str]] = []  # (level 1..3, text, bmk_name)
        self.tof_entries: List[Tuple[str, str]] = []       # (display_text, bmk_name)
        self.tot_entries: List[Tuple[str, str]] = []       # (display_text, bmk_name)

    def next_bmk(self, prefix: str = "_Toc") -> Tuple[str, str]:
        self.bmk_id += 1
        return str(self.bmk_id), f"{prefix}{200000 + self.bmk_id}"


def _wrap_paragraph_bookmark(p, bid: str, bname: str) -> None:
    b_start = OxmlElement("w:bookmarkStart")
    b_start.set(qn("w:id"), bid)
    b_start.set(qn("w:name"), bname)
    b_end = OxmlElement("w:bookmarkEnd")
    b_end.set(qn("w:id"), bid)
    # Insert bookmarkStart right after pPr (if present)
    ppr = p._p.find(qn("w:pPr"))
    if ppr is not None:
        idx = list(p._p).index(ppr) + 1
        p._p.insert(idx, b_start)
    else:
        p._p.insert(0, b_start)
    p._p.append(b_end)


def _add_seq_caption(
    doc: Document,
    tracker: StateTracker,
    kind: str,         # "Hình" or "Bảng" (NFC)
    chap_str: str,     # e.g. "1".."7" or "A"/"B"
    item_str: str,     # e.g. "1", "2"
    caption_text: str,
    *,
    use_seq: bool,
    keep_with_next: bool,
) -> None:
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_together = True
    p.paragraph_format.keep_with_next = keep_with_next
    p.paragraph_format.space_before = Pt(6 if keep_with_next else 3)
    p.paragraph_format.space_after = Pt(3 if keep_with_next else 8)

    r_lbl = p.add_run(f"{kind} ")
    r_lbl.font.name = "Times New Roman"
    r_lbl.font.size = Pt(12)
    r_lbl.italic = True

    if use_seq:
        _append_field_run(p, r"STYLEREF 1 \s", chap_str, bold=False, italic=True, size_pt=12.0)
        r_dot = p.add_run(".")
        r_dot.font.name = "Times New Roman"
        r_dot.font.size = Pt(12)
        r_dot.italic = True
        _append_field_run(p, rf"SEQ {kind} \* ARABIC \s 1", item_str, bold=False, italic=True, size_pt=12.0)
        r_sp = p.add_run(" ")
        r_sp.font.name = "Times New Roman"
        r_sp.font.size = Pt(12)
        r_sp.italic = True
    else:
        r_num = p.add_run(f"{chap_str}.{item_str} ")
        r_num.font.name = "Times New Roman"
        r_num.font.size = Pt(12)
        r_num.italic = True

    append_inline_runs(
        p, caption_text, font_size_pt=12, force_bold=False, force_italic=True,
        is_heading_or_caption=True,
    )

    if use_seq or _INCLUDE_ALL_TOT or (kind == "Bảng" and chap_str == "0"):
        bid, bname = tracker.next_bmk("_Toc")
        _wrap_paragraph_bookmark(p, bid, bname)
        plain_cap = _clean_plain_math(caption_text)
        entry_label = f"{kind} {chap_str}.{item_str} {plain_cap}"
        if kind == "Hình":
            tracker.tof_entries.append((entry_label, bname))
        else:
            tracker.tot_entries.append((entry_label, bname))


def _compute_col_widths_dxa(rows: List[List[str]], ncols: int, total_dxa: int = 8504) -> List[int]:
    """Compute proportional column widths summing to exact `total_dxa` (15.0 cm = 8504 dxa)."""
    # Reserve enough space for unbreakable port names, paths and technical headers.
    layouts = {
        ("Thông số", "Giá trị"): (21, 16, 63),
        ("Mốc", "Cặp nhận"): (8, 10, 9, 9, 9, 9, 16, 30),
        ("Mục VPlan", "Yêu cầu"): (16, 22, 32, 30),
        ("Khối RTL", "DFF"): (25, 10, 10, 11, 10, 13, 11, 10),
        ("Macro", "Mật độ"): (26, 15, 31, 14, 14),
        ("Phiên bản", "FF"): (23, 11, 11, 14, 15, 14, 12),
        ("Phương án", "Diện tích<br>(µm²)"): (34, 16, 16, 19, 15),
        ("Phương án ECO", "Cell Area<br>(µm²)"): (28, 17, 12, 13, 12, 18),
        ("Khối", "Cell active"): (26, 15, 21, 19, 19),
        ("Dữ liệu chuyển mạch", "SS"): (43, 19, 19, 19),
        ("Hạng mục Sign-off", "Công cụ / Điều kiện"): (25, 30, 27, 18),
        ("Tầng", "Cell"): (11, 20, 17, 14, 18, 20),
        ("Chu kỳ", "Cặp thu"): (11, 9, 11, 13, 12, 10, 19, 15),
        ("Trạng thái hiện tại<br>$S_0 S_1$", "Bit đầu vào<br>$u(k)$"): (24, 18, 24, 8, 8, 18),
        ("Giai đoạn", "Công cụ / Công nghệ"): (18, 18, 28, 36),
        ("Khối", "Loại mạch"): (22, 16, 62),
        ("Mã TC", "Kịch bản / Đầu vào"): (13, 25, 23, 39),
        ("Trạng thái", "Mã hóa"): (19, 11, 39, 18, 7, 6),
        ("Phép kiểm tra", "Công cụ"): (24, 15, 22, 39),
        ("Thành phần cấu hình", "Tham số / Thư viện áp dụng"): (18, 37, 45),
        ("Nhóm mạch / Chỉ số", "Số lượng / Diện tích"): (20, 19, 11, 11, 14, 13, 12),
        ("Tên tín hiệu", "Hướng"): (24, 12, 11, 53),
        ("Testbench / Khối kiểm tra", "Phạm vi kịch bản kiểm chứng"): (20, 47, 11, 11, 11),
        ("Nhóm kiểm thử", "Mô tả bộ vector & kịch bản"): (14, 41, 17, 17, 11),
        ("Module (Instance)", "Stmt."): (21, 10, 11, 11, 10, 10, 11, 16),
        ("Thông số critical path (Genus, SS)", "Kiến trúc Baseline"): (30, 35, 35),
        ("Module", "Số cell"): (21, 9, 13, 14, 13, 14, 16),
        ("Khối (Module)", "Pin hợp lệ"): (22, 10, 13, 18, 13, 13, 11),
        ("Nhóm độ phủ", "Số bin đạt / Tổng"): (18, 17, 13, 52),
        ("Thành phần", "SS (mW)"): (24, 18, 18, 18, 22),
        ("Nhóm cell", "TT không SDF"): (22, 14, 13, 12, 14, 13, 12),
    }
    ratios = layouts.get(tuple(rows[0][:2]))
    if rows[0][:2] == ["Tín hiệu", "Độ rộng"] and any(
        "in_shift_reg" in row[0] or "pm_next_" in row[0] for row in rows[1:]
    ):
        ratios = (26, 11, 13, 50)
    if ratios and len(ratios) == ncols:
        widths = [round(total_dxa * ratio / 100) for ratio in ratios]
        widths[-1] += total_dxa - sum(widths)
        return widths
    weights: List[float] = []
    min_w = 640 if ncols >= 6 else (760 if ncols >= 4 else 900)
    for c_idx in range(ncols):
        lengths: List[int] = []
        for r_idx, row_vals in enumerate(rows):
            raw = row_vals[c_idx].strip() if c_idx < len(row_vals) else ""
            plain = raw.replace("`", "").replace("$", "")
            seg_max = max((len(seg.strip()) for seg in plain.split("<br>")), default=1)
            lengths.append(min(seg_max, 26) if r_idx == 0 else max(seg_max, 2))
        hdr_len = lengths[0] if lengths else 4
        body_lens = sorted(lengths[1:]) if len(lengths) > 1 else [hdr_len]
        p85 = body_lens[min(len(body_lens) - 1, int(len(body_lens) * 0.85))]
        eff = max(hdr_len * 0.85, float(p85), 3.0)
        weights.append(pow(eff, 0.72))
    w_sum = sum(weights) or 1.0
    widths = [max(min_w, int(round(total_dxa * w / w_sum))) for w in weights]
    # Re-balance excess/deficit across widest columns so total == total_dxa exactly
    diff = sum(widths) - total_dxa
    if diff != 0:
        order = sorted(range(ncols), key=lambda k: widths[k], reverse=True)
        for k in order:
            take = min(diff, widths[k] - min_w) if diff > 0 else diff
            widths[k] -= take
            diff -= take
            if diff == 0:
                break
        if diff != 0:
            widths[order[0]] -= diff
    return widths


def _add_markdown_table(
    doc: Document,
    rows: List[List[str]],
    col_aligns: Optional[List[WD_ALIGN_PARAGRAPH]] = None,
) -> None:
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=ncols)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    _insert_in_schema_order(tblPr, parse_xml(f'<w:tblW {nsdecls("w")} w:w="8504" w:type="dxa"/>'), TBLPR_ORDER)
    _insert_in_schema_order(tblPr, parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'), TBLPR_ORDER)
    _set_table_borders(tbl, color="auto", sz="4")

    col_widths = _compute_col_widths_dxa(rows, ncols, total_dxa=8504)
    tblGrid = tbl._tbl.tblGrid
    if tblGrid is None:
        tblGrid = OxmlElement("w:tblGrid")
        tbl._tbl.insert(1, tblGrid)
    for gc in list(tblGrid):
        tblGrid.remove(gc)
    for w_dxa in col_widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w_dxa))
        tblGrid.append(gc)

    cell_font = 10.0 if ncols >= 7 else (11.0 if ncols >= 5 else 12.0)
    padding = 20 if rows[0][:3] == ["Phiên bản", "FF", "Cell"] else 80
    short_table = len(rows) <= 8
    ppa_summary = rows[0][:2] == ["Nhóm chỉ tiêu", "Thông số chi tiết"]
    spacing = Pt(0) if ppa_summary or rows[0][:2] == ["Khối", "Thanh ghi nội"] else Pt(1.5)

    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx]
        _set_row_cant_split(row)
        if r_idx == 0:
            _set_row_header(row)
        if short_table:
            row_keep_next = r_idx < len(rows) - 1
        else:
            row_keep_next = (r_idx == 0) or (r_idx == len(rows) - 2)
        if row_vals[0].startswith("**STA**") and row_vals[1].startswith("Setup Slack"):
            row_keep_next = True
        for c_idx in range(ncols):
            val = row_vals[c_idx].strip() if c_idx < len(row_vals) else ""
            cell = row.cells[c_idx]
            tcPr = cell._tc.get_or_add_tcPr()
            _insert_in_schema_order(tcPr, parse_xml(f'<w:tcW {nsdecls("w")} w:w="{col_widths[c_idx]}" w:type="dxa"/>'), TCPR_ORDER)
            _set_cell_margins(cell, top=55, bottom=55, left=padding, right=padding)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

            p = cell.paragraphs[0]
            p.paragraph_format.space_before = spacing
            p.paragraph_format.space_after = spacing
            p.paragraph_format.line_spacing = 1.0 if ppa_summary else 1.08
            p.paragraph_format.keep_with_next = row_keep_next
            if r_idx == 0:
                _set_cell_shading(cell, "DCEAF6")
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif col_aligns and c_idx < len(col_aligns):
                p.alignment = col_aligns[c_idx]
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            append_inline_runs(p, val.replace("<br>", "\n"), font_size_pt=cell_font, force_bold=(r_idx == 0))


# ---------------------------------------------------------------------------
# 4. Template Front-Matter Patcher & Dynamic TOC/TOF/TOT Builder
# ---------------------------------------------------------------------------

def transplant_cover_page(doc: Document, cover_src_path: Path) -> None:
    """Build a pixel-aligned A4 cover page reusing the ornate border & HUST logo from cover_src_path."""
    src_doc = Document(str(cover_src_path))
    src_body = src_doc.element.body
    dst_body = doc.element.body

    dt_idx = None
    for idx, child in enumerate(list(dst_body)):
        if child.tag.endswith("}p") and "ĐỀ TÀI TỐT NGHIỆP" in _el_text(child):
            dt_idx = idx
            break
    if dt_idx is None:
        raise RuntimeError("Could not locate 'ĐỀ TÀI TỐT NGHIỆP' in template.")

    for child in list(dst_body)[:dt_idx]:
        dst_body.remove(child)

    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    wp_ns = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
    rid_map: Dict[str, str] = {}

    def _clone_drawing_from(src_el: etree._Element) -> Optional[etree._Element]:
        drw = src_el.find(f".//{{{W_NS}}}drawing")
        if drw is None:
            return None
        cloned_drw = copy.deepcopy(drw)
        for blip in cloned_drw.findall(f".//{{{a_ns}}}blip"):
            old_rid = blip.attrib.get(f"{{{r_ns}}}embed")
            if old_rid and old_rid in src_doc.part.rels:
                if old_rid not in rid_map:
                    src_rel = src_doc.part.rels[old_rid]
                    new_rid, _ = doc.part.get_or_add_image(BytesIO(src_rel.target_part.blob))
                    rid_map[old_rid] = new_rid
                blip.attrib[f"{{{r_ns}}}embed"] = rid_map[old_rid]
        return cloned_drw

    src_children = list(src_body)
    border_drw = _clone_drawing_from(src_children[0]) if len(src_children) > 0 else None
    logo_drw = _clone_drawing_from(src_children[2]) if len(src_children) > 2 else None

    if border_drw is not None:
        anchor = border_drw.find(f"{{{wp_ns}}}anchor")
        if anchor is not None:
            pos_h = anchor.find(f"{{{wp_ns}}}positionH")
            if pos_h is not None:
                pos_h.set("relativeFrom", "page")
                off_h = pos_h.find(f"{{{wp_ns}}}posOffset")
                if off_h is not None:
                    off_h.text = "792000"
            pos_v = anchor.find(f"{{{wp_ns}}}positionV")
            if pos_v is not None:
                pos_v.set("relativeFrom", "page")
                off_v = pos_v.find(f"{{{wp_ns}}}posOffset")
                if off_v is not None:
                    off_v.text = "360000"
            ext = anchor.find(f"{{{wp_ns}}}extent")
            if ext is not None:
                ext.set("cx", "6336000")
                ext.set("cy", "9972000")
            a_ext = anchor.find(f".//{{{a_ns}}}ext")
            if a_ext is not None:
                a_ext.set("cx", "6336000")
                a_ext.set("cy", "9972000")

    def _mk_run_rpr(sz_half_pt: int, bold: bool = False, italic: bool = False) -> etree._Element:
        rpr = OxmlElement("w:rPr")
        rf = OxmlElement("w:rFonts")
        rf.set(qn("w:ascii"), "Times New Roman")
        rf.set(qn("w:hAnsi"), "Times New Roman")
        rf.set(qn("w:cs"), "Times New Roman")
        rpr.append(rf)
        if bold:
            rpr.append(OxmlElement("w:b"))
        if italic:
            rpr.append(OxmlElement("w:i"))
        col = OxmlElement("w:color")
        col.set(qn("w:val"), "000000")
        rpr.append(col)
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(sz_half_pt))
        rpr.append(sz)
        szcs = OxmlElement("w:szCs")
        szcs.set(qn("w:val"), str(sz_half_pt))
        rpr.append(szcs)
        return rpr

    def _mk_cover_p(
        *,
        jc: Optional[str] = "center",
        before_pt: float = 0,
        after_pt: float = 0,
        line_val: Optional[int] = None,
        left_dxa: int = 0,
        tab_dxa: Optional[int] = None,
    ) -> etree._Element:
        p = OxmlElement("w:p")
        ppr = OxmlElement("w:pPr")
        if tab_dxa is not None:
            _insert_in_schema_order(ppr, parse_xml(f'<w:tabs {nsdecls("w")}><w:tab w:val="left" w:pos="{tab_dxa}"/></w:tabs>'), PPR_ORDER)
        sp_attrs = f'w:before="{int(round(before_pt * 20))}" w:after="{int(round(after_pt * 20))}"'
        if line_val is not None:
            sp_attrs += f' w:line="{line_val}" w:lineRule="auto"'
        _insert_in_schema_order(ppr, parse_xml(f'<w:spacing {nsdecls("w")} {sp_attrs}/>'), PPR_ORDER)
        _insert_in_schema_order(ppr, parse_xml(f'<w:ind {nsdecls("w")} w:left="{left_dxa}" w:firstLine="0"/>'), PPR_ORDER)
        if jc is not None:
            _insert_in_schema_order(ppr, parse_xml(f'<w:jc {nsdecls("w")} w:val="{jc}"/>'), PPR_ORDER)
        p.append(ppr)
        return p

    def _append_text_runs(p: etree._Element, lines: List[str], sz_half_pt: int, *, bold: bool = False, italic: bool = False) -> None:
        r = OxmlElement("w:r")
        r.append(_mk_run_rpr(sz_half_pt, bold=bold, italic=italic))
        for idx, line in enumerate(lines):
            if idx > 0:
                r.append(OxmlElement("w:br"))
            t = OxmlElement("w:t")
            t.set(qn("xml:space"), "preserve")
            t.text = line
            r.append(t)
        p.append(r)

    cover_ps: List[etree._Element] = []

    # P0: Border drawing anchor + University & School header
    p0 = _mk_cover_p(jc="center", before_pt=20, after_pt=4, line_val=276)
    if border_drw is not None:
        r_brd = OxmlElement("w:r")
        r_brd.append(border_drw)
        p0.append(r_brd)
    _append_text_runs(p0, ["ĐẠI HỌC BÁCH KHOA HÀ NỘI", "TRƯỜNG ĐIỆN - ĐIỆN TỬ"], 30, bold=True)
    cover_ps.append(p0)

    # P1: Divider line
    p1 = _mk_cover_p(jc="center", before_pt=0, after_pt=14)
    _append_text_runs(p1, ["———————————"], 26, bold=False)
    cover_ps.append(p1)

    # P2: HUST Logo
    p2 = _mk_cover_p(jc="center", before_pt=4, after_pt=26)
    if logo_drw is not None:
        r_logo = OxmlElement("w:r")
        r_logo.append(logo_drw)
        p2.append(r_logo)
    cover_ps.append(p2)

    # P3: Report Type
    p3 = _mk_cover_p(jc="center", before_pt=6, after_pt=28)
    _append_text_runs(p3, ["BÁO CÁO BÀI TẬP LỚN THIẾT KẾ VLSI"], 28, bold=True)
    cover_ps.append(p3)

    # P4: Main Title (24 pt regular, centered 2 lines)
    p4 = _mk_cover_p(jc="center", before_pt=8, after_pt=42, line_val=324)
    _append_text_runs(p4, ["Thiết kế bộ giải mã Viterbi", "(K = 3, R = 1/2)"], 48, bold=False)
    cover_ps.append(p4)

    # P5..P10: Metadata block (regular labels + bold values aligned at tab stop 3240 dxa)
    meta_rows = [
        ("Giảng viên hướng dẫn:", "TS. Nguyễn Vũ Thắng"),
        ("Lớp:", "CTTN Kỹ thuật Điện tử - Viễn thông K68"),
        ("Mã lớp:", "176400"),
        ("Sinh viên:", "Nhóm 1"),
        ("", "Nguyễn Văn Hội - 20233419"),
        ("", "Lương Minh Quân - 20233594"),
    ]
    for lbl, val in meta_rows:
        pm = _mk_cover_p(jc="left", before_pt=2, after_pt=3, line_val=312, left_dxa=360, tab_dxa=3240)
        if lbl:
            _append_text_runs(pm, [lbl], 27, bold=False, italic=False)
        r_tab = OxmlElement("w:r")
        r_tab.append(_mk_run_rpr(27, bold=True))
        r_tab.append(OxmlElement("w:tab"))
        pm.append(r_tab)
        _append_text_runs(pm, [val], 27, bold=True, italic=False)
        cover_ps.append(pm)

    # P11: Bottom Date (bold italic 14 pt)
    p11 = _mk_cover_p(jc="center", before_pt=124, after_pt=0)
    _append_text_runs(p11, ["Hà Nội, ngày 31 tháng 12 năm 2026"], 28, bold=True, italic=True)
    cover_ps.append(p11)

    # P12: Explicit Page Break after Cover
    p_br = OxmlElement("w:p")
    r_br = OxmlElement("w:r")
    br = OxmlElement("w:br")
    br.set(qn("w:type"), "page")
    r_br.append(br)
    p_br.append(r_br)
    cover_ps.append(p_br)

    for idx, pel in enumerate(cover_ps):
        dst_body.insert(idx, pel)


def _make_toc_hyperlink(title: str, bmk_name: str, *, bold: bool = False, page_placeholder: str = "...") -> etree._Element:
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("w:anchor"), bmk_name)
    hl.set(qn("w:history"), "1")

    r_txt = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rf = OxmlElement("w:rFonts")
    rf.set(qn("w:ascii"), "Times New Roman")
    rf.set(qn("w:hAnsi"), "Times New Roman")
    rpr.append(rf)
    if bold:
        rpr.append(OxmlElement("w:b"))
    col = OxmlElement("w:color")
    col.set(qn("w:val"), "000000")
    rpr.append(col)
    rpr.append(OxmlElement("w:noProof"))
    # Leave room for the dot leader and page number on long chapter titles.
    if title.startswith(("CHƯƠNG 2. ", "CHƯƠNG 6. ")):
        spacing = OxmlElement("w:spacing")
        spacing.set(qn("w:val"), "-11" if title.startswith("CHƯƠNG 2.") else "-6")
        rpr.append(spacing)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "26")
    rpr.append(sz)
    szcs = OxmlElement("w:szCs")
    szcs.set(qn("w:val"), "26")
    rpr.append(szcs)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "none")
    rpr.append(u)
    r_txt.append(rpr)
    t = OxmlElement("w:t")
    t.text = title
    r_txt.append(t)
    hl.append(r_txt)

    r_tab = OxmlElement("w:r")
    rpr_t = OxmlElement("w:rPr")
    rpr_t.append(OxmlElement("w:noProof"))
    rpr_t.append(OxmlElement("w:webHidden"))
    r_tab.append(rpr_t)
    r_tab.append(OxmlElement("w:tab"))
    hl.append(r_tab)

    page_format = r" \* roman" if title.startswith(("CONVENTIONS AND TERMINOLOGY", "Bảng 0.")) else ""
    for fc_type, instr, val in [
        ("begin", None, None),
        (None, f" PAGEREF {bmk_name} \\h{page_format} ", None),
        ("separate", None, None),
        (None, None, page_placeholder),
        ("end", None, None),
    ]:
        r_p = OxmlElement("w:r")
        rpr_p = OxmlElement("w:rPr")
        rpr_p.append(OxmlElement("w:noProof"))
        rpr_p.append(OxmlElement("w:webHidden"))
        r_p.append(rpr_p)
        if fc_type:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), fc_type)
            r_p.append(fc)
        elif instr:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = instr
            r_p.append(it)
        elif val is not None:
            tv = OxmlElement("w:t")
            tv.text = val
            r_p.append(tv)
        hl.append(r_p)

    return hl


def _build_toc_entry_p(style_id: str, title: str, bmk_name: str, field_instr: Optional[str] = None, close_field: bool = False) -> etree._Element:
    p = OxmlElement("w:p")
    ppr = OxmlElement("w:pPr")
    ps = OxmlElement("w:pStyle")
    ps.set(qn("w:val"), style_id)
    _insert_in_schema_order(ppr, ps, PPR_ORDER)
    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "right")
    tab.set(qn("w:leader"), "dot")
    tab.set(qn("w:pos"), "8494")
    tabs.append(tab)
    _insert_in_schema_order(ppr, tabs, PPR_ORDER)
    if style_id == "TOC2":
        _insert_in_schema_order(ppr, parse_xml(f'<w:ind {nsdecls("w")} w:left="284" w:firstLine="0"/>'), PPR_ORDER)
    elif style_id == "TOC3":
        _insert_in_schema_order(ppr, parse_xml(f'<w:ind {nsdecls("w")} w:left="567" w:firstLine="0"/>'), PPR_ORDER)
    p.append(ppr)

    if field_instr:
        for fc_type, txt in [("begin", None), (None, f" {field_instr} "), ("separate", None)]:
            r = OxmlElement("w:r")
            if fc_type:
                fc = OxmlElement("w:fldChar")
                fc.set(qn("w:fldCharType"), fc_type)
                r.append(fc)
            else:
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = txt
                r.append(it)
            p.append(r)

    p.append(_make_toc_hyperlink(title, bmk_name, bold=(style_id == "TOC1")))

    if close_field:
        r_end = OxmlElement("w:r")
        fc_end = OxmlElement("w:fldChar")
        fc_end.set(qn("w:fldCharType"), "end")
        r_end.append(fc_end)
        p.append(r_end)

    return p


def transplant_front_before_toc(doc: Document, front_src_path: Path) -> None:
    """Copy all body elements before 'MỤC LỤC' from a user-edited docx (preserving cover & Lời cảm ơn)."""
    src_doc = Document(str(front_src_path))
    src_body = src_doc.element.body
    dst_body = doc.element.body

    dst_toc_idx = None
    for idx, child in enumerate(list(dst_body)):
        if child.tag.endswith("}p") and _el_text(child).strip() == "MỤC LỤC":
            dst_toc_idx = idx
            break
    if dst_toc_idx is None:
        raise RuntimeError("Could not locate 'MỤC LỤC' in template.")

    src_toc_idx = None
    for idx, child in enumerate(list(src_body)):
        if child.tag.endswith("}p") and _el_text(child).strip() == "MỤC LỤC":
            src_toc_idx = idx
            break
    if src_toc_idx is None:
        raise RuntimeError(f"Could not locate 'MỤC LỤC' in {front_src_path}.")

    for child in list(dst_body)[:dst_toc_idx]:
        dst_body.remove(child)

    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    rid_map = {}

    insert_pos = 0
    for src_el in list(src_body)[:src_toc_idx]:
        cloned = copy.deepcopy(src_el)
        for blip in cloned.findall(f".//{{{a_ns}}}blip"):
            old_rid = blip.attrib.get(f"{{{r_ns}}}embed")
            if old_rid and old_rid in src_doc.part.rels:
                if old_rid not in rid_map:
                    src_rel = src_doc.part.rels[old_rid]
                    new_rid, _ = doc.part.get_or_add_image(BytesIO(src_rel.target_part.blob))
                    rid_map[old_rid] = new_rid
                blip.attrib[f"{{{r_ns}}}embed"] = rid_map[old_rid]
        dst_body.insert(insert_pos, cloned)
        insert_pos += 1


def patch_front_matter(
    doc: Document,
    front_meta: dict,
    cover_src_path: Optional[Path] = None,
    front_src_path: Optional[Path] = None,
) -> None:
    if front_src_path is not None and front_src_path.exists():
        transplant_front_before_toc(doc, front_src_path)
    elif cover_src_path is not None and cover_src_path.exists():
        transplant_cover_page(doc, cover_src_path)

    body = doc.element.body
    children = list(body)

    # Fix second "DANH MỤC HÌNH VẼ" -> "DANH MỤC BẢNG BIỂU", indent Lời cảm ơn, and enforce clean page breaks.
    seen_dmhv = 0
    for p in doc.paragraphs[:60]:
        txt = p.text.strip()
        if front_src_path is None and txt.startswith(("Giảng viên hướng dẫn:", "Lớp:", "Mã lớp:", "Sinh viên:")):
            for run in p.runs:
                if "\t" in run.text:
                    break
                run.italic = False
        elif front_src_path is None and txt.startswith("Hà Nội, ngày "):
            p.paragraph_format.space_before = Pt(124)
        elif front_src_path is None and txt.startswith(("Đây là mục tùy chọn", "Nhóm 1 xin gửi lời cảm ơn")):
            paragraphs = front_meta.get("acknowledgment", "").split("\n\n")
            p.text = paragraphs[0]
            p.paragraph_format.first_line_indent = Cm(1)
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.2
            previous = p._p
            for text in paragraphs[1:]:
                extra = copy.deepcopy(p._p)
                extra.find(qn("w:r")).find(qn("w:t")).text = text
                previous.addnext(extra)
                previous = extra
        elif txt == "DANH MỤC HÌNH VẼ":
            seen_dmhv += 1
            if seen_dmhv == 2:
                for r in p.runs:
                    r.text = ""
                if p.runs:
                    p.runs[0].text = "DANH MỤC BẢNG BIỂU"
                else:
                    p.add_run("DANH MỤC BẢNG BIỂU")

    if front_src_path is None:
        # Remove ĐỀ TÀI TỐT NGHIỆP block (up to Lời cảm ơn) and Tóm tắt block (up to MỤC LỤC)
        cur = list(body)
        rm_ranges = []
        dt_i = ack_i = abs_i = toc_i = None
        for idx, ch in enumerate(cur[:60]):
            if ch.tag.endswith("}p"):
                t = _el_text(ch).strip()
                if t == "ĐỀ TÀI TỐT NGHIỆP":
                    dt_i = idx
                elif t == "Lời cảm ơn":
                    ack_i = idx
                    for node in ch.iter(qn("w:t")):
                        node.text = (node.text or "").upper()
                elif t == "Tóm tắt nội dung đồ án":
                    abs_i = idx
                elif t == "MỤC LỤC":
                    toc_i = idx
        if dt_i is not None and ack_i is not None and dt_i < ack_i:
            rm_ranges.extend(cur[dt_i:ack_i])
        if abs_i is not None and toc_i is not None and abs_i < toc_i:
            rm_ranges.extend(cur[abs_i:toc_i])
        for ch in rm_ranges:
            body.remove(ch)

    # Clean up empty spacing / redundant page-break paragraphs before MỤC LỤC, DANH MỤC HÌNH VẼ, DANH MỤC BẢNG BIỂU
    cur = list(body)
    front_targets = {"MỤC LỤC", "DANH MỤC HÌNH VẼ", "DANH MỤC BẢNG BIỂU"}
    to_remove = []
    for idx, ch in enumerate(cur[:80]):
        if not ch.tag.endswith("}p"):
            continue
        t_nfc = unicodedata.normalize("NFC", _el_text(ch)).strip()
        if t_nfc in front_targets:
            # Strip any inline <w:br w:type="page"/> inside the heading paragraph itself
            for br in list(ch.findall(f".//{{{W_NS}}}br")):
                if br.attrib.get(f"{{{W_NS}}}type") == "page":
                    r_par = br.getparent()
                    r_par.remove(br)
                    if len(r_par) == 0 and r_par.getparent() is not None:
                        r_par.getparent().remove(r_par)
            ppr = ch.find(f"{{{W_NS}}}pPr")
            if ppr is None:
                ppr = OxmlElement("w:pPr")
                ch.insert(0, ppr)
            _insert_in_schema_order(ppr, OxmlElement("w:pageBreakBefore"), PPR_ORDER)
            # Remove preceding empty paragraphs / standalone empty page-break paragraphs
            k = idx - 1
            while k >= 0 and cur[k].tag.endswith("}p"):
                prev_txt = _el_text(cur[k]).strip()
                has_sect = cur[k].find(f".//{{{W_NS}}}sectPr") is not None
                if prev_txt == "" and not has_sect:
                    to_remove.append(cur[k])
                    k -= 1
                else:
                    break
    for ch in to_remove:
        if ch.getparent() is body:
            body.remove(ch)

    # Remove all body elements starting from "CÁC QUI ĐỊNH CHUNG" up to (but NOT including) final <w:sectPr>
    children = list(body)
    cut_idx = None
    for idx, child in enumerate(children):
        if child.tag.endswith("}p") and "CÁC QUI ĐỊNH CHUNG" in _el_text(child).strip():
            cut_idx = idx
            break
    if cut_idx is not None:
        for child in children[cut_idx:]:
            if child.tag.endswith("}sectPr"):
                continue
            body.remove(child)
    elif cover_src_path is not None or front_src_path is not None:
        raise RuntimeError("Could not locate 'CÁC QUI ĐỊNH CHUNG' anchor in template.")

    _add_update_fields_setting(doc)


def populate_dynamic_lists(doc: Document, tracker: StateTracker) -> None:
    """
    Replace template cached TOC, TOF, TOT entries with the real entries & bookmarks
    extracted from our generated chapters, while preserving exact Word field codes
    (TOC \\o "1-3", TOC \\c "Hình", TOC \\c "Bảng") for Ctrl+A -> F9 page refresh.
    """
    body = doc.element.body
    children = list(body)

    # 1) Populate TOC inside <w:sdt>
    for child in children[:60]:
        if child.tag.endswith("}sdt"):
            sdt_content = child.find(f"{{{W_NS}}}sdtContent")
            if sdt_content is not None:
                for el in list(sdt_content):
                    sdt_content.remove(el)
                for idx, (lvl, title, bmk) in enumerate(tracker.toc_entries):
                    style_id = f"TOC{lvl}"
                    is_first = idx == 0
                    is_last = idx == len(tracker.toc_entries) - 1
                    p_el = _build_toc_entry_p(
                        style_id, title, bmk,
                        field_instr=r'TOC \o "1-3" \h \z \u' if is_first else None,
                        close_field=is_last,
                    )
                    sdt_content.append(p_el)
            break

    # 2) Locate "DANH MỤC HÌNH VẼ" and "DANH MỤC BẢNG BIỂU" in front matter and replace stale paragraphs
    def _replace_tof_section(heading_text: str, entries: List[Tuple[str, str]], seq_label: str) -> None:
        cur_children = list(body)
        h_idx = None
        for idx, ch in enumerate(cur_children[:300]):
            if ch.tag.endswith("}p") and unicodedata.normalize("NFC", _el_text(ch)).strip() == heading_text:
                h_idx = idx
                break
        if h_idx is None:
            return
        # Remove consecutive TableofFigures / empty paragraphs immediately following h_idx until next section heading/page-break
        rm_list = []
        for ch in cur_children[h_idx + 1 : h_idx + 20]:
            if not ch.tag.endswith("}p"):
                break
            txt_nfc = unicodedata.normalize("NFC", _el_text(ch)).strip()
            has_sect = ch.find(f".//{{{W_NS}}}sectPr") is not None
            has_br = ch.find(f".//{{{W_NS}}}br") is not None
            if has_sect or has_br:
                break
            if txt_nfc in ("DANH MỤC BẢNG BIỂU", "DANH MỤC KÝ HIỆU VÀ CHỮ VIẾT TẮT"):
                break
            pstyle = ch.find(f".//{{{W_NS}}}pStyle")
            st = pstyle.attrib.get(f"{{{W_NS}}}val", "") if pstyle is not None else ""
            if st == "TableofFigures" or txt_nfc == "" or "Hình" in txt_nfc or "Bảng" in txt_nfc:
                rm_list.append(ch)
            else:
                break
        for ch in rm_list:
            body.remove(ch)

        ins_at = h_idx + 1
        for idx, (title, bmk) in enumerate(entries):
            is_first = idx == 0
            is_last = idx == len(entries) - 1
            p_el = _build_toc_entry_p(
                "TableofFigures", title, bmk,
                field_instr=f'TOC \\h \\z \\c "{seq_label}"' if is_first else None,
                close_field=is_last,
            )
            body.insert(ins_at, p_el)
            ins_at += 1

    _replace_tof_section("DANH MỤC HÌNH VẼ", tracker.tof_entries, "Hình")
    _replace_tof_section("DANH MỤC BẢNG BIỂU", tracker.tot_entries, "Bảng")


# ---------------------------------------------------------------------------
# 5. Markdown Chapter Parser -> Word Elements
# ---------------------------------------------------------------------------

STRICT_TBL_CAP_RE = re.compile(r"^\*\*(Bảng\s+([A-Z0-9]+)\.(\d+))[.:]\*\*\s*(.+)$")
FIG_CAP_RE = re.compile(r"^\*\*(Hình\s+\d+\.\d+)[.:]\*\*\s*(.+)$")


def append_markdown_file(
    doc: Document,
    md_path: Path,
    tracker: StateTracker,
    is_unnumbered_h1: bool = False,
) -> Tuple[int, int]:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    fig_count = 0
    tbl_count = 0
    i = 0
    n = len(lines)

    while i < n:
        stripped = lines[i].strip()
        if not stripped or stripped == "---":
            i += 1
            continue

        # Fenced display math block (GitHub-safe ```math ... ```)
        if stripped == "```math":
            math_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                math_lines.append(lines[i])
                i += 1
            i += 1
            math_body = " ".join(x.strip() for x in math_lines).strip()
            eq_num = None
            m_tag = re.search(r"(?:\\tag\{([^}]+)\}|\\qquad\s*\\text\{\(([^)]+)\)\})\s*$", math_body)
            if m_tag:
                eq_num = (m_tag.group(1) or m_tag.group(2)).strip()
                math_body = math_body[: m_tag.start()].strip()
            peek_idx = i
            while peek_idx < n and not lines[peek_idx].strip():
                peek_idx += 1
            next_is_math = peek_idx < n and (
                lines[peek_idx].strip() == "```math" or lines[peek_idx].strip().startswith("$$")
            )
            _add_display_equation(doc, math_body, eq_num, keep_with_next=next_is_math)
            continue

        # Code block
        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            tblPr = tbl._tbl.tblPr
            _insert_in_schema_order(tblPr, parse_xml(f'<w:tblW {nsdecls("w")} w:w="8504" w:type="dxa"/>'), TBLPR_ORDER)
            _insert_in_schema_order(tblPr, parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'), TBLPR_ORDER)
            _set_table_borders(tbl, color="CBD5E1", sz="4")
            tblGrid = tbl._tbl.tblGrid
            if tblGrid is None:
                tblGrid = OxmlElement("w:tblGrid")
                tbl._tbl.insert(1, tblGrid)
            for gc in list(tblGrid):
                tblGrid.remove(gc)
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), "8504")
            tblGrid.append(gc)
            if len(code_lines) <= 22:
                _set_row_cant_split(tbl.rows[0])
            cell = tbl.rows[0].cells[0]
            tcPr = cell._tc.get_or_add_tcPr()
            _insert_in_schema_order(tcPr, parse_xml(f'<w:tcW {nsdecls("w")} w:w="8504" w:type="dxa"/>'), TCPR_ORDER)
            _set_cell_shading(cell, "F8FAFC")
            _set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run("\n".join(code_lines))
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)
            continue

        # Display math block $$...$$
        if stripped.startswith("$$"):
            if stripped.endswith("$$") and len(stripped) > 4:
                math_body = stripped[2:-2].strip()
                i += 1
            else:
                math_lines = [stripped[2:]]
                i += 1
                while i < n and not lines[i].strip().endswith("$$"):
                    math_lines.append(lines[i])
                    i += 1
                if i < n:
                    tail = lines[i].strip()[:-2]
                    if tail:
                        math_lines.append(tail)
                    i += 1
                math_body = " ".join(x.strip() for x in math_lines).strip()

            eq_num = None
            m_tag = re.search(r"(?:\\tag\{([^}]+)\}|\\qquad\s*\\text\{\(([^)]+)\)\})\s*$", math_body)
            if m_tag:
                eq_num = (m_tag.group(1) or m_tag.group(2)).strip()
                math_body = math_body[: m_tag.start()].strip()
            peek_idx = i
            while peek_idx < n and not lines[peek_idx].strip():
                peek_idx += 1
            next_is_math = peek_idx < n and (
                lines[peek_idx].strip() == "```math" or lines[peek_idx].strip().startswith("$$")
            )
            _add_display_equation(doc, math_body, eq_num, keep_with_next=next_is_math)
            continue

        # Headings
        if stripped.startswith("# "):
            title = stripped[2:].strip()
            clean_title = re.sub(r"^CHƯƠNG\s+\d+[\.:]\s*", "", title, flags=re.IGNORECASE)
            if not is_unnumbered_h1:
                clean_title = re.sub(r"^\d+\.\s+", "", clean_title)
            if is_unnumbered_h1:
                p = doc.add_paragraph(clean_title.upper(), style="Heading 1")
                p.paragraph_format.page_break_before = True
                ppr = p._p.get_or_add_pPr()
                numPr = parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>')
                _insert_in_schema_order(ppr, numPr, PPR_ORDER)
                ind = parse_xml(f'<w:ind {nsdecls("w")} w:left="0" w:firstLine="0"/>')
                _insert_in_schema_order(ppr, ind, PPR_ORDER)
                bid, bname = tracker.next_bmk("_Toc")
                _wrap_paragraph_bookmark(p, bid, bname)
                tracker.toc_entries.append((1, clean_title.upper(), bname))
            else:
                tracker.chap_num += 1
                tracker.h2_idx = 0
                tracker.h3_idx = 0
                tracker.fig_idx_in_chap = 0
                tracker.tbl_idx_in_chap = 0
                p = doc.add_paragraph(clean_title.upper(), style="Heading 1")
                ppr = p._p.get_or_add_pPr()
                _insert_in_schema_order(ppr, parse_xml(f'<w:ind {nsdecls("w")} w:left="0" w:firstLine="0"/>'), PPR_ORDER)
                if tracker.chap_num == 2:
                    p.runs[0].text = "\u00a0" + p.runs[0].text
                    spacing = OxmlElement("w:spacing")
                    spacing.set(qn("w:val"), "-7")
                    p.runs[0]._r.get_or_add_rPr().append(spacing)
                if tracker.chap_num > 1:
                    p.paragraph_format.page_break_before = True
                bid, bname = tracker.next_bmk("_Toc")
                _wrap_paragraph_bookmark(p, bid, bname)
                tracker.toc_entries.append((1, f"CHƯƠNG {tracker.chap_num}. {clean_title.upper()}", bname))
            i += 1
            continue

        if stripped.startswith("## "):
            title = re.sub(r"^\d+\.\d+\.?\s+", "", stripped[3:].strip())
            p = doc.add_paragraph(style="Heading 2")
            if is_unnumbered_h1:
                ppr = p._p.get_or_add_pPr()
                numPr = parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>')
                _insert_in_schema_order(ppr, numPr, PPR_ORDER)
                ind = parse_xml(f'<w:ind {nsdecls("w")} w:left="0" w:firstLine="0"/>')
                _insert_in_schema_order(ppr, ind, PPR_ORDER)
                toc_label = _clean_plain_math(title)
            else:
                tracker.h2_idx += 1
                tracker.h3_idx = 0
                toc_label = f"{tracker.chap_num}.{tracker.h2_idx} {_clean_plain_math(title)}"
            append_inline_runs(p, title, force_bold=True, is_heading_or_caption=True)
            bid, bname = tracker.next_bmk("_Toc")
            _wrap_paragraph_bookmark(p, bid, bname)
            tracker.toc_entries.append((2, toc_label, bname))
            i += 1
            continue

        if stripped.startswith("### "):
            title = re.sub(r"^\d+\.\d+\.\d+\.?\s+", "", stripped[4:].strip())
            p = doc.add_paragraph(style="Heading 3")
            ppr = p._p.get_or_add_pPr()
            if is_unnumbered_h1:
                numPr = parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>')
                _insert_in_schema_order(ppr, numPr, PPR_ORDER)
                ind = parse_xml(f'<w:ind {nsdecls("w")} w:left="0" w:firstLine="0"/>')
                _insert_in_schema_order(ppr, ind, PPR_ORDER)
                toc_label = _clean_plain_math(title)
            else:
                tracker.h3_idx += 1
                _insert_in_schema_order(ppr, parse_xml(f'<w:ind {nsdecls("w")} w:left="720" w:hanging="720"/>'), PPR_ORDER)
                toc_label = f"{tracker.chap_num}.{tracker.h2_idx}.{tracker.h3_idx} {_clean_plain_math(title)}"
            append_inline_runs(p, title, force_bold=True, force_italic=False, is_heading_or_caption=True)
            bid, bname = tracker.next_bmk("_Toc")
            _wrap_paragraph_bookmark(p, bid, bname)
            tracker.toc_entries.append((3, toc_label, bname))
            i += 1
            continue

        if stripped.startswith("#### "):
            title = re.sub(r"^(?:[a-z]\)|\d+\.)\s+", "", stripped[5:].strip())
            p = doc.add_paragraph(style="Heading 4")
            append_inline_runs(p, title, force_italic=True, is_heading_or_caption=True)
            i += 1
            continue

        # Table caption: **Bảng X.Y:** description or **Bảng X.Y.** description
        m_tbl_cap = STRICT_TBL_CAP_RE.match(stripped)
        if m_tbl_cap:
            chap_part = m_tbl_cap.group(2)
            item_part = m_tbl_cap.group(3)
            cap_desc = m_tbl_cap.group(4).strip()
            use_seq = chap_part.isdigit() and not is_unnumbered_h1
            if use_seq:
                tracker.tbl_idx_in_chap += 1
                item_part = str(tracker.tbl_idx_in_chap)
                chap_part = str(tracker.chap_num)
            _add_seq_caption(
                doc, tracker, "Bảng", chap_part, item_part, cap_desc,
                use_seq=use_seq, keep_with_next=True,
            )
            if cap_desc in {
                "Critical path của Baseline (V1) đến output_data[2] tại SS",
                "Critical path của V5 từ fsm_controller đến smu_re tại SS",
                "Tổng hợp kết quả Physical Verification và SDF GLS",
                "Tổng hợp kết quả PPA sau layout của viterbi_top (V5)",
            }:
                doc.paragraphs[-1].paragraph_format.page_break_before = True
            tbl_count += 1
            i += 1
            continue

        # Image: ![Hình X.Y Caption](path)
        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if m_img:
            cap_full = m_img.group(1).strip()
            img_rel = m_img.group(2).strip()
            next_line = i + 1
            while next_line < n and not lines[next_line].strip():
                next_line += 1
            if next_line < n:
                explicit_caption = FIG_CAP_RE.match(lines[next_line].strip())
                if explicit_caption:
                    cap_full = f"{explicit_caption.group(1)}. {explicit_caption.group(2)}"
                    i = next_line
            img_path = (md_path.parent / img_rel).resolve()
            if img_path.exists():
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(6)
                p_img.paragraph_format.space_after = Pt(2)
                p_img.paragraph_format.keep_together = True
                p_img.paragraph_format.keep_with_next = True
                width_cm = 15.0
                if img_path.name == "fig_2_1_conv_encoder.png":
                    width_cm = 12.5
                elif img_path.name.startswith(("fig_5_13_", "fig_5_14_")):
                    width_cm = 13.6
                dims = _png_dimensions(img_path)
                if dims is not None:
                    img_w, img_h = dims
                    if width_cm * img_h / img_w > 18.0:
                        width_cm = 18.0 * img_w / img_h
                p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))
            else:
                p_miss = doc.add_paragraph(f"[Thiếu hình vẽ: {img_rel}]")
                p_miss.alignment = WD_ALIGN_PARAGRAPH.CENTER

            m_fig = re.match(r"^Hình\s+(\d+)\.(\d+)[\.:]?\s*(.*)$", cap_full)
            if m_fig and not is_unnumbered_h1:
                tracker.fig_idx_in_chap += 1
                _add_seq_caption(
                    doc, tracker, "Hình", str(tracker.chap_num), str(tracker.fig_idx_in_chap),
                    m_fig.group(3).strip(), use_seq=True, keep_with_next=False,
                )
            else:
                p_c = doc.add_paragraph(style="Caption")
                p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_c.paragraph_format.keep_together = True
                p_c.paragraph_format.space_before = Pt(3)
                p_c.paragraph_format.space_after = Pt(8)
                append_inline_runs(
                    p_c, cap_full, font_size_pt=12, force_italic=True,
                    is_heading_or_caption=True,
                )
            fig_count += 1
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            sep_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            col_aligns: List[WD_ALIGN_PARAGRAPH] = []
            for sc in sep_cells:
                if sc.startswith(":") and sc.endswith(":"):
                    col_aligns.append(WD_ALIGN_PARAGRAPH.CENTER)
                elif sc.endswith(":"):
                    col_aligns.append(WD_ALIGN_PARAGRAPH.RIGHT)
                else:
                    col_aligns.append(WD_ALIGN_PARAGRAPH.LEFT)
            tbl_rows: List[List[str]] = []
            header = [c.strip() for c in stripped.strip("|").split("|")]
            tbl_rows.append(header)
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                row_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                tbl_rows.append(row_cells)
                i += 1
            _add_markdown_table(doc, tbl_rows, col_aligns=col_aligns)
            continue

        # Bullet list (native Word numPr numId=31 -> abstractNumId=2 dash bullet, left=720, hanging=360)
        if re.match(r"^[-*]\s+", stripped):
            item_text = re.sub(r"^[-*]\s+", "", stripped)
            p = doc.add_paragraph(style="List Paragraph")
            ppr = p._p.get_or_add_pPr()
            numPr = parse_xml(f'<w:numPr {nsdecls("w")}><w:ilvl w:val="0"/><w:numId w:val="31"/></w:numPr>')
            _insert_in_schema_order(ppr, numPr, PPR_ORDER)
            if item_text.startswith("**Reference Model:"):
                p.paragraph_format.keep_together = True
            append_inline_runs(p, item_text)
            i += 1
            continue

        # Numbered list (aligned with template List Paragraph left=720, hanging=360)
        m_num = re.match(r"^(\d+\.)\s+(.*)$", stripped)
        if m_num:
            p = doc.add_paragraph(style="List Paragraph")
            ppr = p._p.get_or_add_pPr()
            ind = parse_xml(f'<w:ind {nsdecls("w")} w:left="720" w:hanging="360"/>')
            _insert_in_schema_order(ppr, ind, PPR_ORDER)
            r_n = p.add_run(m_num.group(1) + " ")
            r_n.font.name = "Times New Roman"
            append_inline_runs(p, m_num.group(2))
            i += 1
            continue

        # IEEE Bibliography item [1], [2]... (template section 1.4: hanging indent with tab stop at 1.0 cm)
        m_bib = re.match(r"^(\[\d+\])\s+(.*)$", stripped)
        if m_bib:
            p = doc.add_paragraph(style="Normal")
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_together = True
            ppr = p._p.get_or_add_pPr()
            tabs = parse_xml(f'<w:tabs {nsdecls("w")}><w:tab w:val="left" w:pos="567"/></w:tabs>')
            _insert_in_schema_order(ppr, tabs, PPR_ORDER)
            ind = parse_xml(f'<w:ind {nsdecls("w")} w:left="567" w:hanging="567"/>')
            _insert_in_schema_order(ppr, ind, PPR_ORDER)
            r_b = p.add_run(m_bib.group(1) + "\t")
            r_b.font.name = "Times New Roman"
            r_b.font.size = Pt(12)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            append_inline_runs(p, m_bib.group(2), font_size_pt=12)
            i += 1
            continue

        # Normal paragraph (template standard firstLine="567" = 1.0 cm)
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt == "---"
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith("$$")
                or nxt.startswith("|")
                or nxt.startswith("![")
                or re.match(r"^[-*]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
                or re.match(r"^\[\d+\]\s+", nxt)
                or STRICT_TBL_CAP_RE.match(nxt)
            ):
                break
            para_lines.append(nxt)
            i += 1
        p = doc.add_paragraph(style="Normal")
        ppr = p._p.get_or_add_pPr()
        ind = parse_xml(f'<w:ind {nsdecls("w")} w:firstLine="567"/>')
        _insert_in_schema_order(ppr, ind, PPR_ORDER)
        para_text = " ".join(para_lines)
        if md_path.name.startswith("09_phu_luc") and "physical_design/macro_flow/reports/" in para_text:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if para_text.startswith(("Bảng 2.4 liệt kê", "Tổng số bit thanh ghi mức RTL",
                                 "Bảng 4.4 tổng hợp", "Hình 5.6 tổng hợp", "Để xem từng giai đoạn")):
            p.paragraph_format.keep_with_next = True
        if para_text.startswith(("So với V2, V3 giảm", "Với mỗi trạng thái đích, `surv_dec[i]`")):
            p.paragraph_format.keep_together = True
        if len(para_text) <= 220 and para_text.endswith(":"):
            peek_idx = i
            while peek_idx < n and not lines[peek_idx].strip():
                peek_idx += 1
            if peek_idx < n:
                peek = lines[peek_idx].strip()
                if (
                    STRICT_TBL_CAP_RE.match(peek)
                    or peek.startswith("|")
                    or peek.startswith("![")
                    or peek.startswith("```")
                    or peek.startswith("$$")
                    or re.match(r"^[-*]\s+", peek)
                    or re.match(r"^\d+\.\s+", peek)
                ):
                    p.paragraph_format.keep_with_next = True
        append_inline_runs(p, para_text)

    return fig_count, tbl_count


def _configure_readable_styles(doc: Document) -> None:
    """Apply readable spacing & keep-with-next on template styles while preserving OOXML CT_PPrBase order."""
    styles_el = doc.styles.element
    for st in styles_el.findall(qn("w:style")):
        sid = st.get(qn("w:styleId"))
        if sid not in ("Normal", "Heading1", "Heading2", "Heading3", "Heading4", "ListParagraph", "Caption", "TOC2", "TOC3", "TableofFigures"):
            continue
        ppr = st.find(qn("w:pPr"))
        if ppr is None:
            ppr = OxmlElement("w:pPr")
            st.insert(0 if st.find(qn("w:rPr")) is None else list(st).index(st.find(qn("w:rPr"))), ppr)
        if sid == "Normal":
            _insert_in_schema_order(ppr, OxmlElement("w:widowControl"), PPR_ORDER)
            sp = parse_xml(f'<w:spacing {nsdecls("w")} w:before="120" w:after="120" w:line="288" w:lineRule="auto"/>')
            _insert_in_schema_order(ppr, sp, PPR_ORDER)
            jc = parse_xml(f'<w:jc {nsdecls("w")} w:val="both"/>')
            _insert_in_schema_order(ppr, jc, PPR_ORDER)
        elif sid == "Heading1":
            _insert_in_schema_order(ppr, OxmlElement("w:keepNext"), PPR_ORDER)
            _insert_in_schema_order(ppr, OxmlElement("w:keepLines"), PPR_ORDER)
        elif sid == "Heading2":
            _insert_in_schema_order(ppr, OxmlElement("w:keepNext"), PPR_ORDER)
            _insert_in_schema_order(ppr, OxmlElement("w:keepLines"), PPR_ORDER)
            sp = parse_xml(f'<w:spacing {nsdecls("w")} w:before="240" w:after="120"/>')
            _insert_in_schema_order(ppr, sp, PPR_ORDER)
        elif sid == "Heading3":
            _insert_in_schema_order(ppr, OxmlElement("w:keepNext"), PPR_ORDER)
            _insert_in_schema_order(ppr, OxmlElement("w:keepLines"), PPR_ORDER)
            sp = parse_xml(f'<w:spacing {nsdecls("w")} w:before="200" w:after="80"/>')
            _insert_in_schema_order(ppr, sp, PPR_ORDER)
        elif sid == "Heading4":
            _insert_in_schema_order(ppr, OxmlElement("w:keepNext"), PPR_ORDER)
            _insert_in_schema_order(ppr, OxmlElement("w:keepLines"), PPR_ORDER)
            sp = parse_xml(f'<w:spacing {nsdecls("w")} w:before="120" w:after="60"/>')
            _insert_in_schema_order(ppr, sp, PPR_ORDER)
        elif sid == "ListParagraph":
            cs = ppr.find(qn("w:contextualSpacing"))
            if cs is not None:
                ppr.remove(cs)
            sp = parse_xml(f'<w:spacing {nsdecls("w")} w:before="40" w:after="60"/>')
            _insert_in_schema_order(ppr, sp, PPR_ORDER)
        elif sid == "Caption":
            rpr = st.find(qn("w:rPr"))
            if rpr is None:
                rpr = OxmlElement("w:rPr")
                st.append(rpr)
            old_col = rpr.find(qn("w:color"))
            if old_col is not None:
                rpr.remove(old_col)
            col = OxmlElement("w:color")
            col.set(qn("w:val"), "000000")
            rpr.append(col)
        elif sid == "TOC2":
            _insert_in_schema_order(ppr, parse_xml(f'<w:ind {nsdecls("w")} w:left="284" w:firstLine="0"/>'), PPR_ORDER)
        elif sid == "TOC3":
            _insert_in_schema_order(ppr, parse_xml(f'<w:ind {nsdecls("w")} w:left="567" w:firstLine="0"/>'), PPR_ORDER)
        elif sid == "TableofFigures":
            sp = parse_xml(f'<w:spacing {nsdecls("w")} w:before="20" w:after="60" w:line="264" w:lineRule="auto"/>')
            _insert_in_schema_order(ppr, sp, PPR_ORDER)


def _verify_docx_ooxml(out_path: Path, render_omml: bool) -> None:
    """Validate OOXML integrity, embedded media relationships, math mode, and banned artifacts."""
    R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(out_path, "r") as zf:
        names = set(zf.namelist())
        for name in names:
            if name.endswith(".xml") or name.endswith(".rels"):
                etree.fromstring(zf.read(name))

        rels_root = etree.fromstring(zf.read("word/_rels/document.xml.rels"))
        rid_map = {r.attrib["Id"]: (r.attrib["Target"], r.attrib.get("TargetMode", "")) for r in rels_root}
        doc_root = etree.fromstring(zf.read("word/document.xml"))
        for el in doc_root.iter():
            for k, v in el.attrib.items():
                if k.startswith(f"{{{R_NS}}}"):
                    if v not in rid_map:
                        raise RuntimeError(f"OOXML broken relationship ID '{v}' in document.xml")
                    tgt, mode = rid_map[v]
                    if mode != "External":
                        full = posixpath.normpath(posixpath.join("word", tgt))
                        if full not in names:
                            raise RuntimeError(f"OOXML missing relationship target '{full}'")

        omaths = doc_root.findall(f".//{{{M_NS}}}oMath")
        bar_count = 0
        if not render_omml and omaths:
            raise RuntimeError(f"Found {len(omaths)} unexpected <m:oMath> elements without --render-omml")
        if render_omml:
            if len(omaths) == 0:
                raise RuntimeError("Expected native <m:oMath> elements with --render-omml, found 0")
            for idx, omath in enumerate(omaths, 1):
                if omath.find(f".//{{{M_NS}}}oMath") is not None:
                    raise RuntimeError(f"Nested <m:oMath> found at equation #{idx}")
                text = "".join(t.text or "" for t in omath.iter(f"{{{M_NS}}}t"))
                if not text.strip():
                    raise RuntimeError(f"Empty <m:oMath> found at equation #{idx}")
                if re.search(r"\\(?:[A-Za-z]+|_)", text):
                    raise RuntimeError(f"Residual LaTeX in equation #{idx}: {text!r}")
                for lim_upp in omath.findall(f".//{{{M_NS}}}limUpp"):
                    lim = lim_upp.find(f"{{{M_NS}}}lim")
                    lim_text = "".join(t.text or "" for t in lim.iter(f"{{{M_NS}}}t")).strip() if lim is not None else ""
                    if lim_text and all(ch in _BAR_LIM_CHARS for ch in lim_text):
                        raise RuntimeError(f"Fake horizontal-bar <m:limUpp> found at equation #{idx}: {text!r}")
                for d_el in omath.findall(f".//{{{M_NS}}}d"):
                    for f_el in d_el.findall(f".//{{{M_NS}}}f"):
                        mtype = f_el.find(f"{{{M_NS}}}fPr/{{{M_NS}}}type")
                        if mtype is None or mtype.attrib.get(f"{{{M_NS}}}val") != "noBar":
                            raise RuntimeError(f"Delimiter-wrapped fraction without noBar found at equation #{idx}: {text!r}")
                bar_count += len(omath.findall(f".//{{{M_NS}}}bar"))

        media_count = sum(1 for n in names if n.startswith("word/media/"))

    d = Document(str(out_path))
    all_text = "\n".join(
        [p.text for p in d.paragraphs]
        + [c.text for t in d.tables for r in t.rows for c in r.cells]
    )
    if "**" in all_text:
        raise RuntimeError("Found leftover raw '**' markdown bold markers in built DOCX")
    banned = re.findall(r"\b(v8|v9c|v10[abc]|v11a)\b", all_text, re.I)
    if banned:
        raise RuntimeError(f"Found internal version tags in built DOCX: {sorted(set(banned))}")
    if render_omml:
        print(f"[VERIFY PASS] OOXML valid | media={media_count} | <m:oMath>={len(omaths)} | <m:bar>={bar_count} | 0 residual LaTeX | 0 fake limUpp | 0 '**' | 0 internal tags")
    else:
        print(f"[VERIFY PASS] OOXML valid | media={media_count} | <m:oMath>={len(omaths)} | 0 '**' | 0 internal tags")


def build_report(
    template_path: Path,
    chapters: List[Tuple[Path, bool]],
    out_path: Path,
    front_meta: dict,
    cover_src_path: Optional[Path] = None,
    front_src_path: Optional[Path] = None,
) -> None:
    doc = Document(str(template_path))
    _configure_readable_styles(doc)
    patch_front_matter(
        doc, front_meta, cover_src_path=cover_src_path, front_src_path=front_src_path
    )

    # Detach Section 1 break paragraph (<w:p> containing <w:sectPr>) so that
    # 00_danh_muc_ky_hieu.md is placed inside Section 1 (lowerRoman page numbers),
    # and re-insert the Section 1 break right before CHƯƠNG 1 (Section 2, start="1").
    body = doc.element.body
    sect1_p = None
    for el in list(body):
        if el.tag.endswith("}p") and el.find(f".//{{{W_NS}}}sectPr") is not None:
            sect1_p = el
            body.remove(el)
            break

    tracker = StateTracker()
    total_figs = 0
    total_tbls = 0

    front_chapters = [(p, u) for (p, u) in chapters if p.name.startswith("00_")]
    body_chapters = [(p, u) for (p, u) in chapters if not p.name.startswith("00_")]

    for md_path, unnumbered in front_chapters:
        fc, tc = append_markdown_file(doc, md_path, tracker, is_unnumbered_h1=unnumbered)
        total_figs += fc
        total_tbls += tc

    if sect1_p is not None:
        # Remove any inline page break inside sect1_p (sectPr type=nextPage already starts Section 2 on a new page)
        for br in list(sect1_p.findall(f".//{{{W_NS}}}br")):
            r_par = br.getparent()
            r_par.remove(br)
            if len(r_par) == 0 and r_par.getparent() is not None:
                r_par.getparent().remove(r_par)
        # Insert right before the final body-level <w:sectPr>
        body.insert(len(body) - 1, sect1_p)

    for md_path, unnumbered in body_chapters:
        fc, tc = append_markdown_file(doc, md_path, tracker, is_unnumbered_h1=unnumbered)
        total_figs += fc
        total_tbls += tc

    populate_dynamic_lists(doc, tracker)
    # Section 1 already specifies lowerRoman and has a separate cover footer.
    front_footer = doc.sections[0].footer.paragraphs[0]
    _append_field_run(front_footer, r"PAGE \* roman", "ii")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(
        f"Built {out_path} ({len(chapters)} chapters, {total_figs} figures, "
        f"{total_tbls} tables, TOC={len(tracker.toc_entries)}, TOF={len(tracker.tof_entries)}, TOT={len(tracker.tot_entries)})"
    )
    _verify_docx_ooxml(out_path, _RENDER_OMML)


def _chapter_sort_key(p: Path) -> Tuple[int, str]:
    """Order chapters per Mẫu ĐATN TOC & body ([306]->[308]): 00 (Front) -> 01..07 (Chapters) -> 08 (Tài liệu tham khảo) -> 09 (Phụ lục)."""
    if p.name.startswith("00_"):
        return (0, p.name)
    return (10, p.name)


def main() -> None:
    report_dir = Path(__file__).resolve().parent.parent
    default_template = report_dir / "templates" / "hust_base.docx"
    default_out = report_dir / "Bao_cao_BTL_VLSI_Viterbi_Decoder.docx"

    parser = argparse.ArgumentParser(description="Build HUST DOCX from Markdown chapters")
    parser.add_argument("--template", type=Path, default=default_template)
    parser.add_argument("--cover-src", type=Path, default=None)
    parser.add_argument("--front-src", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=default_out)
    parser.add_argument("--chapters", type=Path, nargs="+", default=None)
    parser.add_argument("--render-omml", action=argparse.BooleanOptionalAction, default=True, help="Convert LaTeX math to native Word OMML equations")
    parser.add_argument("--include-all-tot", action="store_true", help="Include unnumbered/appendix tables in TOT")
    args = parser.parse_args()

    global _RENDER_OMML, _INCLUDE_ALL_TOT
    _RENDER_OMML = args.render_omml
    _INCLUDE_ALL_TOT = args.include_all_tot

    front_meta = {
        "acknowledgment": (
            "Trước hết, chúng em xin gửi lời cảm ơn chân thành đến TS. Nguyễn Vũ Thắng, giảng viên học phần "
            "Thiết kế VLSI, đã tận tình giảng dạy và hướng dẫn chúng em trong suốt quá trình học tập và "
            "thực hiện bài tập lớn với đề tài “Thiết kế bộ giải mã Viterbi”.\n\n"
            "Những kiến thức thầy truyền đạt trong quá trình giảng dạy đã giúp chúng em có được nền tảng "
            "cần thiết để tiếp cận và thực hành quy trình thiết kế vi mạch số. Bên cạnh đó, sự hướng dẫn "
            "và những ý kiến đóng góp của thầy trong quá trình thực hiện đề tài đã giúp chúng em nhận ra "
            "những thiếu sót, từng bước hoàn thiện thiết kế và báo cáo của nhóm.\n\n"
            "Mặc dù đã có nhiều cố gắng, song do kiến thức và kinh nghiệm thực tế còn hạn chế, bài làm của "
            "chúng em khó tránh khỏi những thiếu sót. Chúng em rất mong nhận được những ý kiến nhận xét "
            "và góp ý của thầy để có thể hoàn thiện hơn kiến thức cũng như kỹ năng thiết kế vi mạch của mình.\n\n"
            "Cuối cùng, chúng em xin kính chúc thầy luôn mạnh khỏe, hạnh phúc và thành công trong công tác "
            "giảng dạy và nghiên cứu khoa học.\n\n"
            "Chúng em xin chân thành cảm ơn!"
        ),
    }

    chapter_paths = args.chapters or sorted((report_dir / "chapters").glob("*.md"))
    sorted_paths = sorted(chapter_paths, key=_chapter_sort_key)
    chap_list = []
    for p in sorted_paths:
        unnumbered = p.name.startswith("00_") or any(k in p.name.lower() for k in ("08_tai_lieu", "09_phu_luc", "reference", "tai_lieu"))
        chap_list.append((p, unnumbered))

    build_report(
        args.template,
        chap_list,
        args.out,
        front_meta,
        cover_src_path=args.cover_src,
        front_src_path=args.front_src,
    )


if __name__ == "__main__":
    main()
