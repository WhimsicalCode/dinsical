#!/usr/bin/env python3
"""
instance-static.py
Cuts one static Dinsical weight out of a one-axis (wght) web variable font.

Static fonts used to be compiled from interpolated UFOs of their own, which
drifted from the variable font: the italics swapped only `a` for its
single-storey `.ss02` form, leaving the accented a's and their kerning on the
double-storey glyph. Instancing the variable font makes every static weight
measure and draw exactly as the variable font does at that weight.

Usage:
    uv run --with fonttools python tools/instance-static.py \
        IN_VF OUT_TTF WEIGHT_CLASS WEIGHT_NAME (upright|italic)

WEIGHT_NAME is the style name without "Italic", such as Regular or SemiBold.
"""

import sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer


def set_name(name_table, name_id, value):
    name_table.removeNames(nameID=name_id)
    name_table.setName(value, name_id, 3, 1, 0x0409)


def feature_name_ids(font):
    """Name IDs the GSUB/GPOS features point at (stylistic set names)."""
    ids = set()
    for tag in ("GSUB", "GPOS"):
        if tag not in font:
            continue
        for record in font[tag].table.FeatureList.FeatureRecord:
            params = record.Feature.FeatureParams
            for attr in ("UINameID", "FeatUILabelNameID", "FeatUITooltipTextNameID", "SampleTextNameID"):
                if params is not None and getattr(params, attr, None):
                    ids.add(getattr(params, attr))
    return ids


def apply_rvrn_to_cmap(font):
    """Point the cmap at the glyphs the variable font's rvrn feature swaps in
    (italic `a` -> `a.ss02` and its accented forms), so text renders right even
    in apps that don't apply rvrn to a static font."""
    gsub = font["GSUB"].table
    lookups = set()
    for record in gsub.FeatureList.FeatureRecord:
        if record.FeatureTag == "rvrn":
            lookups.update(record.Feature.LookupListIndex)
    mapping = {}
    for index in sorted(lookups):
        for sub in gsub.LookupList.Lookup[index].SubTable:
            if hasattr(sub, "ExtSubTable"):
                sub = sub.ExtSubTable
            mapping.update(getattr(sub, "mapping", {}) or {})
    if not mapping:
        return 0
    for table in font["cmap"].tables:
        for code, glyph in list(table.cmap.items()):
            if glyph in mapping:
                table.cmap[code] = mapping[glyph]
    return len(mapping)


def main():
    src, dst, weight, weight_name, style = sys.argv[1:6]
    weight = int(weight)
    italic = style == "italic"

    font = TTFont(src)
    font = instancer.instantiateVariableFont(font, {"wght": weight})
    # The web VFs carry gftools' non-hinting prep and gasp; the build hints
    # each static with ttfautohint, which wants an unhinted font.
    for tag in ("STAT", "fpgm", "prep", "cvt ", "gasp"):
        if tag in font:
            del font[tag]
    if italic:
        apply_rvrn_to_cmap(font)

    # The static names Dinsical has always shipped: RIBBI style-linked on
    # nameIDs 1/2 ("Dinsical Bold" / "Bold Italic"), every other weight its
    # own family ("Dinsical SemiBold" / "Italic").
    bold = weight_name == "Bold"
    regular = weight_name == "Regular"
    style_name = (weight_name + " Italic" if not regular else "Italic") if italic else weight_name
    ps_style = (weight_name if not (regular and italic) else "") + ("Italic" if italic else "")
    name = font["name"]
    set_name(name, 1, f"Dinsical {weight_name}")
    subfamily = {(True, True): "Bold Italic", (True, False): "Bold", (False, True): "Italic"}.get((bold, italic), "Regular")
    set_name(name, 2, subfamily)
    set_name(name, 3, "Dinsical")
    set_name(name, 4, f"Dinsical {style_name}" if not (regular and italic) else "Dinsical Italic")
    set_name(name, 6, f"Dinsical-{ps_style}")
    set_name(name, 16, "Dinsical")
    set_name(name, 17, style_name)
    keep = set(range(0, 25)) | feature_name_ids(font)
    for record in list(name.names):
        if record.nameID not in keep:
            name.names.remove(record)

    os2 = font["OS/2"]
    os2.usWeightClass = weight
    os2.panose.bWeight = weight // 100 + 1
    os2.panose.bLetterForm = 10 if italic else 3
    os2.fsSelection &= ~(0x0001 | 0x0020 | 0x0040)
    os2.fsSelection |= (0x0001 if italic else 0) | (0x0020 if bold else 0) | (0x0040 if not italic and not bold else 0)
    font["head"].macStyle = (0x0001 if bold else 0) | (0x0002 if italic else 0)
    font["post"].italicAngle = -10.0 if italic else 0.0

    font.save(dst)


main()
