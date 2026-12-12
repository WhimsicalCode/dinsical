# Dinsical

![Dinsical in seven weights with Latin and Cyrillic letters and tabular digits](documentation/dinsical.png)

Dinsical is a variable sans serif for diagrams and interfaces. It supports
Latin and Cyrillic, with seven weights from Light to Black and matching italics.
The family builds on [DINish](https://github.com/playbeing/dinish), a fork of
Altinn-DIN / D-DIN.

## Using Dinsical

The variable TTF has a weight axis (`wght`, 300 to 900) and a slant axis
(`slnt`, 0 to −10). The web build splits that same font into upright and
italic WOFF2 files, each with a continuous weight axis.

Numbers use tabular lining figures by default to keep columns aligned.
For proportional figures, use `font-variant-numeric: proportional-nums`.
The font also supports old-style figures (`onum`), fractions (`frac`),
Dutch IJ (`ss01`) and a single-storey `a` (`ss02`, active in italics).

## Build from source

Install Git, Make, GNU sed, [uv](https://docs.astral.sh/uv/), `woff2_compress`
and `ttfautohint`. On macOS with Homebrew:

```sh
brew install uv gnu-sed woff2 ttfautohint
```

Install the [Fontspector CLI](https://github.com/fonttools/fontspector/releases)
(tested with 1.9.3) on your PATH. From the repository root, run:

```sh
./sources/build.sh
```

The script loads the Python dependencies in `requirements.txt` with `uv`
and runs `make full`. Edit the masters, spacing and OpenType features in
`sources/Dinsical.glyphspackage/`. The build exports temporary UFOs under
`.build/` and derives all formats from `fonts/ttf/Dinsical[slnt,wght].ttf`.

| Directory | Output |
| --- | --- |
| `fonts/ttf/` | Two-axis variable TTF and 14 static styles |
| `fonts/otf/` | Static OTFs |
| `fonts/woff/` | Static web fonts |
| `fonts/woff2/` | Static and variable web fonts |
| `fonts/web-ttf/` | Variable TTFs matching the upright and italic web fonts for server-side text measurement |

Run `bash tools/gfonts-check.sh` to check the variable TTF against the
Google Fonts profile. Open `.build/googlefonts.html` for the report.

## Credits and license

Whimsical developed Dinsical from DINish. See [AUTHORS.txt](AUTHORS.txt)
and [CONTRIBUTORS.txt](CONTRIBUTORS.txt) for credits.

Dinsical is licensed under the [SIL Open Font License, Version 1.1](OFL.txt).
