#!/usr/bin/env python3
"""Generate IEEE/monochrome WaveDrom JSON, SVG, and 300 DPI PNG timing diagrams."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "archive" / "v3" / "diagrams_v3" / "wavedrom"
OUT_DIR = ROOT / "diagrams"

OUT_NAMES: dict[str, str] = {
    "fig_2_1_top_timing.json": "fig_3_2_top_timing",
    "fig_3_3_fsm_timing.json": "fig_3_5_fsm_timing",
    "fig_3_7_acsu_timing.json": "fig_3_9_acsu_timing",
    "fig_3_9_smu_timing.json": "fig_3_11_smu_timing",
}

CYC_TOCK = "C0 C1 C2 C3 C4 C5 C6 C7 C8 C9 C10 C11 C12 C13"

# Strict IEEE monochrome / single-highlight rules:
# - '=' (white) for buses; 'x' (monochrome hatched) for Don't Care.
# - Single subtle highlight '3' (.s8 -> #E5E7EB) ONLY on final winning result / DONE state.
OVERRIDES: dict[str, dict[str, str]] = {
    "fig_2_1_top_timing.json": {
        "input_data[15:0]": "x=.x..=x.....",
        "output_data[7:0]": "=...=======3.",
    },
    "fig_3_3_fsm_timing.json": {
        "input_data[15:0]": "x=.x..=x.....",
        "state[1:0]": "=.==.......3=",
    },
    "fig_3_7_acsu_timing.json": {
        "pm_s01[4:0]": "=..====.===3.",
    },
    "fig_3_9_smu_timing.json": {
        "hist_s01[7:0]": "=....======3.",
    },
}


def _tune_ieee_monochrome_svg(svg_text: str) -> str:
    """Adjust WaveDrom lowkey CSS to crisp IEEE monochrome print ink."""
    replacements = [
        (".muted{fill:#aaa}", ".muted{fill:#374151}"),
        (".info{fill:#0041c4}", ".info{fill:#111827}"),
        (".s1{fill:none;stroke:#606060;stroke-width:0.75px", ".s1{fill:none;stroke:#111827;stroke-width:1.05px"),
        (".s2{fill:none;stroke:#606060;stroke-width:0.5", ".s2{fill:none;stroke:#4B5563;stroke-width:0.6"),
        (".s3{color:#000;fill:none;stroke:#606060;stroke-width:0.75px", ".s3{color:#000;fill:none;stroke:#9CA3AF;stroke-width:0.75px"),
        (".s6{fill:#606060", ".s6{fill:#111827"),
        ("fill:#eaeaea", "fill:#E5E7EB"),
    ]
    for old, new in replacements:
        svg_text = svg_text.replace(old, new)
    return svg_text


def _render_svg_to_png(svg_path: Path, png_path: Path, scale: int = 3) -> None:
    svg_text = svg_path.read_text(encoding="utf-8")
    m_vb = re.search(r'viewBox="0 0 (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)"', svg_text)
    if not m_vb:
        raise RuntimeError(f"Missing viewBox in {svg_path}")
    vb_w = int(float(m_vb.group(1))) + 40
    vb_h = int(float(m_vb.group(2))) + 40

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        html_path = tmp / "wave.html"
        raw_png = tmp / "raw.png"
        html_path.write_text(
            f'<!doctype html><html><body style="margin:12px;background:#ffffff;">{svg_text}</body></html>',
            encoding="utf-8",
        )
        subprocess.run(
            [
                "google-chrome",
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                f"--window-size={vb_w},{vb_h}",
                f"--force-device-scale-factor={scale}",
                f"--screenshot={raw_png}",
                html_path.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with Image.open(raw_png) as im:
            rgb = im.convert("RGB")
            bg = Image.new("RGB", rgb.size, (255, 255, 255))
            diff = ImageChops.difference(rgb, bg)
            bbox = diff.getbbox()
            if bbox:
                rgb = rgb.crop(bbox)
            padded = ImageOps.expand(rgb, border=30, fill=(255, 255, 255))
            padded.save(png_path, dpi=(300, 300))


def build_all() -> None:
    if not SRC_DIR.is_dir():
        print(
            f"Note: WaveDrom JSON sources not found at {SRC_DIR} (stored only in local archive).\n"
            "All timing diagram PNGs are already pre-built in report/diagrams/."
        )
        raise SystemExit(1)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for fname, sig_map in OVERRIDES.items():
        data = json.loads((SRC_DIR / fname).read_text(encoding="utf-8"))
        for sig in data.get("signal", []):
            name = sig.get("name", "")
            if name in sig_map:
                sig["wave"] = sig_map[name]
        data["head"] = {"tock": CYC_TOCK}
        data["config"] = {"skin": "lowkey", "hscale": 2}

        out_stem = OUT_NAMES.get(fname, Path(fname).stem)
        json_path = OUT_DIR / f"{out_stem}.json"
        svg_path = json_path.with_suffix(".svg")
        png_path = json_path.with_suffix(".png")

        json_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        subprocess.run(
            ["npx", "-y", "wavedrom-cli", "-i", str(json_path), "-s", str(svg_path)],
            check=True,
        )
        tuned = _tune_ieee_monochrome_svg(svg_path.read_text(encoding="utf-8"))
        svg_path.write_text(tuned, encoding="utf-8")
        _render_svg_to_png(svg_path, png_path)
        print("Built", png_path)


if __name__ == "__main__":
    build_all()
