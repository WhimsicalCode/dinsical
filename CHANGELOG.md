# Changelog

## [Unreleased]

### Changed

- Static fonts are cut from the web variable fonts at their weight instead of being compiled from interpolated UFOs of their own, so they draw and measure as the variable font does. The static italics now use the single-storey forms of the accented a's and Cyrillic а, with the variable font's kerning (“Ta” was 72 units narrower), and SemiBold and Heavy no longer differ by a unit or two in advance widths.
- The build keeps the TTFs the web WOFF2s are compressed from in `fonts/web-ttf/`, and `tools/update-whimsical.sh` copies those to Whimsical's remoter instead of static TTFs, so the server measures text with the same fonts browsers draw.
- Derive the web and static fonts from the finished Google Fonts variable TTF. Distribute the line gap equally into the ascender and descender (930/−270/0), enable Use Typo Metrics and match Windows clipping bounds to the family. The nominal line height stays at 120%, though browser rounding can shift text by a pixel.
- Align the start points of acute and ring accents across masters so they keep their shape between weights.
- Remove kerning between tabular digits and correct the italic instance names. Export mirrored arrows and triangles as outlines.
- Position combining accents on more Latin and Cyrillic letters and remove the dot from i and j forms under accents above. Add caret positions to ¼, ½ and ¾.
- Declare Latin and Cyrillic support, mark overlapping outlines per glyph, and omit unused construction glyphs from the finished fonts.
- Restore the upstream DINish copyright notice in the fonts and OFL.
- Use the Glyphs source for uppercase kerning at every weight. This removes a duplicate adjustment for VJ and WJ and changes some upright pairs beginning with A, V and W.

### Added

- Extended Cyrillic letters for Kazakh, Tajik, Turkmen and Uzbek.
- Indian rupee sign, additional Latin and historical Cyrillic letters, and zero-width line and paragraph separators.

## [1.026] - 2026-06-02

- Restore the two-axis variable TTF line gap to match static TTF line height (120%).

## [1.025] - 2026-05-13

- Add arrows and other symbols
- Preserve component transforms when generating italics, fixing mirrored symbols in variable builds.

## [1.024] - 2026-05-09

- Restore vertical alignment in the variable TTF by preserving the ascender/descender split during post-processing.

## [1.023] - 2026-05-08

- Improved sizing and alignment for diacritical marks

## [1.022] - 2026-05-06

- Restore split variable WOFF2 vertical metrics to match static Dinsical, keeping browser line-height/baseline alignment unchanged.

## [1.021] - 2026-05-06

- [BREAKING] Split web WOFF2 output into upright `Dinsical[wght].woff2` and italic `Dinsical-Italic[wght].woff2` weight-only variable fonts so Safari selects true italic outlines for `font-style: italic`. The TTF version (`Dinsical[slnt,wght].ttf`) remains as is with 2 axis.

## [1.020] - 2026-05-05

- Added full support Vietnamese glyphs
- J-acute and S-chwa glyphs

## [1.019] - 2026-04-22

- Adjust the widths of `C` and `S`.
- Import missing kerning pairs into the committed Glyphs source for shared encoded characters; consolidated into a single `kernHorizontalKerningExtra` lookup with Format-2 class rules
- Fix kerning for all `A/Agrave/Aacute/Acircumflex/Atilde/Adieresis/Aring` (A-group) pairs that were silently clobbered to `0` by a FEA compiler subtable-split quirk. Added Format-1 pair overrides for every A-group × T / U-set / V / W / Y-set / period-set / quoteright-set / v-w-y-set pair (~140 pairs total), restoring kerning values (`Av=-36`, `Aw=-29`, `Ay/yacute/ydieresis=-31`, `AT=-72`, `AU=-15`, `AV=-46`, `AW=-27`, `AY=-59`, `A'=-54`, `A.=+20` Dinsical stylistic) for all accented variants (`À`, `Á`, `Â`, `Ã`, `Ä`, `Å`)

## [1.018] - 2026-04-21

