#!/usr/bin/env python3
"""
ttf-to-otf.py
Converts an unhinted static TTF to a CFF-flavoured OTF with the same glyphs,
metrics, layout tables and names. Quadratic curves convert to cubic exactly.

Usage:
    uv run --with fonttools python tools/ttf-to-otf.py IN_TTF OUT_OTF
"""

import sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont


def main():
    src, dst = sys.argv[1:3]
    font = TTFont(src)
    glyph_set = font.getGlyphSet()
    hmtx = font["hmtx"].metrics
    char_strings = {}
    for name in font.getGlyphOrder():
        width = hmtx[name][0]
        pen = T2CharStringPen(width, glyph_set)
        glyph_set[name].draw(pen)
        char_strings[name] = pen.getCharString()
        bounds = BoundsPen(glyph_set)
        glyph_set[name].draw(bounds)
        hmtx[name] = (width, round(bounds.bounds[0]) if bounds.bounds else 0)

    for tag in ("glyf", "loca", "fpgm", "prep", "cvt ", "gasp"):
        if tag in font:
            del font[tag]
    font.sfntVersion = "OTTO"

    names = font["name"]
    fb = FontBuilder(font=font)
    fb.setupCFF(
        names.getDebugName(6),
        {
            "FullName": names.getDebugName(4),
            "FamilyName": names.getDebugName(16) or names.getDebugName(1),
            "Weight": names.getDebugName(17) or names.getDebugName(2),
            "version": "%.3f" % font["head"].fontRevision,
        },
        char_strings,
        {},
    )
    fb.setupMaxp()
    font["post"].formatType = 3.0
    font.save(dst)


main()
