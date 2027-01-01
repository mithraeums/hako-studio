#!/bin/sh
# Which of hako's functions can pause, and whether one of them is called through a
# pointer. The build makes only those pausable that reach a request or a sleep by
# plain calls (asyncify-ignore-indirect in the Makefile). One that gets there through
# a pointer would come back into a stack that was never folded: wrong answers, no error.
# So the build stops here instead.
#
#   sh tools/pause-check.sh WASM_OPT hako.wasm [the asyncify flags]
opt=$1; wasm=$2; shift 2
pauses=$("$opt" "$@" --pass-arg=asyncify-verbose "$wasm" -o /dev/null | sed -n 's/^\[asyncify\] \([^ ]*\) can change the state.*/\1/p' | sort -u)
echo "$pauses" | grep -qx hk_http_fetch || { echo "pause-check: wasm-opt no longer says which functions pause"; exit 1; }
# clAnimThread draws a terminal's spinner, on a thread this build has not got
bad=$("$(dirname "$opt")/wasm-dis" "$wasm" -o - | grep '^ (elem ' | tr ' ()' '\n\n\n' | sed -n 's/^\$//p' | grep -vx clAnimThread | while read -r f; do
	echo "$pauses" | grep -x "$f"
done)
[ -z "$bad" ] || { echo "pause-check: called through a pointer, and leads to a request or a sleep:" $bad; exit 1; }