- Make `r` glyph wider with more rounded beak
- Make `J` glyph wider with more rounded bottom beak

## [1.017] - 2026-04-20

- Adjust uppercase kerning for `A`, `V`, and `W` pairs (including `AV`, `AW`, `VA`, `WA`, and round-uppercase combinations like `AC`/`AO`/`WC`), with weight-specific values in generated instances so Medium/variable output also lines up.

## [1.016] - 2026-04-20

- Update `Regular` and `Bold` Glyphs masters to matched release 400/700 weights exactly.
- Update glyph widths and fix diatric marks

## [1.015] - 2026-04-18

- Fix diatric mark aligment for `s` and other lowercase glyphs
- Convert UFO masters to Glyphs app package `sources/Dinsical.glyphspackage` and build fonts from it. The build now exports temporary `Regular` and `Bold` UFOs into `.build/`.
- Restore the `kern` feature in the Glyphs source and tighten `A`+`T`.
- Make zero glyphs more balanced
- Update denominator and other number glyps to be monospaced
- Ensure monospaced number glyphs has consistent width (512)

## [1.014] - 2026-04-16

- Make `s` upper beak longer / more balanced
- Make `%` narrower

## [1.013] - 2026-04-09

- Make generated Medium output (`wght=500`) ~5% thinner while leaving committed sources unchanged.
- Update Q glyph styling
- Make tabular lining figures the default numeral style; `font-variant-numeric: proportional-nums` (OpenType `pnum`) can opt back into proportional figures.

## [1.012] - 2026-04-08

- Remove wdth axis - not needed and simplify glyph modification/creation
- Trim terminal strokes for C, G, S, a, c, e, g, s glyphs for better legibility at small sizes
- Make generated Bold output (`wght=700`) ~7% thinner

## [1.011] - 2026-04-07

- Lowercase `u`: added serifs via glyph overlay.

## [1.010] - 2026-04-04

- Variable font weight 500 (Medium) and 600 (SemiBold) now match the visual
  weight of the corresponding static instances. Previously the
  VF linearly interpolated between the Regular and Bold masters, producing a
  stem width ~8 units lighter than intended at wght=500. Fix: add Medium and
  SemiBold as explicit VF masters in `build-ephemeral-ufos.sh` (with the same
  calibrated `interpolate-font.py` factors as the static fonts) and register
  them as sources at wght=500/600 in `Dinsical-Variable.designspace`.

## [1.009] - 2026-04-02

- Rename font family: Dinsy → Dinsical.

## [1.008] - 2026-04-02

- Italic slant angle reduced from 12° to 10° to match Dinsy. `slnt` axis range
  updated to −10–0; italic instances placed at −10. Applied via
  `tools/copy-missing-italics.py` and `tools/build-ephemeral-ufos.sh`.

## [1.007] - 2026-04-02

- Fix vertical alignment in CSS layouts.
  Root cause: Chromium respects `USE_TYPO_METRICS` for TTF/variable fonts
  (uses sTypo asc=750) but falls back to hhea for CFF/OTF static fonts
  (uses hhea asc=830). This placed the variable font's baseline 13 px
  higher at a font size of 160 px.
  Fix: set `sTypo` ascender/descender to match `hhea` (830/−170/200).
  Both tables now agree so the browser gets the same baseline regardless
  of which metric path it takes. `line-height: normal` is unchanged (still
  1.2× font-size: 830+170+200=1200 units).
- Tuned `WDTH_BLEND` from 0.28 to 0.20 (wdth 107 → 105) after visual review.
- Width blend: `tools/derive-sources.py` now interpolates the Dinsy (wdth=100)
  masters toward DINishExpanded by `WDTH_BLEND=0.20` before UPM scaling.
  This corresponds to approximately wdth=105 on the 75–125 axis.
  Implemented via `_blend_roots()` (blends
  all outline points, advances, component offsets, anchors, and PS hints).
