#!/bin/sh
# apart-test.sh: this repo builds and passes apart from its neighbors. The site
# builds hako.wasm from the hako-code release agent.pin names, checked by sum,
# never from hako-code's main (12-09: every code push and a daily rebuild changed
# the live site, and a studio tag could not be rebuilt the same later), and a
# change next door is not a failure here. Usage: sh tools/apart-test.sh
cd "$(dirname "$0")/.." || exit 1
fail=0
say() { echo "FAIL  $*"; fail=1; }
sha() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$@"; else shasum -a 256 "$@"; fi | cut -c1-64; }

line=$(grep '^v' agent.pin 2>/dev/null | head -1)
echo "$line" | grep -qE '^v[0-9]+\.[0-9]+\.[0-9]+ [0-9a-f]{64}$' || say "agent.pin names no release and sum: '$line'"

if grep -nE 'hako-code/(main|master)/' Makefile Dockerfile .github/workflows/*.yml; then
	say "a build fetches hako-code's main (above)"
fi
if grep -nE 'repository_dispatch|schedule:' .github/workflows/deploy.yml; then
	say "the site redeploys without a studio change (above)"
fi

tmp=$(mktemp -d "${TMPDIR:-/tmp}/apart-test.XXXXXX") || exit 1
trap 'rm -rf "$tmp"' EXIT
printf 'int main(void) { return 0; }\n' > "$tmp/pinned.c"
printf 'int main(void) { return 1; }\n' > "$tmp/other.c"
sum=$(sha "$tmp/pinned.c")
fetch() { make -s fetch HAKO_LOCAL= HAKO_SRC="$tmp/got.c" AGENT_PIN="v9.9.9 $sum" HAKO_REPO="file://$tmp/$1" >"$tmp/log" 2>&1; }

# the pinned file is fetched as it is
rm -f "$tmp/got.c"
if fetch pinned.c && cmp -s "$tmp/pinned.c" "$tmp/got.c"; then :; else say "the pinned file was not fetched"; sed 's/^/      /' "$tmp/log"; fi

# any other file is refused, and nothing is left behind to build from
rm -f "$tmp/got.c"
fetch other.c && say "a file that is not the pinned one was fetched"
[ -f "$tmp/got.c" ] && say "a refused fetch left a hako.c behind"

# studio's check passes whatever page hako-code carries: code takes a studio
# release on its own, so an edit here is not a failure there or here
printf '#define HAKO_WEB_STUDIO "v0.0.1"\n#define HAKO_WEB_SRC_HASH "0000000000000000"\n' > "$tmp/hako_web.h"
make -s -f "${MAKEFILE:-Makefile}" check AGENT_DIR="$tmp" >"$tmp/log" 2>&1 || { say "studio's check failed on hako-code's older page"; grep FAIL "$tmp/log" | sed 's/^/      /'; }

# a theme the editor has and this page does not is a note, not a failure
if [ -f ../hako-edit/tools/themes.py ] && [ -f ../hako-edit/hake.c ]; then
	mkdir -p "$tmp/hako-edit/tools" "$tmp/hako-studio"
	cp ../hako-edit/tools/themes.py "$tmp/hako-edit/tools/"
	awk '{ print } /HK_THEMES\[\] = \{/ { getline; print; sub(/\{"[a-z0-9-]+",/, "{\"apart\","); print }' ../hako-edit/hake.c > "$tmp/hako-edit/hake.c"
	cp index.html "$tmp/hako-studio/index.html"
	if make -s -f "${MAKEFILE:-Makefile}" themes-check THEMES_PY="$tmp/hako-edit/tools/themes.py" >"$tmp/log" 2>&1; then
		grep -q differs "$tmp/log" || say "the theme check did not see the editor's new theme: $(cat "$tmp/log")"
	else say "the theme check failed on a theme the editor has and this page does not"; sed 's/^/      /' "$tmp/log"; fi
	cmp -s index.html "$tmp/hako-studio/index.html" || say "the theme check wrote index.html"
fi

# the sum is the tag's hako.c, when a checkout next door has the tag
tag=${line%% *}
if [ -n "$tag" ] && git -C ../hako-code cat-file -e "$tag:hako.c" 2>/dev/null; then
	want=$(git -C ../hako-code show "$tag:hako.c" | sha)
	[ "$want" = "${line#* }" ] || say "agent.pin's sum is not $tag's hako.c ($want)"
fi

[ $fail = 0 ] || exit 1
echo "apart: the site builds hako-code $tag, checked by sum; neighbors' changes wait to be taken"
