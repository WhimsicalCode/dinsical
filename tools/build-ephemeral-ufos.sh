#!/bin/bash
# Full build: interpolate all weights + generate italics + variable fonts +
# static fonts in all formats.  Results land in $SRCDIR/fonts/.
#
# All intermediate files go into $SRCDIR/.build/ — the committed Glyphs
# package is exported to temporary master UFOs there; the real source tree is
# never written to.
#
# Version string (release vs dev) is determined by tools/update-version.sh:
#   release — working tree is clean
#   dev     — uncommitted changes present

set -e

SRCDIR="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="$SRCDIR/.build"
TOOLSDIR="$SRCDIR/tools"

# Prefer GNU sed
if command -v gsed >/dev/null 2>&1; then SED=gsed; else SED=sed; fi

PYTHON="uv run --with fontparts --with xmltodict --with fonttools python"
NPROC="$(nproc 2>/dev/null || sysctl -n hw.logicalcpu 2>/dev/null || echo 4)"

# ---------------------------------------------------------------------------
# Set up build directory
# ---------------------------------------------------------------------------
rm -rf "$BUILD"
mkdir -p \
    "$BUILD/vfwork/Dinsical" \
    "$BUILD/static"

# Export temporary master UFOs from the committed Glyphs package
"$TOOLSDIR/export-glyphspackage-masters.sh" \
    "$SRCDIR/sources/Dinsical.glyphspackage" \
    "$BUILD/sources"

# Echo version string embedded into the build-local master UFOs
version=$(cd "$SRCDIR" && BUILD_SOURCES="$BUILD/sources" tools/update-version.sh | head -n 1)
echo "$version"

# ---------------------------------------------------------------------------
# VF masters — interpolated weights + italics
# ---------------------------------------------------------------------------
for f in Dinsical; do
    mkdir -p "$BUILD/vfwork/$f"
    # Apply the weight calibration even to Regular (w=4) and Bold (w=7).
    for weight in Light Regular Medium SemiBold Bold Heavy Black; do
        case $weight in Light) w=3;; Regular) w=4;; Medium) w=5;; SemiBold) w=6;; Bold) w=7;; Heavy) w=8;; Black) w=9;; esac
        $PYTHON "$TOOLSDIR/interpolate-font.py" \
            --dest="$BUILD/vfwork/$f/$f-$weight.ufo" --weight=$w \
            "$BUILD/sources/$f/$f-Regular.ufo" \
            "$BUILD/sources/$f/$f-Bold.ufo"
    done

    # All families: borrow ordfeminine/ordmasculine + dnom digits from Heavy into Black
    for name in ordfeminine ordmasculine \
        zero.dnom one.dnom two.dnom three.dnom four.dnom \
        five.dnom six.dnom seven.dnom eight.dnom nine.dnom; do
        cp "$BUILD/vfwork/$f/$f-Heavy.ufo/glyphs/$name.glif" \
           "$BUILD/vfwork/$f/$f-Black.ufo/glyphs/"
    done

    # Italic counterparts
    for weight in Light Regular Medium SemiBold Bold Black; do
        [ "$weight" = "Regular" ] && stylename="Italic" || stylename="${weight}Italic"
        cp -r "$BUILD/vfwork/$f/$f-$weight.ufo" \
              "$BUILD/vfwork/$f/$f-$stylename.ufo"
        $PYTHON "$TOOLSDIR/copy-missing-italics.py" \
            --source "$BUILD/vfwork/$f/$f-$weight.ufo" \
            --dest   "$BUILD/vfwork/$f/$f-$stylename.ufo" \
            --uprights "$SRCDIR/sources/upright-in-italic-dinsical.enc"
    done

    # Remove "Regular" from internal VF source name
    $SED -i "s/\\($f\\).Regular/\\1/" \
        "$BUILD/vfwork/$f/$f-Regular.ufo/fontinfo.plist"
done

