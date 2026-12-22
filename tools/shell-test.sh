#!/bin/sh
# The app shell's folder server (ios/FolderServer.swift) by itself on a Mac: what it lists is
# named from the folder's own top, since the page puts the folder's name before it. It named the
# folder too, and Downloads read as one folder called Downloads with nothing in it (12-22, on the
# phone). Needs a Mac with swiftc, skipped elsewhere: GitHub's Linux machines have a swiftc
# too, without Apple's Network, and v0.2.7's site and release stopped here at first.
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
"$T/shell" "$T/Downloads" > "$T/url" 2>/dev/null &
pid=$!
i=0; until [ -s "$T/url" ] || [ $i -ge 50 ]; do sleep 0.1; i=$((i+1)); done
U=$(sed 's|index.html$||' "$T/url")
names() { curl -s "$U""fs/$1?prefix=$2" | python3 -c 'import json, sys; j = json.load(sys.stdin); print(" ".join(sorted(j.get("files", j.get("dirs")))))' 2>/dev/null; }
fail=0
is() { [ "$2" = "$3" ] || { echo "FAIL: $1: got '$2', wanted '$3'"; fail=1; }; }
is "the files, from the folder's top" "$(names list /)" "/Downloads/same.txt /notes/a.txt /todo.md"
is "the folders" "$(names listdirs /)" "/Downloads /notes"
is "the files under one of them" "$(names list /notes)" "/notes/a.txt"
is "a listed path reads back" "$(curl -s "$U""fs/read?path=/notes/a.txt")" "a"
[ $fail = 0 ] && echo "shell: ok"
exit $fail
