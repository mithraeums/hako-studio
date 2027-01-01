# hako studio — the agent in a browser.
#
# Self-contained. The only thing studio needs from hako-code is `hako.c` itself,
# taken as a build input from the release agent.pin names. What it ships — index.html + hako.wasm — runs with no
# agent installed, no server of ours and no account: host it anywhere static
# files live, or run the container.
#
#   make            build the wasm, assemble dist/
#   make serve      dist/ on http://localhost:8080
#   make docker     image serving dist/
#   make check      bundle sanity: one page, nothing external, handlers live
#   make pin TAG=v  build the site against another hako-code release
#   make dev        develop the UI against a local agent, no rebuild per edit
#
# Toolchain is clang. `make toolchain` fetches wasi-sdk (~175 MB into
# ~/.hako/toolchains, removable with rm -rf). No emscripten, no npm, no framework.

HAKO_SRC   ?= hako.c
# The site builds one named hako-code release, never hako-code's main: a push
# there changed the live site with no studio change, and a studio tag could not
# be rebuilt the same later. agent.pin names the tag and the sha256 of its hako.c.
AGENT_PIN  ?= $(shell grep '^v' agent.pin 2>/dev/null | head -1)
AGENT_TAG   = $(word 1,$(AGENT_PIN))
AGENT_SUM   = $(word 2,$(AGENT_PIN))
SHA256     := $(shell command -v sha256sum >/dev/null 2>&1 && echo sha256sum || echo shasum -a 256)
HAKO_REPO  ?= https://raw.githubusercontent.com/mithraeums/hako-code/$(AGENT_TAG)/hako.c
HAKO_LOCAL ?= ../hako-code/hako.c
# the hako the browser tests run against
HAKO_BIN ?= ../hako-code/hako
AGENT_DIR  ?= ../hako-code
HAKO       ?= $(AGENT_DIR)/hako
DIST       ?= dist
PORT       ?= 8080
DEV_PORT   ?= 8787
DIR        ?= .

WASI_VER   ?= 33.0
WASI_ARCH  ?= $(shell uname -m)
WASI_DIR   ?= $(HOME)/.hako/toolchains/wasi-sdk-$(WASI_VER)-$(WASI_ARCH)-macos
WASI_URL   ?= https://github.com/WebAssembly/wasi-sdk/releases/download/wasi-sdk-33/wasi-sdk-$(WASI_VER)-$(WASI_ARCH)-macos.tar.gz
CC_WASM    ?= $(WASI_DIR)/bin/clang
SYSROOT    ?= $(WASI_DIR)/share/wasi-sysroot

# -Os + stripping: 489 KB -> 201 KB (gzip 152 -> 86) for every phone that opens the page.
# The agent waits on the network in a tab, so -Os costs nothing anyone can see; the
# stripped names section is only debug symbols (exports are kept by --export).
# wasm-opt runs as its own pinned step. clang runs whatever wasm-opt is on PATH
# by itself, so a Mac with Homebrew's shipped 315 KB while CI (none on PATH)
# shipped 368 KB, and the tests here ran a different file than the phones got.
# --no-wasm-opt stops the PATH lookup; the pinned one below runs everywhere.
# It strips too (names, producers, features) after it has read the features,
# so the link keeps them: lld's --strip-all took the features it needs.
BINARYEN_VER ?= 133
BINARYEN_OS  := $(if $(filter Darwin,$(shell uname -s)),macos,linux)
BINARYEN_DIR ?= $(HOME)/.hako/toolchains/binaryen-version_$(BINARYEN_VER)-$(WASI_ARCH)-$(BINARYEN_OS)
BINARYEN_URL ?= https://github.com/WebAssembly/binaryen/releases/download/version_$(BINARYEN_VER)/binaryen-version_$(BINARYEN_VER)-$(WASI_ARCH)-$(BINARYEN_OS).tar.gz
WASM_OPT     ?= $(BINARYEN_DIR)/bin/wasm-opt

