#! env python

"""
Interpolate font weights, based on a 400 and a 700 weight font. This
will probably require a ton of tweaks for the extreme weights (100,
200, 800 and 900), but it will probably be a good start.
For Dinsical, the 300, 500, 600 and 800 are usable as is.
"""

from fontParts.world import OpenFont, NewFont
from fontTools.misc import transform

import argparse
import sys

def _copy_interpolated_anchors(dest, src1, src2, factor):
    """Interpolate anchors between src1 and src2 into dest.
    fontParts' glyph.interpolate() silently drops anchors; this restores them."""
    if not src1.anchors:
        return
    dest.clearAnchors()
    if len(src1.anchors) == len(src2.anchors):
        for a1, a2 in zip(src1.anchors, src2.anchors):
            x = round(a1.x + factor * (a2.x - a1.x))
            y = round(a1.y + factor * (a2.y - a1.y))
            dest.appendAnchor(a1.name, (x, y))
    else:
        # Count mismatch — copy from src1 unchanged
        for a1 in src1.anchors:
            dest.appendAnchor(a1.name, (a1.x, a1.y))


def dedup_list(mylist):
    mylist = list(dict.fromkeys(mylist))


def sort_font_glyphs(f):
    sort_descriptor = [
        dict(type="alphabetical", ascending=True, allowPseudoUnicode=True),
        dict(type="unicode", ascending=True, allowPseudoUnicode=True)
        ]
    newGlyphOrder = f.naked().unicodeData.sortGlyphNames(f.glyphOrder, sortDescriptors=sort_descriptor)
    f.glyphOrder = newGlyphOrder


def interpolate_font(src1, src2, dest, weight):
    # get fonts
    font1 = OpenFont(src1)
    font2 = OpenFont(src2)
    # Note that we're not saving the new font to the original file, so this is safe
    newfont = OpenFont(src1)

    # Calibrated factor: piecewise-linear mapping of Dinsical weight integer
    # (3=Light … 9=Black) to the *previously shipped* release interpolation
    # factor. The committed Glyphs masters are now rebased so source Regular
    # and source Bold already match the shipped wght=400 and wght=700 outputs.
    #
    # To keep every generated release weight identical after that rebase, we:
    #   1. compute the old shipped factor for the requested weight
    #   2. renormalize it into the new master space where
    #        source Regular = 0
    #        source Bold    = 1
    #
    # Legacy shipped factors, anchored off I stem widths:
    #   weight 3 (Light,    wght 300)  → factor -0.211
    #   weight 4 (Regular,  wght 400)  → factor  0.298
    #   weight 5 (Medium,   wght 500)  → factor  0.6792452830188679
    #   weight 6 (SemiBold, wght 600)  → factor  1.0615
    #   weight 7 (Bold,     wght 700)  → factor  1.1320754716981132
    #   weight 8 (Heavy,    wght 800)  → factor  1.5705
    #   weight 9 (Black,    wght 900)  → factor  1.825
    _LEGACY_OUTPUT_ANCHORS = [
        (3, -0.211),
        (4, 0.298),
        (5, 0.6792452830188679),
        (6, 1.0615),
        (7, 1.1320754716981132),
        (8, 1.5705),
        (9, 1.825),
    ]
    def _piecewise_factor(w, anchors):
        for i in range(len(anchors) - 1):
            w0, f0 = anchors[i]
            w1, f1 = anchors[i + 1]
            if w <= w1:
                return f0 + (w - w0) / (w1 - w0) * (f1 - f0)
        w0, f0 = anchors[-2]; w1, f1 = anchors[-1]
        return f1 + (w - w1) / (w1 - w0) * (f1 - f0)

    legacy_factor = _piecewise_factor(weight, _LEGACY_OUTPUT_ANCHORS)
    source_regular_factor = _piecewise_factor(4, _LEGACY_OUTPUT_ANCHORS)
    source_bold_factor = _piecewise_factor(7, _LEGACY_OUTPUT_ANCHORS)
    factor = ((legacy_factor - source_regular_factor) /
              (source_bold_factor - source_regular_factor))

    incompatibilities = 0

    # iterate over the glyph names
    for glyphName in set(font1.keys()).union(font2.keys()):

        # if this glyph is not available in one of the masters, skip it
        if glyphName not in font1:
            print(f'{glyphName} not in {font1}, skipping…')
            continue
        if glyphName not in font2:
            print(f'{glyphName} not in {font2}, skipping…')
            continue

        # if the glyph does not exist in the destination font, create it
        if glyphName not in newfont:
            newfont.newGlyph(glyphName)

        compatible, report = font1[glyphName].isCompatible(font2[glyphName])
        if not compatible:
            incompatibilities += 1
            print(report)

        # interpolate glyph
        # print(f'interpolating {glyphName}…')
        newfont[glyphName].interpolate(factor, font1[glyphName], font2[glyphName])
        newfont[glyphName].unicode = font1[glyphName].unicode
        # fontParts silently drops anchors during interpolation; restore them
        _copy_interpolated_anchors(
            newfont[glyphName], font1[glyphName], font2[glyphName], factor
        )

    newfont.kerning.interpolate(factor, font1.kerning, font2.kerning)

    sort_font_glyphs(newfont)

    weight_names = {1: 'Hairline', 2: 'Thin', 3: 'Light', 4: 'Regular', 5: 'Medium', 6: 'SemiBold', 7: 'Bold', 8: 'Heavy', 9: 'Black'}
    family_name = font1.info.familyName
    weight_name = weight_names[weight]
    simple_style = "regular"
    if weight == 7:
        simple_style = "bold"
    style_name = weight_name
    #newfont.info.openTypeNamePreferredFamilyName = family_name
    #newfont.info.openTypeNamePreferredSubfamilyName = style_name
    #newfont.info.openTypeNameUniqueID = TBD
    newfont.info.openTypeOS2WeightClass = weight * 100
    newfont.info.postscriptFontName = (family_name + '-' + weight_name).replace(' ', '')
    newfont.info.postscriptFullName = family_name + ' ' + style_name
    newfont.info.postscriptWeightName = weight_name
    if weight in weight_names:
        newfont.info.styleMapFamilyName = family_name + ' ' + weight_names[weight]
    else:
        newfont.info.styleMapFamilyName = family_name
    newfont.info.styleMapStyleName = simple_style
    newfont.info.styleName = weight_name
    newfont.info.openTypeOS2Panose[2] = weight + 1

    # done!
    newfont.save(dest)

    print("{0} incompatibilities seen between {1} and {2} creating {3}".format(incompatibilities, src1, src2, dest))
    if incompatibilities > 0:
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Interpolate between two fonts")
    parser.add_argument("--dest", nargs=1, required=True)
    parser.add_argument("--weight", nargs=1, required=True, type=int)
    parser.add_argument("file", nargs=2)
    args = parser.parse_args()
    interpolate_font(args.file[0], args.file[1], args.dest[0], args.weight[0])
    sys.exit(0)


main()
# vim: ai ts=4 sts=4 et sw=4 ft=python
