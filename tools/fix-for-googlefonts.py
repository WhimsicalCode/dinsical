#!/usr/bin/env python3
"""
fix-for-googlefonts.py
Patches the Dinsical variable font after fontmake export.

Issues addressed here (all fixable without a full rebuild):
  • head.fontRevision updated to match name table version
  • PostScript name (nameID 6) must be "Dinsical-Regular"
  • Vendor URL updated to repository URL
  • Subfamily name (nameID 2) restored / confirmed as "Regular"
  • fvar instance names follow Google Fonts conventions:
      – "XItalic"   → "X Italic"
      – "Heavy"     → "ExtraBold" (wght=800 per GF axis registry)
  • STAT axis-value names fixed:
      – slnt axis NAME: "Italic" → "Slant"
      – wdth=100: "Regular"/"Default" → "Normal" (fresh nameID, not shared)
      – wght=800: "Heavy" → "ExtraBold" (nameID shared with fvar instances)
      – slnt=0:   "Regular"/"Default" → "Default" (fresh dedicated nameID)
      – slnt=-10: AxisValue REMOVED (GF axis registry only allows "Default"
                  for slnt; any other name triggers STAT/axisregistry FAIL)

Usage (from repo root):
    uv run --with fonttools python tools/fix-for-googlefonts.py
    uv run --with fonttools python tools/fix-for-googlefonts.py fonts/ttf/Dinsical[slnt,wght].ttf
"""

import array
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

DEFAULT_FONT = Path("fonts/ttf/Dinsical[slnt,wght].ttf")

NEW_VENDOR_URL = "https://github.com/WhimsicalCode/dinsical"