CFLAGS_WASM = --target=wasm32-wasip1 --sysroot=$(SYSROOT) -Os --no-wasm-opt \
              -D_WASI_EMULATED_GETPID -lwasi-emulated-getpid \
              -Wl,--export=main -Wl,--export=malloc -Wl,--export=free \
              -Wl,--allow-undefined \
              -Wl,-z,stack-size=4194304 -Wl,--stack-first

# C can pause where it waits, for a provider and in sleep(), so a stop reaches it
# (tools/hako-glue.js, pause). Only the functions on the way there are made for it,
# 20 KB in all; taking every call through a pointer for one would be 180.
# tools/pause-check.sh stops the build if a pointer ever leads there.
ASYNCIFY ?= --asyncify --pass-arg=asyncify-ignore-indirect \
            --pass-arg=asyncify-imports@env.hkjs_http_fetch,wasi_snapshot_preview1.poll_oneoff

.PHONY: all fetch pin apart-test themes themes-check toolchain wasm site serve serve-tls docker check dev clean distclean ui-test files-test remote-test chaos-test chats-test phone-test test

all: site

# ---------- the agent source ----------
# A checkout next door wins, so local edits build; otherwise fetch the released
# source. Studio never contains the agent — it builds against it.
# A checkout next door wins, then a copy already staged here (how the container
# gets an unreleased agent), then the released source. A published build has
# neither of the first two and fetches, which is the intent.
# A fetched hako.c must be the file agent.pin names, byte for byte: anything else
# is removed and the build stops. `make site HAKO_LOCAL=` builds what the site does.
fetch:
	@if [ -f "$(HAKO_LOCAL)" ]; then \
		cp "$(HAKO_LOCAL)" $(HAKO_SRC); \
		echo "using local $(HAKO_LOCAL) ($$(sed -n 's/^#define HAKO_VERSION "\(.*\)"/\1/p' $(HAKO_SRC) | head -1); the site builds $(AGENT_TAG))"; \
	elif [ -f "$(HAKO_SRC)" ]; then \
		echo "using staged $(HAKO_SRC)"; \
	else \
		[ -n "$(AGENT_SUM)" ] || { echo "agent.pin names no hako-code release"; exit 1; }; \
		echo "fetching hako.c $(AGENT_TAG)…"; \
		curl -fsSL "$(HAKO_REPO)" -o $(HAKO_SRC) || { rm -f $(HAKO_SRC); echo "fetch failed: $(HAKO_REPO)"; exit 1; }; \
		got=$$($(SHA256) $(HAKO_SRC) | cut -c1-64); \
		[ "$$got" = "$(AGENT_SUM)" ] || { rm -f $(HAKO_SRC); echo "hako.c from $(AGENT_TAG) is not the pinned file (sha256 $$got)"; exit 1; }; \
	fi
	@printf "hako.c: %s lines\n" "$$(wc -l < $(HAKO_SRC) | tr -d ' ')"

# Move the site to another hako-code release: the tag must be in the checkout next door.
pin:
	@[ -n "$(TAG)" ] || { echo "usage: make pin TAG=vX.Y.Z"; exit 1; }
	@git -C $(AGENT_DIR) cat-file -e "$(TAG):hako.c" 2>/dev/null || { echo "no $(TAG) in $(AGENT_DIR): tag hako-code first"; exit 1; }
	@sum=$$(git -C $(AGENT_DIR) show "$(TAG):hako.c" | $(SHA256) | cut -c1-64); \
	{ grep '^#' agent.pin; echo "$(TAG) $$sum"; } > agent.pin.new && mv agent.pin.new agent.pin && echo "agent.pin: $(TAG) $$sum"

# The THEMES block in index.html is the editor's table (hako-edit/tools/themes.py),
# taken on purpose with `make themes`: a theme the editor has and this page does
# not is a note in the check, not a failure.
THEMES_PY ?= $(wildcard ../hako-edit/tools/themes.py)
themes:
	@[ -n "$(THEMES_PY)" ] || { echo "themes: needs a hako-edit checkout next door"; exit 1; }
	@python3 $(THEMES_PY) studio
