SRCDIR  := $(abspath $(lastword $(MAKEFILE_LIST))/..)
VERSION := $(shell cat VERSION)
PYTHON  := uv run --with fontparts --with xmltodict --with fonttools python

GLYPHS_SOURCE       := sources/Dinsical.glyphspackage
GLYPHS_FILES        := $(shell find $(GLYPHS_SOURCE) -type f | sort)
MASTER_NAMES        := Dinsical-Regular Dinsical-Bold
MASTER_EXPORT_STAMP := .build/sources/Dinsical/.exported.stamp
OTFS                := $(patsubst %,fonts/otf/%.otf,$(MASTER_NAMES))
TTFS                := $(patsubst %,fonts/ttf/%.ttf,$(MASTER_NAMES))
WOFFS               := $(patsubst %,fonts/woff/%.woff,$(MASTER_NAMES))
WOFF2S              := $(patsubst %,fonts/woff2/%.woff2,$(MASTER_NAMES))

.PHONY: all build full clean clean-build dist-clean help fontbakery

all: full  ## Default: build fonts from the committed glyphspackage source

build: $(OTFS) $(TTFS) $(WOFFS) $(WOFF2S)  ## Quick static-only build from glyphspackage masters

full:  ## Full build: all weights + italics + variable TTF + split variable WOFF2s (syncs to fonts/)
	bash tools/build-ephemeral-ufos.sh

clean:  ## Remove built fonts from repo
	rm -rf fonts/

clean-build:  ## Remove ephemeral build directory (.build/)
	rm -rf .build/

dist-clean: clean clean-build  ## Remove all generated files

help:  ## Show this help
	@grep -E '^[a-z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

$(MASTER_EXPORT_STAMP): $(GLYPHS_FILES)
	@mkdir -p $(@D)
	tools/export-glyphspackage-masters.sh $(GLYPHS_SOURCE) .build/sources
	@touch $@

.build/sources/Dinsical/%.ufo: $(MASTER_EXPORT_STAMP)
	@test -d "$@"

fonts/otf/%.otf: .build/sources/Dinsical/%.ufo
	@mkdir -p $(@D)
	tools/process-font.sh $< $@

fonts/ttf/%.ttf: .build/sources/Dinsical/%.ufo
	@mkdir -p $(@D)
	tools/process-font.sh $< $@

fonts/woff/%.woff: fonts/ttf/%.ttf
	@mkdir -p $(@D)
	tools/process-font.sh $< $@

fonts/woff2/%.woff2: fonts/ttf/%.ttf
	@mkdir -p $(@D)
	tools/process-font.sh $< $@

fontbakery:
	-fontbakery check-universal --verbose --full-lists \
	  --html fontbakery-variable-report.html fonts/ttf/Dinsical[slnt,wght].ttf
	-fontbakery check-universal --verbose --full-lists \
	  --html fontbakery-static-report.html fonts/ttf/Dinsical-*.ttf