- Spacing patch mechanism: `overlay/spacing-patch.py` is now applied by
  `tools/derive-sources.py` after every `make sources` run, so Dinsy-specific
  sidebearing changes survive upstream DINish updates automatically.
- Set sidebearings for ~50 base glyphs (a–z, A–Z, punctuation).
  Propagated automatically to ~190 composite
  glyphs (accented Latin, Cyrillic variants) via advance-width and
  combining-mark xOffset update.

## [1.006] - 2026-04-02

- Kern patch mechanism: `overlay/kern-patch.py` is now applied by
  `tools/derive-sources.py` after every `make sources` run, so Dinsy-specific
  kern changes survive upstream DINish updates automatically.
- Added complete Y kerning group (~26 pairs) — upstream DINish has none;
  Y. −96, Y- −92, Ya/c/d/e/g/o/q/s −56–−58, Yu −48, Yz −46, Yv/w/y −28,
  YJ −82, YA −59, Y:/; −53, Yx −43.
- Reduced L over-kerning: L+hyphen −133→−24, L+v/w/y −93→−34/−30/−16,
  L+V −103→−60, L+W −71→−36, L+T −117→−90, L+U −55→−30, L+Y −109→−90,
  L+round-UC −40→−30.
- Removed L+LC kern extras (L+a/b/c/d/e/g/h/i/k/l/m/n/o/p/q/r/u).
- Comma/period separation: removed `\comma` from kern classes.
  Period values adjusted: F −141→−100, P −115→−140,
  T −80→−98, U −40→−21, V −70→−90, W −57→−60.
- Added missing J pairs: TJ −96, PJ −79, VJ −66, FJ −59, WJ −55, YJ −82.
- Split round-LC kern group into open-bowl (c/e/o) and closed-bowl (d/g/q):
  T+c/e/o=−66, T+d/q=−40, T+g=0; F+c/e/o=−42, F+d/g/q=−14;
  K+c/e/o=−11, K+d/g/q=−8.
- Removed T/F/V/W/K + straight-LC kern extras.
- Added T+m/u −54, F+m/u −24/−30 (previously lumped with straight-LC at −12).
- T value corrections: v/w/y −61→−48, A −79→−72, a −84→−72, s −73→−50,
  x −61→−37, colon/semi −40→−20, round-UC −31→−24.
- Removed Z+d/g/q/a extras; reduced Z+c/e/o −36→−18.
- Fixed hyphen+V −40→−64, hyphen+Y −72→−92.
- Fixed X+round-UC −17→−7.
- Fixed kern-compare extraction script to respect Format-1 subtable precedence
  over Format-2 class rules (first-match-wins), matching layout engine behaviour.

## [1.005] - 2026-04-02

- Calibrated the weight axis so the `I` stems in Regular, Medium and Bold
  measure 89, 118 and 147 units respectively at 1000 UPM.
- Weight interpolation changed from linear `(weight−4)/3` to a piecewise-linear calibration
  anchored at Regular (factor 0.298), Medium (0.807), Bold (1.316).

## [1.004] - 2026-04-02

- Restored `wdth` axis (75–100–125) in variable font, adding Condensed and Expanded variants.
  Condensed and Expanded are derived on-the-fly from upstream DINish during the build.

## [1.003] - 2026-04-02

- Flattened `fonts/` directory — files moved from `fonts/{fmt}/Dinsy/Dinsy-*.{fmt}` to `fonts/{fmt}/Dinsy-*.{fmt}`
- Variable font renamed from `Dinsy[slnt,wght]` to `Dinsy-Var`

## [1.002] - 2026-04-02

## [1.001] - 2026-04-02

## [1.000] - 2026-04-01

- Initial release.
- UPM: 1024 → 1000 (exact 120 px line height at 100 px font-size)
- Line metrics: hhea 830/−170/200, sTypo 750/−250/200, win 850/350
- Glyph scale: ×0.985
- Variable font: `wght` (300–900) + `slnt` (0–−12) axes
- Upstream DINish: playbeing/dinish @ `a5f3b2a3b932` (v4.006)