themes-check:
	@if [ -n "$(THEMES_PY)" ]; then python3 $(THEMES_PY) --note studio; else echo "themes: no ../hako-edit checkout — skipped"; fi

# this repo builds and passes apart from its neighbors (tools/apart-test.sh)
apart-test:
	@sh tools/apart-test.sh

toolchain:
	@if [ -x "$(CC_WASM)" ]; then echo "wasi-sdk present: $(WASI_DIR)"; else \
		tmp=$$(mktemp -d); \
		echo "downloading wasi-sdk $(WASI_VER) (~175 MB)…"; \
		curl -fsSL "$(WASI_URL)" -o "$$tmp/wasi-sdk.tar.gz" && \
		tar xzf "$$tmp/wasi-sdk.tar.gz" -C "$$tmp" && \
		mkdir -p "$$(dirname $(WASI_DIR))" && \
		mv "$$tmp"/wasi-sdk-*/ "$(WASI_DIR)" && \
		rm -rf "$$tmp" && \
		echo "installed $(WASI_DIR)"; \
	fi
	@if [ -x "$(WASM_OPT)" ]; then echo "binaryen present: $(BINARYEN_DIR)"; else \
		tmp=$$(mktemp -d); \
		echo "downloading binaryen $(BINARYEN_VER) (wasm-opt)…"; \
		curl -fsSL "$(BINARYEN_URL)" -o "$$tmp/binaryen.tar.gz" && \
		tar xzf "$$tmp/binaryen.tar.gz" -C "$$tmp" && \
		mkdir -p "$$(dirname $(BINARYEN_DIR))" && \
		mv "$$tmp"/binaryen-version_*/ "$(BINARYEN_DIR)" && \
		rm -rf "$$tmp" && \
		echo "installed $(BINARYEN_DIR)"; \
	fi

wasm: toolchain
	@[ -x "$(CC_WASM)" ] || { echo "no wasm clang — run: make toolchain"; exit 1; }
	@$(MAKE) --no-print-directory fetch
	@[ -x "$(WASM_OPT)" ] || { echo "no wasm-opt — run: make toolchain"; exit 1; }
	$(CC_WASM) $(CFLAGS_WASM) $(HAKO_SRC) -o hako.wasm
	@sh tools/pause-check.sh $(WASM_OPT) hako.wasm $(ASYNCIFY) || { rm -f hako.wasm $(HAKO_SRC); exit 1; }
	$(WASM_OPT) $(ASYNCIFY) -Os --strip-debug --strip-producers --strip-target-features hako.wasm -o hako.wasm
	@rm -f $(HAKO_SRC)          # a build input, not a resident: studio holds no agent source
	@printf "hako.wasm: %s KB\n" "$$(( $$(wc -c < hako.wasm) / 1024 ))"

