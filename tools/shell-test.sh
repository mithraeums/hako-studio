#!/bin/sh
# The app shell's folder server (ios/FolderServer.swift) by itself on a Mac: what it lists is
# named from the folder's own top, since the page puts the folder's name before it. It named the
# folder too, and Downloads read as one folder called Downloads with nothing in it (12-22, on the
# phone). Needs a Mac with swiftc, skipped elsewhere: GitHub's Linux machines have a swiftc
# too, without Apple's Network, and v0.2.7's site and release stopped here at first.
# And what it writes: a file that was not there yet was refused as outside the folder, on every
# phone, where folders are under /private (12-25). So it is asked on such a path too.
cd "$(dirname "$0")/.." || exit 1
[ "$(uname -s)" = Darwin ] && command -v swiftc >/dev/null 2>&1 || { echo "(shell test skipped: needs a Mac with swiftc)"; exit 0; }
T=$(mktemp -d "${TMPDIR:-/tmp}/hako-shell.XXXXXX") || exit 1
pid=
trap '{ kill $pid; wait $pid; } 2>/dev/null; rm -rf "$T"' EXIT
mkdir -p "$T/Downloads/notes" "$T/Downloads/Downloads"
echo milk > "$T/Downloads/todo.md"; echo a > "$T/Downloads/notes/a.txt"; echo same > "$T/Downloads/Downloads/same.txt"
cat > "$T/main.swift" <<'SWIFT'
import Foundation
let s = FolderServer()
s.setRoot(URL(fileURLWithPath: CommandLine.arguments[1]))
try s.start()
while s.baseURL == nil { usleep(20_000) }
print(s.baseURL!.absoluteString)
fflush(stdout)
RunLoop.main.run()
SWIFT
swiftc "$T/main.swift" ios/FolderServer.swift -o "$T/shell" 2>"$T/cc.log" || { cat "$T/cc.log"; echo "FAIL: ios/FolderServer.swift does not compile"; exit 1; }
serve() {
	{ kill $pid; wait $pid; } 2>/dev/null
	: > "$T/url"
	"$T/shell" "$1" > "$T/url" 2>/dev/null &
	pid=$!
	i=0; until [ -s "$T/url" ] || [ $i -ge 50 ]; do sleep 0.1; i=$((i+1)); done
	U=$(sed 's|index.html$||' "$T/url")
}
serve "$T/Downloads"
names() { curl -s "$U""fs/$1?prefix=$2" | python3 -c 'import json, sys; j = json.load(sys.stdin); print(" ".join(sorted(j.get("files", j.get("dirs")))))' 2>/dev/null; }
fail=0
is() { [ "$2" = "$3" ] || { echo "FAIL: $1: got '$2', wanted '$3'"; fail=1; }; }
is "the files, from the folder's top" "$(names list /)" "/Downloads/same.txt /notes/a.txt /todo.md"
is "the folders" "$(names listdirs /)" "/Downloads /notes"
is "the files under one of them" "$(names list /notes)" "/notes/a.txt"
is "a listed path reads back" "$(curl -s "$U""fs/read?path=/notes/a.txt")" "a"

R=$(cd "$T/Downloads" && pwd -P)
serve "$R"
post() { curl -s -o /dev/null -w '%{http_code}' -X POST --data-binary "${2:-}" "$U""fs/$1"; }
is "the same files, under /private" "$(names list /)" "/Downloads/same.txt /notes/a.txt /todo.md"
is "a file that was not there is written" "$(post 'write?path=/new/deep/a.txt&append=0' hello) $(cat "$R/new/deep/a.txt" 2>&1)" "200 hello"
is "a file is moved" "$(post 'move?path=/new/deep/a.txt&to=/b.txt') $(cat "$R/b.txt" 2>&1)" "200 hello"
is "never over one that is there" "$(post 'move?path=/b.txt&to=/todo.md') $(cat "$R/todo.md")" "409 milk"
is "nothing is written outside the folder" "$(post 'write?path=/../out.txt&append=0' no) $(ls "$T" | grep -c out.txt)" "403 0"
one() { curl -s "$U""fs/dir?path=/$1" | python3 -c 'import json, sys; j = json.load(sys.stdin); print(*sorted(j["dirs"]), *sorted(f["name"] for f in j["files"]))' 2>/dev/null; }
is "one level of it, by name alone" "$(one '&names=1')" "$(one)"
is "one level of it, with sizes" "$(curl -s "$U""fs/dir?path=/" | python3 -c 'import json, sys; j = json.load(sys.stdin); print(*sorted(j["dirs"]), *sorted("%s:%d" % (f["name"], f["bytes"]) for f in j["files"]))' 2>/dev/null)" "Downloads new notes b.txt:5 todo.md:5"
mkdir -p "$R/kept/.git" "$R/bare"
is "hako takes no folder with something in it, hidden or not" "$(post 'remove?path=/kept&empty=1') $(post 'remove?path=/bare&empty=1') $(post 'remove?path=/b.txt&empty=1') $(ls -d "$R/kept/.git" "$R/bare" "$R/b.txt" 2>/dev/null | wc -l | tr -d ' ')" "409 200 200 1"
is "the page's own delete takes it whole" "$(post 'remove?path=/kept') $(ls -d "$R/kept" 2>/dev/null)" "200 "
chmod 555 "$R/notes"
is "one it may not write to says so" "$(post 'write?path=/notes/c.txt&append=0' no)" "403"
chmod 755 "$R/notes"
[ $fail = 0 ] && echo "shell: ok"
exit $fail