# fvar instance renames: old exact name → new name
INSTANCE_RENAMES = {
    "LightItalic": "Light Italic",
    "MediumItalic": "Medium Italic",
    "SemiBoldItalic": "SemiBold Italic",
    "BoldItalic": "Bold Italic",
    "Heavy": "ExtraBold",
    "HeavyItalic": "ExtraBold Italic",
    "BlackItalic": "Black Italic",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def set_name_all_platforms(name_table, name_id, value):
    """Update an existing nameID on every record that has it."""
    changed = False
    for rec in name_table.names:
        if rec.nameID == name_id:
            old = rec.toUnicode()
            if old != value:
                rec.string = (
                    value.encode("utf-16-be") if rec.isUnicode()
                    else value.encode("latin-1", "replace")
                )
                changed = True
    return changed


def alloc_name(name_table, value):
    """Allocate a fresh nameID for value and return it."""
    used = {r.nameID for r in name_table.names}
    nid = max(max(used), 300) + 1
    name_table.setName(value, nid, 3, 1, 0x0409)
    name_table.setName(value, nid, 1, 0, 0x0000)
    return nid


# ---------------------------------------------------------------------------
# 2. Name table
# ---------------------------------------------------------------------------

def fix_name_table(font, version_str):
    """
    • nameID 2  → "Regular"
    • nameID 6  → "Dinsical-Regular"
    • nameID 11 → updated vendor URL
    • head.fontRevision → parsed from version_str (e.g. "1.011")
    """
    name = font["name"]
    changed = False

    updates = {
        2:  "Regular",
        6:  "Dinsical-Regular",
        11: NEW_VENDOR_URL,
    }
    for nid, val in updates.items():
        old = name.getDebugName(nid) or ""
        if old != val:
            print(f"  nameID {nid}: {old!r} → {val!r}")
            set_name_all_platforms(name, nid, val)
            if not any(r.nameID == nid for r in name.names):
                name.setName(val, nid, 3, 1, 0x0409)
            changed = True

    # head.fontRevision — derive from version string (e.g. "1.011" → 1.011)
    try:
        target_rev = float(version_str)
    except (ValueError, TypeError):
        target_rev = None

    if target_rev is not None:
        rev = font["head"].fontRevision
        if abs(rev - target_rev) > 0.001:
            print(f"  head.fontRevision: {rev:.4f} → {target_rev:.3f}")
            font["head"].fontRevision = target_rev
            changed = True

    return changed


# ---------------------------------------------------------------------------
# 3. fvar instances
# ---------------------------------------------------------------------------

def fix_fvar_instances(font):
    """Rename fvar instances to match Google Fonts naming conventions."""
    fvar = font["fvar"]
    name = font["name"]
    changed = False

    for inst in fvar.instances:
        nid = inst.subfamilyNameID
        old_name = name.getDebugName(nid) or ""
        new_name = INSTANCE_RENAMES.get(old_name)
        if new_name and new_name != old_name:
            print(f"  fvar instance: {old_name!r} → {new_name!r}  (nameID {nid})")
            set_name_all_platforms(name, nid, new_name)
            changed = True

    return changed


# ---------------------------------------------------------------------------
# 4. Default fvar instance postScriptNameID
# ---------------------------------------------------------------------------

def fix_default_instance_ps_name(font):
    """
    The default instance record (wght=400, wdth=100, slnt=0) must have its
    postScriptNameID set to nameID 6 (or a nameID with the same value).
    """
    fvar = font["fvar"]
    name = font["name"]
    default_coords = {ax.axisTag: ax.defaultValue for ax in fvar.axes}

    changed = False
    for inst in fvar.instances:
        is_default = all(
            abs(inst.coordinates.get(t, 99999) - v) < 0.1
            for t, v in default_coords.items()
        )
        if not is_default:
            continue
        ps_name = name.getDebugName(inst.postscriptNameID) if inst.postscriptNameID else None
        expected = name.getDebugName(6)
        if ps_name != expected:
            print(f"  Default instance postScriptNameID: {ps_name!r} (ID={inst.postscriptNameID}) "
                  f"→ ID=6 ({expected!r})")
            inst.postscriptNameID = 6
            changed = True
    return changed


# ---------------------------------------------------------------------------
# 5. STAT table
# ---------------------------------------------------------------------------

def fix_stat(font):
    """
    Fix STAT axis names and axis-value names to comply with GF Axis Registry.
    """
    if "STAT" not in font:
        print("  No STAT table — skipping")
        return False

    stat = font["STAT"].table
    name = font["name"]

    if not stat.DesignAxisRecord or not stat.AxisValueArray:
        print("  STAT has no DesignAxisRecord or AxisValueArray — skipping")
        return False

    axis_list = [ax.AxisTag for ax in stat.DesignAxisRecord.Axis]
    changed = False

    # Fix the slnt AXIS NAME ("Italic" → "Slant")
    for ax in stat.DesignAxisRecord.Axis:
        if ax.AxisTag == "slnt":
            old = name.getDebugName(ax.AxisNameID) or ""
            if old != "Slant":
                print(f"  STAT slnt axis name: {old!r} → 'Slant'  (nameID {ax.AxisNameID})")
                set_name_all_platforms(name, ax.AxisNameID, "Slant")
                changed = True

    # Process AxisValueArray
    to_remove_indices = []

    for i, av in enumerate(stat.AxisValueArray.AxisValue):
        fmt = av.Format
        if fmt not in (1, 2, 3):
            continue

        axis_tag = axis_list[av.AxisIndex]
        val = av.Value if fmt != 2 else av.NominalValue
        old_name_str = name.getDebugName(av.ValueNameID) or ""

        # wdth=100: must be "Normal" (GF axis registry)
        if axis_tag == "wdth" and abs(val - 100.0) < 0.1:
            if old_name_str != "Normal":
                new_id = alloc_name(name, "Normal")
                print(f"  STAT wdth=100: {old_name_str!r} → 'Normal'  (new nameID {new_id})")
                av.ValueNameID = new_id
                changed = True

        # slnt=0: must be "Default" with a dedicated nameID (not shared with nameID 2)
        elif axis_tag == "slnt" and abs(val - 0.0) < 0.1:
            if av.ValueNameID == 2 or old_name_str != "Default":
                new_id = alloc_name(name, "Default")
                print(f"  STAT slnt=0: {old_name_str!r} (nameID {av.ValueNameID}) "
                      f"→ 'Default' (nameID {new_id})")
                av.ValueNameID = new_id
                changed = True

        # slnt=-10: no valid GF registry name → remove this AxisValue
        elif axis_tag == "slnt" and abs(val - (-10.0)) < 0.1:
            print(f"  STAT slnt=-10: removing AxisValue (named {old_name_str!r}) "
                  f"— no valid GF registry name for non-default slnt values")
            to_remove_indices.append(i)
            changed = True

    if to_remove_indices:
        stat.AxisValueArray.AxisValue = [
            av for j, av in enumerate(stat.AxisValueArray.AxisValue)
            if j not in to_remove_indices
        ]

    return changed


# ---------------------------------------------------------------------------
# 6. avar table
# ---------------------------------------------------------------------------

def fix_avar_table(font):
    """Add a trivial linear avar table if absent."""
    if "avar" in font:
        return False
    from fontTools.ttLib import newTable
    avar = newTable("avar")
    avar.segments = {}
    for axis in font["fvar"].axes:
        avar.segments[axis.axisTag] = {-1.0: -1.0, 0.0: 0.0, 1.0: 1.0}
    font["avar"] = avar
    print("  Added linear avar table")
    return True


# ---------------------------------------------------------------------------
# 7. Contour direction — fix CCW outer contours in loclBGR glyphs
# ---------------------------------------------------------------------------

LOCL_BGR_GLYPHS = [
    "hardcyr.loclBGR", "softcyr.loclBGR", "vecyr.loclBGR", "ylongcyr.loclBGR",
]


def _contour_signed_area(coords, start, end):
    """Return signed area of a contour (positive = CCW, negative = CW)."""
    area = 0.0
    n = end - start + 1
    for i in range(n):
        x0, y0 = coords[start + i]
        x1, y1 = coords[start + (i + 1) % n]
        area += (x0 * y1) - (x1 * y0)
    return area / 2.0


def fix_outline_direction(font):
    """Reverse contour point order in the 4 loclBGR glyphs that have CCW outer
    contours. Also updates gvar deltas to match the new point order."""
    glyf = font["glyf"]
    gvar = font.get("gvar")
    changed = False

    for name in LOCL_BGR_GLYPHS:
        if name not in glyf.glyphs:
            print(f"  {name}: not in glyf, skipping")
            continue
        glyph = glyf[name]
        if glyph.isComposite():
            print(f"  {name}: composite, skipping")
            continue
        glyph.expand(glyf)
        if glyph.numberOfContours <= 0:
            print(f"  {name}: no contours, skipping")
            continue

        coords   = list(glyph.coordinates)          # list of (x, y)
        flags    = list(glyph.flags)                 # list of int
        end_pts  = list(glyph.endPtsOfContours)     # list of int

        # Find the outermost contour (largest absolute area) and check direction.
        # Only reverse ALL contours if the outer one is CCW (positive area in Y-up).
        # This makes the fix idempotent.
        max_abs = 0
        outer_area = 0
        start = 0
        for end in end_pts:
            a = _contour_signed_area(coords, start, end)
            if abs(a) > max_abs:
                max_abs = abs(a)
                outer_area = a
            start = end + 1
        if outer_area <= 0:  # already CW (negative area in Y-up) — correct for TrueType
            continue

        # Reverse each contour in-place
        new_coords = coords[:]
        new_flags  = flags[:]
        start = 0
        for end in end_pts:
            new_coords[start:end + 1] = coords[start:end + 1][::-1]
            new_flags[start:end + 1]  = flags[start:end + 1][::-1]
            start = end + 1

        glyph.coordinates = GlyphCoordinates(new_coords)
        glyph.flags = array.array("B", new_flags)

        # Reverse gvar deltas with the same permutation
        if gvar and name in gvar.variations:
            for var in gvar.variations[name]:
                if var.coordinates is None:
                    continue
                dc = list(var.coordinates)
                start = 0
                for end in end_pts:
                    dc[start:end + 1] = dc[start:end + 1][::-1]
                    start = end + 1
                var.coordinates = dc

        print(f"  {name}: reversed contour direction")
        changed = True

    return changed


# ---------------------------------------------------------------------------
# 8. Outline alignment — snap off-by-1 points to metric boundaries
# ---------------------------------------------------------------------------

def fix_outline_alignment(font):
    """Snap on-curve points that sit within 1 unit of a key metric boundary
    (baseline, cap-height, x-height, ascender, descender) to the exact value.
    Only the glyf default coordinates are adjusted; gvar deltas are left alone,
    accepting a max 1-unit error in non-default instances."""
    os2 = font["OS/2"]
    BOUNDARIES = [
        (0,                  "baseline"),
        (os2.sCapHeight,     "cap-height"),
        (os2.sxHeight,       "x-height"),
        (os2.sTypoAscender,  "ascender"),
        (os2.sTypoDescender, "descender"),
    ]
    TOLERANCE = 1.0
    glyf = font["glyf"]
    total = 0

    for name in font.getGlyphOrder():
        if name not in glyf.glyphs:
            continue
        glyph = glyf[name]
        if glyph.isComposite():
            continue
        glyph.expand(glyf)
        coords_raw = getattr(glyph, "coordinates", None)
        if coords_raw is None or len(coords_raw) == 0:
            continue

        coords = list(coords_raw)
        modified = False
        for i, (x, y) in enumerate(coords):
            for boundary, _ in BOUNDARIES:
                diff = boundary - y
                if 0 < abs(diff) <= TOLERANCE:
                    coords[i] = (x, boundary)
                    modified = True
                    total += 1
                    break

        if modified:
            glyph.coordinates = GlyphCoordinates(coords)

    if total:
        print(f"  Snapped {total} points to metric boundaries")
        return True
    print("  No misaligned points found")
    return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    font_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FONT

    if not font_path.exists():
        print(f"Error: {font_path} not found. Run from the repository root.")
        sys.exit(1)

    # Read version from VERSION file (same directory as the repo root)
    version_file = font_path.parent.parent.parent / "VERSION"
    version_str = version_file.read_text().strip() if version_file.exists() else None

    print(f"Loading {font_path} …")
    if version_str:
        print(f"Version: {version_str}")
    font = TTFont(str(font_path))
    any_change = False

    print("\n[ Name table + head version ]")
    any_change |= fix_name_table(font, version_str)

    print("\n[ fvar instances ]")
    any_change |= fix_fvar_instances(font)

    print("\n[ Default instance postScriptNameID ]")
    any_change |= fix_default_instance_ps_name(font)

    print("\n[ STAT table ]")
    any_change |= fix_stat(font)

    print("\n[ avar table ]")
    any_change |= fix_avar_table(font)

    print("\n[ Contour directions (loclBGR) ]")
    any_change |= fix_outline_direction(font)

    print("\n[ Outline alignment ]")
    any_change |= fix_outline_alignment(font)

    if any_change:
        print(f"\nSaving {font_path} …")
        font.save(str(font_path))
        print("Done.")
    else:
        print("\nNo changes needed — font is already correct.")


if __name__ == "__main__":
    main()