# ---------- what gets shipped ----------
# One page, one wasm, one glue file. Nothing else, and nothing phoned home.
# The worker and the wasm are one unit with the page. A browser holding a stale
# copy of either produces errors that look like logic bugs, so every build gets
# a stamp the URLs carry.
# The icon is named by its checksum: browsers keep an icon by its address, so a
# new icon at an old address (or the old address plus ?v=2) kept showing the old
# art. favicon.ico and apple-touch-icon.png sit at the root for anything that
# asks there without reading the page.
site: wasm
	@mkdir -p $(DIST)
	@stamp=$$(date +%s); icon=icon-$$(cksum < icon-180.png | cut -d' ' -f1).png; \
	sed -e "s|<title>hako</title>|<meta name=\"hako-mode\" content=\"wasm\"><meta name=\"hako-build\" content=\"$$stamp\"><title>hako</title>|" \
	    -e "s|new Worker('hako-worker.js'|new Worker('hako-worker.js?v=$$stamp'|" \
	    -e "s|wasmUrl: 'hako.wasm'|wasmUrl: 'hako.wasm?v=$$stamp'|" \
	    -e "s|/apple-touch-icon-180.png|/$$icon|" -e "s|/favicon-180.png|/$$icon|" \
	    $(if $(RELAY_URL),-e "s|<title>hako</title>|<meta name=\"hako-relay\" content=\"$(RELAY_URL)\"><title>hako</title>|") \
	    index.html > $(DIST)/index.html; \
	sh tools/embed.sh --csp $(DIST)/index.html || exit 1; \
	cp icon-180.png $(DIST)/$$icon; \
	printf '%s\n' '{"id":"/","name":"hako studio","short_name":"hako","start_url":"/","display":"standalone","background_color":"#ece7da","theme_color":"#ece7da","icons":[{"src":"/'$$icon'","sizes":"180x180","type":"image/png","purpose":"any"}]}' > $(DIST)/manifest.webmanifest; \
	echo "build stamp $$stamp, icon $$icon"
	@cp hako.wasm tools/hako-glue.js tools/hako-worker.js tools/frame.html $(DIST)/
	@cp icon-180.png $(DIST)/icon-180.png          # an old home-screen icon still asks here
	@cp icon-180.png $(DIST)/apple-touch-icon.png
	@cp favicon.ico $(DIST)/favicon.ico
	@cp og.png $(DIST)/ 2>/dev/null || true      # the share-preview tile
	@echo "dist/ ready — static files, no backend:"
	@ls -la $(DIST) | tail -n +2 | awk 'NF>3 {printf "  %-24s %8s\n", $$9, $$5}'

# No caching: a stale worker or wasm under a fresh page reads as a logic bug.
serve: site
	@echo "http://localhost:$(PORT)   (ctrl-c to stop)"
	@python3 tools/serve-static.py $(DIST) $(PORT)

# HTTPS, because the browser build needs a secure context: OPFS and workers are
# unavailable over plain HTTP to anything but localhost. Self-signed, for testing
# from a phone or tablet on the same network.
TLS_PORT ?= 8443
serve-tls: site
	@python3 tools/serve-tls.py $(DIST) $(TLS_PORT)

# A checkout next door is not in the build context, so stage it: without this
# the image quietly builds the last released agent instead of this one.
docker:
	@if [ -f "$(HAKO_LOCAL)" ]; then cp "$(HAKO_LOCAL)" $(HAKO_SRC); echo "staging local $(HAKO_LOCAL)"; fi
	docker build -t hako-studio .
	@rm -f $(HAKO_SRC)
	@echo "run it:  docker run --rm -p 8080:80 hako-studio"

# ---------- for people running the native agent ----------
# hako-code carries one named release of this page and takes a newer one on its
# own (make studio TAG=... there), so nothing here writes into that repo.
# --web serves index.html off disk: edit, reload, no rebuild.
dev:
	$(HAKO) --serve --port $(DEV_PORT) --web . --dir $(DIR)

# ---------- checks ----------
# The bundle must stay self-contained: a CDN reference or a hosted font puts a
# third party inside the trust boundary and breaks the offline case outright.
check:
	@fail=0; \
	if grep -nE 'src="https?:|href="https?:|@import|fonts\.googleapis|cdn\.' index.html; then \
		echo "FAIL: external resource referenced above"; fail=1; fi; \
	n=$$(ls *.html 2>/dev/null | wc -l | tr -d ' '); \
	if [ "$$n" != "1" ]; then echo "FAIL: expected one HTML file, found $$n"; fail=1; fi; \
	echo "index.html: $$(wc -c < index.html | tr -d ' ') bytes"; \
	if command -v node >/dev/null 2>&1; then \
		node tools/smoke.js index.html || fail=1; \
		node tools/glue-test.js || fail=1; \
		node tools/history-test.js >/dev/null 2>&1 || echo "(history test skipped — no stored sessions)"; \
		if [ -f hako.wasm ] || [ -f $(DIST)/hako.wasm ]; then node tools/session-test.js || fail=1; node tools/worker-test.js || fail=1; node tools/image-test.js || fail=1; \
		else echo "(session test skipped — no wasm built)"; fi; \
	else echo "(smoke skipped — no node)"; fi; \
	sh tools/shell-test.sh || fail=1; \
	if [ -f "$(AGENT_DIR)/hako_web.h" ]; then \
		echo "hako --serve carries hako-studio $$(sed -n 's/^#define HAKO_WEB_STUDIO "\(.*\)"/\1/p' "$(AGENT_DIR)/hako_web.h"), taken by hako-code on its own"; \
	fi; \
	[ $$fail -eq 0 ] && echo "check: ok"

