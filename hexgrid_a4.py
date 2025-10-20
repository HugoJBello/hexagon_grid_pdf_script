#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Generate an A4 PDF with a hexagonal tiled pattern — either bounded or overflowing.

Examples:
  # classic bounded grid (inside margins)
  python hexgrid_a4.py --hex-size-mm 8

  # overflow grid (bleeds past edges, continuous look)
  python hexgrid_a4.py --hex-size-mm 8 --overflow

  # landscape, light gray lines, white background
  python hexgrid_a4.py --hex-size-mm 10 --orientation landscape --color "#888" --bg "#fff"

  # heavy stroke, large hexes, overflow
  python hexgrid_a4.py --hex-size-mm 20 --overflow --stroke-pt 1.2
"""

import argparse
import math
import sys
from typing import Tuple, List
import fitz  # PyMuPDF

PT_PER_INCH = 72.0
MM_PER_INCH = 25.4
PT_PER_MM = PT_PER_INCH / MM_PER_INCH

A4_PORTRAIT = (595.275590551, 841.88976378)
A4_LANDSCAPE = (A4_PORTRAIT[1], A4_PORTRAIT[0])


# ---------- Helpers ----------

def parse_color(s: str) -> Tuple[float, float, float]:
    """Parse #RGB/#RRGGBB or 'r,g,b' floats."""
    s = s.strip()
    if "," in s:
        vals = [float(x) for x in s.split(",")]
        if len(vals) != 3:
            raise ValueError("Need three comma-separated components")
        return tuple(max(0, min(1, v)) for v in vals)
    if s.startswith("#"):
        s = s[1:]
        if len(s) == 3:
            r, g, b = [int(x * 2, 16) for x in s]
        elif len(s) == 6:
            r, g, b = int(s[:2], 16), int(s[2:4], 16), int(s[4:], 16)
        else:
            raise ValueError("Invalid hex color")
        return (r/255, g/255, b/255)
    raise ValueError("Invalid color format")


def hex_vertices_pointy_top(cx: float, cy: float, a: float) -> List[fitz.Point]:
    """Return 6 vertices of a pointy-top hex centered at (cx, cy)."""
    return [fitz.Point(cx + a * math.cos(math.radians(-90 + 60*i)),
                       cy + a * math.sin(math.radians(-90 + 60*i))) for i in range(6)]


# ---------- Grid Drawing ----------

def draw_hex_grid(
    page: fitz.Page,
    page_w: float,
    page_h: float,
    edge_len: float,
    margin: float,
    stroke_width: float,
    stroke_rgb: Tuple[float, float, float],
    overflow: bool,
):
    """Draw either bounded or overflowing hex grid."""
    a = edge_len
    width = math.sqrt(3) * a
    y_step = 1.5 * a

    shape = page.new_shape()

    if overflow:
        x_min = -width
        x_max = page_w + width
        y_min = -a
        y_max = page_h + a
    else:
        x_min = margin
        x_max = page_w - margin
        y_min = margin
        y_max = page_h - margin

    row = 0
    cy = (y_min + a) if overflow else (y_min + a)
    while cy - a <= y_max:
        x_offset = width / 2 if (row % 2 == 1) else 0
        cx = x_min + x_offset
        while cx - width/2 <= x_max:
            pts = hex_vertices_pointy_top(cx, cy, a)
            if overflow or (margin <= cx <= page_w - margin and margin <= cy <= page_h - margin):
                shape.draw_polyline(pts + [pts[0]])
            cx += width
        row += 1
        cy += y_step

    shape.finish(color=stroke_rgb, fill=None, width=stroke_width)
    shape.commit()


# ---------- CLI ----------

def main():
    ap = argparse.ArgumentParser(description="Generate an A4 PDF with hexagonal grid.")
    ap.add_argument("--hex-size-mm", type=float, required=True, help="Edge length of hexagons (mm).")
    ap.add_argument("--margin-mm", type=float, default=8.0, help="Margin for bounded mode (mm).")
    ap.add_argument("--stroke-pt", type=float, default=0.7, help="Stroke width (pt).")
    ap.add_argument("--color", type=str, default="#000000", help="Stroke color (#RGB/#RRGGBB or r,g,b).")
    ap.add_argument("--bg", type=str, default=None, help="Background color.")
    ap.add_argument("--orientation", choices=["portrait", "landscape"], default="portrait")
    ap.add_argument("--overflow", action="store_true", help="Draw grid overflowing past page edges.")
    ap.add_argument("--output", type=str, default=None, help="Output file name.")
    args = ap.parse_args()

    page_w, page_h = (A4_PORTRAIT if args.orientation == "portrait" else A4_LANDSCAPE)
    edge_len = args.hex_size_mm * PT_PER_MM
    margin = args.margin_mm * PT_PER_MM
    stroke_rgb = parse_color(args.color)
    bg_rgb = parse_color(args.bg) if args.bg else None

    mode = "overflow" if args.overflow else "bounded"
    outname = args.output or f"hexgrid_{mode}_{int(args.hex_size_mm)}mm_{args.orientation}.pdf"

    doc = fitz.open()
    page = doc.new_page(width=page_w, height=page_h)
    if bg_rgb:
        page.draw_rect(fitz.Rect(0, 0, page_w, page_h), fill=bg_rgb)

    draw_hex_grid(page, page_w, page_h, edge_len, margin, args.stroke_pt, stroke_rgb, args.overflow)
    doc.save(outname)
    doc.close()
    print(f"Saved: {outname}")


if __name__ == "__main__":
    main()