# Nuke inconsistent anchors across all VF sources
$PYTHON "$TOOLSDIR/nuke-inconsistent-anchors.py" "$BUILD"/vfwork/*/*.ufo

# ---------------------------------------------------------------------------
# Variable fonts
# ---------------------------------------------------------------------------

# Write a build-local designspace with paths relative to .build/
$PYTHON -c "
from pathlib import Path
build = Path('$BUILD')
src   = Path('$SRCDIR')
ds = (src / 'Dinsical-Variable.designspace').read_text()
# Remap build paths
ds = ds.replace('sources/vfwork/', 'vfwork/')
# Remap slant axis: upstream DINish uses -12, Dinsical targets -10 to match Dinsical
ds = ds.replace('minimum=\"-12\"', 'minimum=\"-10\"')
ds = ds.replace('uservalue=\"-12\"', 'uservalue=\"-10\"')
ds = ds.replace('xvalue=\"-12\"', 'xvalue=\"-10\"')
# Scale conditionset threshold proportionally: -3.5/12 * 10 = -2.9
ds = ds.replace('maximum=\"-3.5\"', 'maximum=\"-2.9\"')
(build / 'Dinsical-Variable.designspace').write_text(ds)
"

# Patch stylespace: remap slant stop from -12 to -10 to match copy-missing-italics.py
$SED 's/-12/-10/g' "$SRCDIR/Dinsical-Variable.stylespace" > "$BUILD/Dinsical-Variable.stylespace"

cd "$BUILD"
fontmake --flatten-components --overlaps-backend pathops \
    --filter '...' --filter 'DecomposeTransformedComponentsFilter' \
    Dinsical-Variable.designspace -o variable

statmake --stylespace Dinsical-Variable.stylespace \
         --designspace Dinsical-Variable.designspace \
         variable_ttf/Dinsical-Variable-VF.ttf

out=variable_ttf/Dinsical-Variable-VF.ttf
res=$(gftools fix-nonhinting "$out" "$out.fix" 2>&1)
echo "$res" | grep -Ev '^$|prep-gasp\.ttf|^GASP|^PREP' | grep -v $'^\t' || true
mv "$out.fix" "$out"
rm -f variable_ttf/*prep-gasp.ttf

mkdir -p "$SRCDIR/fonts/ttf" "$SRCDIR/fonts/woff2"
web_vf_source="$SRCDIR/fonts/ttf/Dinsical[slnt,wght].ttf"
# Drop unused construction glyphs after flattening, retaining all characters,
# feature alternates, names and the variable font's script metadata.
$PYTHON -m fontTools.subset "$out" --output-file="$web_vf_source" \
    --unicodes='*' --layout-features='*' --glyph-names --recommended-glyphs \
    --notdef-outline --name-IDs='*' --name-legacy --name-languages='*' \
    --no-prune-unicode-ranges --no-prune-codepage-ranges --no-subset-tables+=meta

# Apply release post-processing fixes to the two-axis variable TTF.
cd "$SRCDIR"
$PYTHON "$TOOLSDIR/fix-for-googlefonts.py" "$web_vf_source"
# Mark only glyphs whose contours overlap in at least one master.
fontspector --profile googlefonts -c overlaps_bit --hotfix "$web_vf_source"

# Web WOFF2s are split into two one-axis families so Safari can select a real
# italic resource for `font-style: italic` instead of relying on `slnt` mapping.
# Pin the slant on the same finished font we submit to Google Fonts.
regular_vf="$BUILD/variable_ttf/Dinsical[wght].ttf"
italic_vf="$BUILD/variable_ttf/Dinsical-Italic[wght].ttf"
$PYTHON -m fontTools.varLib.instancer \
    "$web_vf_source" slnt=0 -o "$regular_vf"
$PYTHON -m fontTools.varLib.instancer \
    "$web_vf_source" slnt=-10 -o "$italic_vf"

$PYTHON - "$regular_vf" regular "$italic_vf" italic <<'PY'
import sys
from pathlib import Path
from fontTools.ttLib import TTFont


def set_name(name_table, name_id, value):
    seen = False
    for rec in name_table.names:
        if rec.nameID == name_id:
            rec.string = (
                value.encode("utf-16-be") if rec.isUnicode()
                else value.encode("latin-1", "replace")
            )
            seen = True
    if not seen:
        name_table.setName(value, name_id, 3, 1, 0x0409)
        name_table.setName(value, name_id, 1, 0, 0x0000)


def drop_pinned_stat_axes(font):
    if "STAT" not in font or "fvar" not in font:
        return

    stat = font["STAT"].table
    if not stat.DesignAxisRecord:
        return

    fvar_axis_tags = {axis.axisTag for axis in font["fvar"].axes}
    old_axes = list(stat.DesignAxisRecord.Axis)
    keep = [i for i, axis in enumerate(old_axes) if axis.AxisTag in fvar_axis_tags]
    index_map = {old: new for new, old in enumerate(keep)}

    stat.DesignAxisRecord.Axis = [old_axes[i] for i in keep]
    stat.DesignAxisCount = len(stat.DesignAxisRecord.Axis)

    if not stat.AxisValueArray:
        return

    kept_values = []
    for av in stat.AxisValueArray.AxisValue:
        if av.Format in (1, 2, 3):
            if av.AxisIndex not in index_map:
                continue
            av.AxisIndex = index_map[av.AxisIndex]
            kept_values.append(av)
        elif av.Format == 4:
            records = av.AxisValueRecord
            if any(record.AxisIndex not in index_map for record in records):
                continue
            for record in records:
                record.AxisIndex = index_map[record.AxisIndex]
            kept_values.append(av)
        else:
            kept_values.append(av)

    stat.AxisValueArray.AxisValue = kept_values
    stat.AxisValueCount = len(kept_values)


def patch(path, style):
    font = TTFont(path)
    name = font["name"]
    italic = style == "italic"

    family = "Dinsical"
    subfamily = "Italic" if italic else "Regular"
    full_name = f"{family} {subfamily}"
    ps_name = f"{family}-{subfamily}"

    set_name(name, 1, family)
    set_name(name, 2, subfamily)
    set_name(name, 4, full_name)
    set_name(name, 6, ps_name)
    set_name(name, 16, family)
    set_name(name, 17, subfamily)

    font["post"].italicAngle = -10.0 if italic else 0.0
    if italic:
        font["OS/2"].fsSelection |= 0x0001   # ITALIC
        font["OS/2"].fsSelection &= ~0x0040  # REGULAR
        font["head"].macStyle |= 0x0002      # italic
    else:
        font["OS/2"].fsSelection &= ~0x0001
        font["OS/2"].fsSelection |= 0x0040
        font["head"].macStyle &= ~0x0002

    drop_pinned_stat_axes(font)
    font.save(path)


args = sys.argv[1:]
for i in range(0, len(args), 2):
    patch(Path(args[i]), args[i + 1])
PY

rm -f \
    "$BUILD/variable_ttf/Dinsical[wght].woff2" \
    "$BUILD/variable_ttf/Dinsical-Italic[wght].woff2" \
    "$SRCDIR/fonts/woff2/Dinsical[slnt,wght].woff2"
woff2_compress "$regular_vf"
woff2_compress "$italic_vf"
cp "$BUILD/variable_ttf/Dinsical[wght].woff2" "$SRCDIR/fonts/woff2/Dinsical[wght].woff2"
cp "$BUILD/variable_ttf/Dinsical-Italic[wght].woff2" "$SRCDIR/fonts/woff2/Dinsical-Italic[wght].woff2"

# Keep the TTFs those WOFF2s were compressed from: Whimsical's server-side text
# measurement (remoter) reads TTFs and must measure what browsers draw.
# Keep these outside fonts/ttf so the static WOFF2 loop skips them.
mkdir -p "$SRCDIR/fonts/web-ttf"
cp "$regular_vf" "$italic_vf" "$SRCDIR/fonts/web-ttf/"

# ---------------------------------------------------------------------------
# Static fonts — instances of the web variable fonts
# ---------------------------------------------------------------------------
# Every static weight is cut from the variable font at that weight, so the two
# draw and measure alike. They used to be compiled from UFOs of their own,
# whose italics kept the double-storey accented a's and their kerning while the
# variable font swaps them for the .ss02 forms.
cd "$SRCDIR"
mkdir -p \
    "$SRCDIR/fonts/ttf" \
    "$SRCDIR/fonts/otf" \
    "$SRCDIR/fonts/woff" \
    "$SRCDIR/fonts/woff2"

pids=""
for weight in Light Regular Medium SemiBold Bold Heavy Black; do
    case $weight in Light) w=300;; Regular) w=400;; Medium) w=500;; SemiBold) w=600;; Bold) w=700;; Heavy) w=800;; Black) w=900;; esac
    for style in upright italic; do
        if [ "$style" = upright ]; then
            name="Dinsical-$weight"; vf="$regular_vf"
        else
            [ "$weight" = Regular ] && name=Dinsical-Italic || name="Dinsical-${weight}Italic"
            vf="$italic_vf"
        fi
        (
            set -e
            unhinted="$BUILD/static/$name.ttf"
            $PYTHON "$TOOLSDIR/instance-static.py" "$vf" "$unhinted" $w $weight $style
            $PYTHON "$TOOLSDIR/ttf-to-otf.py" "$unhinted" "$SRCDIR/fonts/otf/$name.otf"
            out="$SRCDIR/fonts/ttf/$name.ttf"
            ttfautohint "$unhinted" "$out"
            res="$(gftools fix-hinting "$out" 2>&1)" || { echo "$res"; exit 1; }
            mv "$out.fix" "$out"
        ) &
        pids="$pids $!"
    done
done
# A bare `wait` ignores how they exited; a failed static must fail the build.
for pid in $pids; do wait "$pid"; done

for ttf in "$SRCDIR/fonts/ttf/"Dinsical-[!V]*.ttf; do
    name=$(basename "$ttf" .ttf)
    "$TOOLSDIR/process-font.sh" "$ttf" "$SRCDIR/fonts/woff/$name.woff" &
    "$TOOLSDIR/process-font.sh" "$ttf" "$SRCDIR/fonts/woff2/$name.woff2" &
done
wait