clean:
	rm -rf $(DIST) hako.wasm

distclean: clean
	rm -f $(HAKO_SRC)

# Every check this repo has. ui-test needs playwright and a built ../hako-code/hako.
test: check
	@sh tools/apart-test.sh
	@$(MAKE) --no-print-directory themes-check
	@if python3 -c 'import playwright' 2>/dev/null && [ -x "$(HAKO_BIN)" ]; then \
		$(MAKE) --no-print-directory ui-test files-test; \
	else echo "ui-test, files-test: skipped (they need playwright and a built $(HAKO_BIN))"; fi
	@if python3 -c 'import playwright' 2>/dev/null; then $(MAKE) --no-print-directory chats-test; \
	else echo "chats-test: skipped (needs playwright)"; fi

# Browser test against a built ../hako-code/hako and its fake engine (needs playwright)
ui-test:
	python3 tools/ui-test.py "$(HAKO_BIN)"

# Files opened in the page, in Chromium and in WebKit (Safari's): code, a table, a sound, a web
# page shut in its frame, the files a turn made, and a window pulled from wide to narrow
files-test:
	python3 tools/files-test.py "$(HAKO_BIN)" chromium
	@if python3 -c 'from playwright.sync_api import sync_playwright as s; p = s().start(); import os; ok = os.path.exists(p.webkit.executable_path); p.stop(); raise SystemExit(not ok)' 2>/dev/null; then \
		python3 tools/files-test.py "$(HAKO_BIN)" webkit; else echo "files-test: WebKit skipped (playwright install webkit)"; fi

# The page's chats in the browser build (the app's mode), in Chromium against a fake
# model: a new chat, a reload, a chat from the list, every folder's chats (playwright)
chats-test:
	@$(MAKE) --no-print-directory site DIST=dist-chats
	python3 tools/chats-test.py dist-chats

# Code sessions while both sides keep losing their connections (tools/chaosproxy.py
# cuts them every 1-4 s): every line arrives once and is answered. N=, LO=, HI=, SEED=.
chaos-test:
	@$(MAKE) --no-print-directory -C relay relay
	@$(MAKE) --no-print-directory site RELAY_URL=http://127.0.0.1:18890 DIST=dist-chaos
	python3 tools/chaos-test.py

# A code session from a phone on a slow line (tools/chaosproxy.py delays the page's
# side D ms each way, cuts or mutes it by hand): back from away, a reload, a line
# sent on a stream that went silent. D=, AWAY=.
phone-test:
	@$(MAKE) --no-print-directory -C relay relay
	@$(MAKE) --no-print-directory site RELAY_URL=http://127.0.0.1:18990 DIST=dist-phone
	python3 tools/phone-test.py

# The relay end to end: a virtual passkey links a real `hako` (:remote on in a
# pty) through a real relay, then a fresh browser signs in and drives a turn.
remote-test:
	@$(MAKE) --no-print-directory -C relay relay
	@$(MAKE) --no-print-directory site RELAY_URL=http://127.0.0.1:18793 DIST=dist-remote
	python3 tools/remote-test.py
