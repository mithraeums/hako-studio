#!/usr/bin/env python3
"""The page's chats in the browser build (the app's mode: hako.wasm in the page), in
Chromium, against a fake OpenAI-style model: no network, no account.

A new chat is a new chat (12-05, the app: the next line went on in the old one), a
reload shows the chat that was open (the page came up empty over a chat that went
on), a chat opened from the list is the one a reload finds, another folder keeps its
own, the list of every folder's chats has them all and opens one in its folder, and
?chat= (the app's way in) opens that chat.

Then the desktop page, against a real `hako --serve` and the fake engine (when
../hako-code/hako is built): a chat hako picked back up at its start is drawn, in
order with what follows, after a reload too, and every folder's chats open there.

Needs python3 + playwright (pip install playwright && playwright install chromium)
and a built site: make chats-test does both. Usage: python3 tools/chats-test.py [dist]"""
import os, re, json, subprocess, sys, tempfile, threading, time, http.server
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("pip install playwright && playwright install chromium")

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "dist-chats"))
SP, FP = 18897, 18898
asked = []

WORK = [("write_file", {"path": "notes.md", "content": '# notes\n\nhello "there"\n'}), ("read_file", {"path": "notes.md"}),
        ("edit_file", {"path": "notes.md", "old": "hello", "new": "goodbye"}), ("read_file", {"path": "notes.md", "start": 3, "end": 3}),
        ("grep", {"pattern": "goodbye"}), ("glob", {"pattern": "*.md"}), ("list_dir", {"path": "."}), ("read_file", {"path": "missing.txt"}),
        ("write_file", {"path": "AGENTS.md", "content": "Answer like a sailor.\n"}), ("remember", {"text": "the boat is called Ida"}),
        ("write_file", {"path": "log/may/first.md", "content": "calm sea\n"}), ("read_file", {"path": "log/may/first.md"}), ("list_dir", {"path": ".."})]
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="12"><rect width="24" height="12"/></svg>'
class Model(http.server.BaseHTTPRequestHandler):
    """the provider: says "noted" to everything, and keeps what it was sent. Asked to DRAW it
    writes a file, then names it; asked to WORK it calls each file tool in turn. Asked to HANG
    it says so much of its reply (all of it, with HANG 0: nothing at all) and goes silent; `left`
    counts the callers that hung up on it. Asked for it SLOW it thinks for two seconds first"""
    left = 0
    def log_message(self, *a): pass
    def cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
    def do_OPTIONS(self):
        self.send_response(204); self.cors(); self.end_headers()
    def do_GET(self):
        self.send_response(200); self.cors(); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps({"data": [{"id": "fake"}] + [{"id": "model-%03d" % i} for i in range(120)]}).encode())
    def do_POST(self):
        asked.append(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode())
        self.send_response(200); self.cors(); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        sent = json.loads(asked[-1])["messages"]; last = sent[-1]
        say = {"content": "noted"}
        if last["role"] == "user" and "SLOW" in str(last["content"]): time.sleep(2)
        if last["role"] == "user" and "HANG" in str(last["content"]):
            if "HANG 0" not in last["content"]: self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": {"content": "The first half of it"}}]}).encode() + b'\n\ndata: {"choices":[{"delta":{"content":" and a torn')
            self.wfile.flush(); self.connection.settimeout(30)
            try: self.connection.recv(1); Model.left += 1          # the page's end closed: nothing else comes on it
            except OSError: pass
            return
        at = max([i for i, m in enumerate(sent) if m["role"] == "user" and "WORK" in str(m["content"])], default=-1)
        done = sum(1 for m in sent[at:] if m["role"] == "tool") if at >= 0 and (last["role"] == "tool" or at == len(sent) - 1) else len(WORK)
        if last["role"] == "user" and "DRAW" in str(last["content"]):
            say = {"tool_calls": [{"index": 0, "id": "c1", "type": "function", "function": {"name": "write_file", "arguments": json.dumps({"path": "logo.svg", "content": SVG})}}]}
        elif done < len(WORK):
            say = {"tool_calls": [{"index": 0, "id": "w%d" % done, "type": "function", "function": {"name": WORK[done][0], "arguments": json.dumps(WORK[done][1])}}]}
        elif at < 0 and "wrote " in str(last["content"]): say = {"content": "I drew `logo.svg`."}
        self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": say}]}).encode() + b"\n\ndata: [DONE]\n\n")

if not os.path.exists(os.path.join(DIST, "hako.wasm")): sys.exit("no site at " + DIST + " (make chats-test builds one)")
model = http.server.ThreadingHTTPServer(("127.0.0.1", FP), Model)
threading.Thread(target=model.serve_forever, daemon=True).start()
static = subprocess.Popen([sys.executable, os.path.join(HERE, "serve-static.py"), DIST, str(SP)],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(0.8)
U = "http://127.0.0.1:%d" % SP
RC = "ai_provider=custom\nai_endpoint=http://127.0.0.1:%d/v1/chat/completions\nai_api_key=sk-FAKE-chats-test\nai_model=fake\n" % FP
res, errors = [], []
def ck(c, what): res.append(("ok   " if c else "FAIL ") + what)

try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(bypass_csp=True, viewport={"width": 1200, "height": 820})
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        # a returning visitor's store: a key for the fake model, the first-visit notice read
        pg.goto(U + "/favicon.ico")
        pg.evaluate("""async (rc) => {
            const root = await navigator.storage.getDirectory();
            const d = await root.getDirectoryHandle('hako', { create: true });
            const f = await d.getFileHandle('.hakorc', { create: true });
            const w = await f.createWritable(); await w.write(rc); await w.close();
            localStorage.setItem('hako.studio.settings', JSON.stringify({ browser_notice: true }));
        }""", RC)
        def boot(url="/index.html"):
            pg.goto(U + url)
            pg.wait_for_function("() => typeof state === 'object' && caps.has && caps.has('wasm')", timeout=20000)
            pg.wait_for_timeout(2000)
        def say(text):
            n = pg.locator('#log .turn.model').count()
            pg.fill('#input', text); pg.keyboard.press('Enter')
            pg.wait_for_function("(n) => document.querySelectorAll('#log .turn.model').length > n", arg=n, timeout=20000)
            pg.wait_for_timeout(600)
        users = lambda: pg.eval_on_selector_all('#log .turn.user', "els => els.map(e => e.textContent)")
        has = lambda t: any(t in u for u in users())

        boot()
        say("the first chat")
        ck(has("the first chat"), "a line and its reply")
        pg.click('#btn-new'); pg.wait_for_timeout(1500)
        ck(not users(), "new chat: an empty chat")
        say("the second chat")
        ck(has("the second chat") and not has("the first chat"), "the new chat shows its own line alone")
        ck("the first chat" not in asked[-1], "the model is not sent the old chat with the new one")
        pg.wait_for_timeout(800)
        rows = pg.eval_on_selector_all('#sessions .sess .nm', "els => els.map(e => e.textContent)")
        ck(len(rows) == 2, "the menu lists both chats: %s" % rows)

        boot()
        ck(has("the second chat") and not has("the first chat"), "a reload shows the chat that was open: %s" % users())
        pg.locator('#sessions .sess', has_text="the first chat").first.click(); pg.wait_for_timeout(2000)
        ck(has("the first chat") and not has("the second chat"), "a chat from the list is shown")
        boot()
        ck(has("the first chat") and not has("the second chat"), "and a reload comes back to it: %s" % users())
        say("more in the first")
        ck(has("more in the first") and has("the first chat"), "it goes on where it was")

        # 12-22: a line with a letter of two bytes or more (\u00e9, the \u2019 an iPhone types by itself, an
        # emoji) never reached hako, and the page went on thinking. Since hako v0.4.3
        last = lambda: json.loads(asked[-1])["messages"][-1]["content"]
        odd = "don\u2019t skip the caf\u00e9 \U0001F600"
        say(odd); ck(last() == odd, "a curly apostrophe, an accent and an emoji are asked as typed (%r)" % last())
        # and from hako v0.4.9: quotes and line breaks without their JSON escapes, and a line over 4 KB at all
        at = pg.evaluate("async () => (await (await fetch('/api/state')).json()).version") or ""
        at = [int(n) for n in at.split(" ")[0].split(".") if n.isdigit()]
        if at and tuple(at) >= (0, 4, 9):
            for t, what in (('say "hi" to C:\\new\nand on', "quotes, a backslash and a line break too"), ("long " * 1500 + '"end"', "and a line of 7 KB, whole")):
                say(t); ck(last() == t, what)
            # the picker had the first forty of a provider's models, and each look at one was kept in the chat
            seen = pg.evaluate("""async () => { const get = async (p) => (await fetch(p)).json(), rows = async () => (await get('/api/history?id=' + state.session)).messages;
                const before = await rows(), m = await get('/api/models'), pr = await get('/api/providers'), after = await rows();
                return [m.catalog.length, pr.providers.length > 5, after.length - before.length, after.filter((r) => /^resumed: /.test(r.content || '')).length]; }""")
            ck(seen == [121, True, 0, 0], "the picker has all of a provider's 121 models, and looking leaves nothing in the chat %s" % seen)
            # 12-30: a phone's models page asks for both at once. The second question took the first one's place, and the page stood
            # empty; opened while a reply was on its way, the question took the reply for its answer, and the page went on thinking
            both = """async () => { const [m, p] = await Promise.all(['/api/models', '/api/providers'].map(async (u) => (await fetch(u)).json())); return [m.catalog.length, p.providers.length > 5]; }"""
            got = pg.evaluate(both); ck(got == [121, True], "models and providers, asked for at once, both come %s" % got)
            n = pg.locator('#log .turn.model').count()
            pg.fill('#input', "take it SLOW"); pg.keyboard.press('Enter'); pg.wait_for_timeout(600)
            got = pg.evaluate(both)
            try: pg.wait_for_function("() => !busy", timeout=6000)
            except Exception: pass
            stuck, new = pg.evaluate("busy"), pg.locator('#log .turn.model').all_inner_texts()[n:]
            if stuck: pg.evaluate("setBusy(false)")
            ck(got == [121, True] and not stuck and "noted" in " ".join(new), "asked for while a reply is on its way, they come, and so does the reply (%s, still busy: %s, %r)" % (got, stuck, new))
        else:                                  # an older one reads no line over 4 KB: said, not thought about for good
            pg.fill('#input', "long " * 1500); pg.keyboard.press('Enter')
            pg.wait_for_selector('#log .turn.error', timeout=20000)
            ck("too long" in pg.inner_text('#log .turn.error') and not pg.evaluate("() => busy"), "with hako %s a line of 7 KB is refused in words" % at)

        # 12-28: the button showed three dots until all of a reply had come, and a provider that
        # went silent held the page for as long as the network did. A stop, by the button, from hako v0.4.11
        if pg.evaluate("caps.has('stop')"):
            def hang(line, more=""):
                n, left = pg.locator('#log .turn.model').count(), Model.left
                pg.fill('#input', line); pg.keyboard.press('Enter'); pg.wait_for_timeout(900)
                label = pg.inner_text('#send').strip()
                if more: pg.fill('#input', more); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
                t = time.time(); pg.click('#send')
                pg.wait_for_function("(m) => m ? [...document.querySelectorAll('#log .turn.user')].some((e) => e.textContent.includes(m)) && !busy : !busy", arg=more, timeout=20000)
                took = time.time() - t; pg.wait_for_timeout(500)
                return label, took, " | ".join(pg.locator('#log .turn').all_inner_texts()[-4:]), Model.left - left
            label, took, seen, left = hang("HANG halfway")
            ck(label == 'stop' and took < 2, "a reply can be stopped by its button (%r, %.1f s)" % (label, took))
            ck("The first half of it" in seen and "torn" not in seen and left == 1, "what had come stays, and the provider is hung up on (%r, %d)" % (seen, left))
            say("and after it")
            sent = json.loads(asked[-1])["messages"]
            ck(sent[-1]["content"] == "and after it" and any("The first half of it" in str(m["content"]) for m in sent if m["role"] == "assistant"), "the next message works, and the model knows what it had said")
            label, took, seen, left = hang("HANG 0")
            ck(took < 2 and "interrupted" in seen and not re.search("rror|network|key", seen.split("HANG 0")[-1]), "one that had said nothing yet is stopped too, and told as a stop (%.1f s, %r)" % (took, seen))
            label, took, seen, left = hang("HANG again", more="a line meanwhile")
            ck("a line meanwhile" in seen and "noted" in seen and took < 6, "a line that waited is sent once the reply is stopped (%.1f s, %r)" % (took, seen))
        else: ck(pg.evaluate("(() => { setBusy(true); const t = $('send').textContent; setBusy(false); return t; })()") == '\u2026', "no stop button with a hako that cannot be stopped (before v0.4.11)")

        # another folder, as the folder picker opens one, then every folder's chats
        pg.evaluate("() => post('/api/open', '/workspace/other-place')"); pg.wait_for_timeout(2000)
        ck(not users(), "another folder with no chats yet: an empty chat")
        say("a chat elsewhere")
        ck(has("a chat elsewhere"), "its first line stays on screen")
        pg.wait_for_timeout(800)
        allbtn = pg.locator('#btn-all')
        ck(allbtn.is_visible() and "every folder" in (allbtn.text_content() or ""), "the menu offers every folder's chats")
        allbtn.click(); pg.wait_for_timeout(1500)
        labels = pg.eval_on_selector_all('.modal .grouplabel', "els => els.map(e => e.textContent)")
        ck(labels[:2] == ["other-place · here", "workspace"], "every folder, this one first: %s" % labels)
        names = pg.eval_on_selector_all('.modal .sess .nm', "els => els.map(e => e.textContent)")
        ck(set(names) >= {"a chat elsewhere", "the first chat", "the second chat"}, "with every chat: %s" % names)
        pg.locator('.modal .sess', has_text="the second chat").first.click(); pg.wait_for_timeout(3000)
        ck(has("the second chat") and not has("a chat elsewhere"), "a chat in another folder opens there: %s" % users())
        ck(pg.evaluate("() => state.dir") == "/workspace", "and the page is in that folder")

        # 12-11, the user's video: files in the phone's own chat went from its folder (the app's
        # /Downloads) up to /, and home went to /workspace. From the chat's folder down, nothing above
        def files_view(setup="() => {}"):
            pg.evaluate("(f) => { (new Function('return ' + f))()(); openBrowser(); }", setup); pg.wait_for_timeout(1500)
            v = pg.evaluate("""() => { const m = document.querySelector('.modal'), cr = [...m.querySelectorAll('.crumbs:not(.places) .crumb')].map((b) => b.textContent);
                const rows = [...m.querySelectorAll('.opt, button')].map((b) => b.textContent.trim());
                return [cr, rows.includes('../'), rows.includes('home'), m.querySelector('h2').textContent]; }""")
            pg.locator('.modal button:has-text("close")').last.click(); pg.wait_for_timeout(300)
            return v
        fw = files_view()
        ck(fw == [[], False, False, "files \u00b7 workspace"], "files starts at the chat's folder, which its title names: no / above it, no home %s" % fw)
        pg.evaluate("() => post('/api/mkdir', '/workspace/beds').then(() => openBrowser())"); pg.wait_for_timeout(1200)
        pg.locator('.modal .opt:has-text("beds/")').last.click(); pg.wait_for_timeout(600)
        sub = pg.evaluate("() => [[...document.querySelectorAll('.modal .crumbs:not(.places) .crumb')].map((b) => b.textContent), [...document.querySelectorAll('.modal .opt')].some((b) => b.textContent.trim() === '../')]")
        ck(sub == [["workspace", "beds"], True], "in a folder of it the path is there, back up to the top %s" % sub)
        pg.locator('.modal button:has-text("close")').last.click(); pg.wait_for_timeout(300)
        fa = files_view("() => { state.dir = '/Downloads'; state.home = '/workspace'; }")
        ck(fa == [[], False, False, "files \u00b7 Downloads"], "in the app's folder too, outside the workspace %s" % fa)

        # 12-11, the user: the app's menu has every chat. Here the phone's own, from every folder
        ap = pg.context.new_page(); ap.on("pageerror", lambda e: errors.append(str(e)))
        ap.add_init_script("window.webkit = { messageHandlers: { say: { postMessage: () => {} } } };")
        ap.goto(U + "/index.html")
        ap.wait_for_function("() => typeof state === 'object' && caps.has && caps.has('wasm')", timeout=20000)
        ap.wait_for_timeout(2500); ap.evaluate("() => refreshLocal()"); ap.wait_for_timeout(1500)
        listed = ap.eval_on_selector_all('#sessions .sess .nm', "els => els.map(e => e.textContent)")
        ck(ap.evaluate("() => ONE_LIST") and {"a chat elsewhere", "the first chat", "the second chat"} <= set(listed)
           and ap.locator('#btn-all').is_hidden(), "the app's menu lists the phone's chats from every folder, no every folder button: %s" % listed)
        ap.close()

        # the app loads the page in a folder with ?chat= (a chat from every folder's list)
        ids = dict((t, i) for i, t in pg.evaluate("() => sessionList.map(s => [s.id, s.title])"))
        boot("/index.html?load=3&chat=" + ids.get("the first chat", "0"))
        ck(has("the first chat") and not has("the second chat"), "?chat= opens that chat: %s" % users())
        ck("chat=" not in pg.url and "load=3" in pg.url, "and leaves the address without it")
        boot()
        ck(has("the first chat"), "a reload after it stays in that chat")
        # 12-22: a drawing in the browser's own folder, by the name a reply gives it
        # (by hako's own words for it: an event made up here once hid that the page looked for others)
        say("DRAW me a logo"); pg.wait_for_timeout(900)
        svg = pg.evaluate('''async () => {
            const r = await fetch('/api/media?path=logo.svg'), n = await fetch('/api/media?path=nothing.svg');
            const im = [...document.querySelectorAll('#log .media img')].pop();
            return [r.status, r.headers.get('content-type'), n.status, im ? im.alt + ' ' + im.naturalWidth : 'none']; }''')
        ck(svg == [200, 'image/svg+xml', 404, 'logo.svg 24'], f"a drawing the turn wrote in the browser's own folder shows under its reply ({svg})")
        # 12-29: "save" on a PDF in the browser's own folder said "could not read"
        pdf = b'%PDF-1.7\n\x00\xff\xfe' + bytes(range(256)) * 40
        try:
            with pg.expect_download(timeout=8000) as d:
                pg.evaluate('''async (b) => {      // the way in for a picture keeps any bytes as they are
                    const r = await (await fetch('/api/image', { method: 'POST', body: new Blob([new Uint8Array(b)], { type: 'image/png' }) })).json();
                    await saveOut(r.marker, 'report.pdf'); }''', list(pdf))
            name, got = d.value.suggested_filename, open(d.value.path(), 'rb').read()
        except Exception as e: name, got = str(e)[:80], b''
        ck(name == 'report.pdf' and got == pdf, f"a PDF in the browser's own folder is saved whole ({name}, {len(got)} of {len(pdf)} bytes)")
        # 12-22: the page's own agent can write a file and never could read one back (hako's read_file
        # asked the system for it, and a browser has none), nor its project's notes, nor its memory
        if at and tuple(at) >= (0, 4, 9):
            say("WORK on the notes"); got = [m["content"] for m in json.loads(asked[-1])["messages"] if m["role"] == "tool"][-len(WORK):]
            want = ["wrote ", 'hello "there"', "wrote ", 'goodbye "there"', "notes.md", "notes.md", "notes.md", "error: no such file", "wrote ", "",
                    "wrote ", "calm sea", "error: path outside project"]
            off = [(WORK[i][0], g[:80]) for i, g in enumerate(got) if want[i] not in g or (g.startswith("error") and not want[i].startswith("error"))]
            ck(len(got) == len(WORK) and not off, "the page's own agent: each file tool does its work %s" % off)
            say("and now"); body = json.loads(asked[-1]); sys_ = json.dumps(body["messages"][0]); tools = {t["function"]["name"] for t in body["tools"]}
            # from v0.4.10 a page has hako's own file commands (mkdir, mv, cp, rm) as its shell, and says so
            few = "only simple file commands" in sys_ if "run_shell" in tools else "no shell" in sys_
            ck("read_file" in tools and "delegate" not in tools and few, "its model is offered nothing a page cannot do, and told what there is of a shell (%s)" % sorted(tools))
            # 12-26: usage asks hako behind the page: what it answers is the page's, not a line in the chat
            def usage(first=""):         # opened, right after another command if one is named; until it has its answer
                was = pg.evaluate("(c) => { const n = document.querySelectorAll('#log > .turn').length; if (c) post('/api/slash', c); openUsage(); return n; }", first)
                try: pg.wait_for_function("() => !/^asking/.test(document.querySelector('.modal .body').innerText)", timeout=30000)
                except Exception: pass
                pg.wait_for_timeout(300)
                return was, pg.inner_text('.modal .body'), pg.evaluate("document.querySelectorAll('#log > .turn').length"), pg.locator('#log > .turn').last.inner_text()
            n, u, after, _ = usage()
            pg.evaluate("document.querySelectorAll('.scrim').forEach((e) => e.remove())")
            ck(after == n and u and "asking" not in u, f"usage in the browser's own agent: asked behind the page, the chat stays as it was ({n} {after}, {u!r})")
            n, u, after, last = usage(":mode")
            ck(after == n + 2 and "mode" in last and "asking" not in u, f"and when another command is still at it, that one's answer goes to the chat ({n} {after}, {last!r}, {u!r})")
            pg.evaluate("document.querySelectorAll('.scrim').forEach((e) => e.remove()); openSettings()"); pg.wait_for_timeout(300)
            where = pg.evaluate("document.querySelector('.modal .spane[data-pane=data] .note').textContent")
            pg.evaluate("document.querySelectorAll('.scrim').forEach((e) => e.remove())")
            ck("the chats you have here" in where and "~/.hako" not in where, "settings says these chats live in this browser (%r)" % where)
            ck("Answer like a sailor" in sys_ and "the boat is called Ida" in sys_, "and it reads the folder's notes and what it was told to remember (%s, %s)" % ("sailor" in sys_, "Ida" in sys_))
        # 12-22: the built page runs its own two scripts and no other: their fingerprints are in its
        # policy (embed.sh --csp). The other pages here go round it, since playwright waits with eval;
        # this one does not: a whole chat, the worker, wasm on the page (the relay's sealing), then
        # scripts planted by a tag, a handler, an address and another site, which must not run
        ctx = b.new_context(viewport={"width": 1200, "height": 820}); ctx.add_init_script("window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => __csp.push(e.effectiveDirective + ' ' + e.blockedURI))")
        cp = ctx.new_page(); cp.on("pageerror", lambda e: errors.append(str(e)))
        def until(js, secs=20):
            end = time.time() + secs
            while time.time() < end:
                if cp.evaluate(js): return True
                time.sleep(0.1)
            return False
        cp.goto(U + "/favicon.ico")
        cp.evaluate('''async (rc) => { const root = await navigator.storage.getDirectory(), d = await root.getDirectoryHandle('hako', { create: true });
            const f = await d.getFileHandle('.hakorc', { create: true }), w = await f.createWritable(); await w.write(rc); await w.close();
            localStorage.setItem('hako.studio.settings', JSON.stringify({ browser_notice: true })); }''', RC)
        cp.goto(U + "/index.html")
        up = until("typeof state === 'object' && caps.has && caps.has('wasm')")
        time.sleep(1)
        cp.fill('#input', 'under the policy'); cp.keyboard.press('Enter')
        said = until("[...document.querySelectorAll('#log .turn.model')].some((e) => /noted/.test(e.textContent))")
        wasm = cp.evaluate("(async () => { try { await WebAssembly.compile(await (await fetch('hako.wasm')).arrayBuffer()); return 'ok'; } catch (e) { return e.message; } })()")
        blocked = cp.evaluate("__csp.slice()")
        ck(up and said and wasm == 'ok' and not blocked, f"under its policy the page starts, chats and compiles its wasm ({up}, {said}, {wasm}, blocked {blocked[:3]})")
        cp.evaluate('''() => { const s = document.createElement('script'); s.textContent = 'window.__planted = "a tag"'; document.body.appendChild(s);
            const d = document.createElement('div'); d.innerHTML = '<img src="data:," onerror="window.__planted = 1"><a id="jsa" href="javascript:void(window.__planted = 2)">x</a>'; document.body.appendChild(d);
            const r = document.createElement('script'); r.src = 'https://evil.example/x.js'; document.body.appendChild(r); document.getElementById('jsa').click(); }''')
        time.sleep(0.6)
        after = cp.evaluate("[window.__planted === undefined ? '' : String(window.__planted), __csp.filter((x) => x.startsWith('script-src')).length]")
        ck(after[0] == '' and after[1] >= 4, f"a script planted in the page does not run: a tag, a handler, a link, another site's ({after})")
        # 12-23: the notice of a first visit said "your files never leave here" while a model reads the ones it
        # opens, and named a desktop app nobody can get. It says what goes to the provider, and what we get: nothing
        nv = b.new_context(bypass_csp=True, viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True).new_page()
        nv.goto(U + "/index.html"); nv.wait_for_selector('.modal', timeout=20000); nv.wait_for_timeout(400)
        first = nv.inner_text('.modal'); fits = nv.evaluate("(() => { const b = document.querySelector('.modal .body'), r = document.querySelector('.modal').getBoundingClientRect(); return b.scrollHeight <= b.clientHeight + 1 && r.top >= 0 && r.bottom <= innerHeight; })()")
        ck("nothing comes to us" in first and "provider" in first and "the files hako opens" in first and "never leave" not in first and "desktop app" not in first,
           "a first visit is told what goes to the model's provider and that nothing comes to us (%r)" % first[:400])
        ck(fits, "and all of it is on a phone's screen at once")
        nv.click('.modal button:has-text("understood")'); nv.reload(); nv.wait_for_timeout(2500)
        ck(nv.locator('.modal').count() == 0, "and it is said once")
        # this page asks for a key itself and ends the turn right after; hako's own prompts go when their turn does, this one stays
        nv.fill('#input', ':login gemini'); nv.press('#input', 'Enter'); nv.wait_for_timeout(1500)
        ck(nv.locator('.modal input').count() == 1 and nv.locator('#pending').count() == 1 and not nv.evaluate("busy"), "the box this page asks for a key in stays up, its turn being over")
        # 12-26: `:login nous` said "Get one here:" and then the drawing of Nous's logo, which a change of 11-28 had put in place of the address
        page = open(os.path.join(DIST, "index.html")).read()
        keys = dict(re.findall(r"^\t\t'?([\w-]+)'?: '([^']*)',$", page.split("const KEY_URL = {")[1].split("\n\t};")[0], re.M))
        ck(len(keys) >= 13 and all(re.fullmatch(r"https://[a-z0-9.-]+\.[a-z]+(/[\w./-]*)?", u) for u in keys.values()), "every place to get a key is an address (%s)" % ", ".join("%s: %.30s" % k for k in keys.items() if not k[1].startswith("https://")))
        nv.fill('.modal input', ''); nv.press('.modal input', 'Enter'); nv.wait_for_timeout(500)
        nv.fill('#input', ':login nous'); nv.press('#input', 'Enter'); nv.wait_for_timeout(1500)
        ck("Get one here: https://portal.nousresearch.com" in nv.inner_text('#log'), "and hako says it when one signs in (%r)" % nv.inner_text('#log')[-160:])
        # 12-30: openai is the ChatGPT sign-in now, which a web page cannot finish, and openai-api the key
        while nv.locator('.modal').count(): nv.locator('.modal > .x').last.click(); nv.wait_for_timeout(500)
        nv.fill('#input', ':login openai'); nv.press('#input', 'Enter'); nv.wait_for_timeout(900)
        ck(nv.locator('.modal input').count() == 0 and "`:login openai-api` takes an API key" in nv.inner_text('#log'), "openai is a sign-in, and the page names where a key goes (%r)" % nv.inner_text('#log')[-200:])
        nv.fill('#input', ':login openai-api'); nv.press('#input', 'Enter'); nv.wait_for_timeout(900)
        ck("Get one here: https://platform.openai.com/api-keys" in nv.inner_text('#log') and nv.locator('.modal input').count() == 1, "and there it asks for one (%r)" % nv.inner_text('#log')[-160:])
        # hako says "key saved" behind the row's words: the row counts as saved, and its words stay its words
        left = []; nv.route(lambda u: not u.startswith("http://127.0.0.1:"), lambda r: (left.append(r.request.url), r.abort()))
        nv.fill('.modal input', 'sk-FAKE-chats-test'); nv.press('.modal input', 'Enter'); nv.wait_for_timeout(2500)
        row = nv.evaluate("async () => { const j = await (await fetch('/api/providers')).json(); providersSeen.set(REMOTE_ID, j); return [j.providers.find((p) => p.name === 'openai-api'), provNow(), state.provider]; }")
        if tuple(at) >= (0, 4, 11):
            ck(row[0]["saved"] and row[0]["active"] and "\u00b7" not in row[0]["desc"] and row[1:] == ["openai-api"] * 2, "the key pasted, its row is saved and the one in use, by its own name %s" % row)
        b.close()
except Exception as e:
    ck(False, "the run stopped: " + str(e).split("\n")[0])
finally:
    static.kill(); model.shutdown()

# the desktop page: hako --serve itself, a chat it picked back up, every folder
R = os.path.realpath(os.path.join(HERE, "..", ".."))
HAKO, FAKE = os.environ.get("HAKO_BIN") or R + "/hako-code/hako", R + "/hako-code/tools/tty/fakehakm.py"
WEB = os.environ.get("CHATS_WEB") or os.path.join(HERE, "..")      # another page (an older one, say)
if os.path.exists(HAKO) and os.path.exists(FAKE):
    W = os.path.realpath(tempfile.mkdtemp(prefix="chats-"))
    HOME, PROJ, OTHER = W + "/home", W + "/proj", W + "/other-place"
    for d in (HOME + "/.hako/models/hako-sho", PROJ, OTHER): os.makedirs(d)
    open(HOME + "/.hako/models/hako-sho/hako-sho.mlf2", "w").write("fake")
    open(HOME + "/.hakorc", "w").write("ai_provider=mithraeum\nai_model=hako-sho\nshow_splash=0\nai_auto_approve=0\n")
    now = int(time.time())
    def project(folder, sid, rows, state=True):
        pd = HOME + "/.hako/projects/" + folder.replace("/", "-")
        os.makedirs(pd + "/sessions")
        open(pd + "/trust", "w").write("granted=%d\n" % now)
        open(pd + "/sessions/%s.jsonl" % sid, "w").write("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows))
        if state: open(pd + "/state", "w").write("ai_provider=mithraeum\nai_model=hako-sho\nsession_id=%s\nsession_started=%d\nsession_last_used=%d\nsession_turn_count=1\n" % (sid, now - 600, now - 60))
    project(PROJ, "%08x0001" % (now - 600), [{"ts": now - 5 * 3600, "role": "user", "content": "an earlier question"}, {"ts": now - 5 * 3600 + 20, "role": "assistant", "content": "an earlier answer"}])
    project(OTHER, "%08x0002" % (now - 900), [{"role": "user", "content": "a chat elsewhere"}, {"role": "assistant", "content": "noted elsewhere"}], state=False)
    DP = 18799
    srv = subprocess.Popen([HAKO, "--serve", "--web", WEB, "--port", str(DP), "--dir", PROJ],
                           env=dict(os.environ, HOME=HOME, HAKO_HAKM=FAKE, HAKO_UPDATE_CHECK="0"), stdin=subprocess.DEVNULL,
                           stdout=open(W + "/serve.out", "w"), stderr=subprocess.STDOUT)
    time.sleep(1.5)
    D = "http://127.0.0.1:%d/" % DP
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_context(bypass_csp=True, viewport={"width": 1200, "height": 820}).new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            texts = lambda: pg.eval_on_selector_all('#log .turn.user, #log .turn.model', "els => els.map(e => e.innerText)")
            pg.goto(D); pg.wait_for_timeout(3000)
            t = texts()
            ck(any("an earlier question" in x for x in t) and any("an earlier answer" in x for x in t),
               "[desktop] the chat hako picked back up at its start is on the page: %s" % t)
            n = pg.locator('#log .turn.model').count()
            pg.fill('#input', 'a new line'); pg.keyboard.press('Enter')
            pg.wait_for_function("(n) => document.querySelectorAll('#log .turn.model').length > n", arg=n, timeout=20000)
            pg.wait_for_timeout(800)
            t = texts()
            at = lambda k: next((i for i, x in enumerate(t) if k in x), -1)
            ck(0 <= at("an earlier question") < at("a new line"), "[desktop] a new line goes on after it, in order: %s" % t)
            # five hours after the chat's last line: the time above the new one, and none
            # between two lines said twenty seconds apart (12-06)
            order = pg.eval_on_selector_all('#log > *', "els => els.map(e => e.classList.contains('time') ? 'TIME' : e.innerText.slice(0, 40))")
            ti = [i for i, x in enumerate(order) if x == 'TIME']
            nl = next((i for i, x in enumerate(order) if 'a new line' in x), -1)
            ck(len(ti) == 1 and ti[0] == nl - 1, "[desktop] a line after five quiet hours has the time above it: %s" % order)
            pg.reload(); pg.wait_for_timeout(3000)
            t = texts()
            ck(0 <= at("an earlier question") < at("an earlier answer") < at("a new line") and sum("an earlier question" in x for x in t) == 1,
               "[desktop] after a reload, the earlier rows once, then the new line: %s" % t)
            # a second chat, its reply done, then the first opened from the list, then a reload:
            # the first whole (a page reconnecting replayed only what came after it was opened)
            idle = lambda: pg.wait_for_function("() => !busy", timeout=30000)
            listed = lambda: pg.eval_on_selector_all("#sessions .sess .nm", "els => els.map(e => e.textContent)")
            pg.click('#btn-new'); pg.wait_for_timeout(1200)
            pg.fill('#input', 'a second chat'); pg.keyboard.press('Enter')
            pg.wait_for_timeout(500); idle(); pg.wait_for_timeout(500)
            pg.locator('#sessions .sess', has_text="an earlier question").first.click(); pg.wait_for_timeout(2500)
            t = texts()
            ck(0 <= at("an earlier question") < at("a new line") and at("a second chat") < 0, "[desktop] the first chat opened from the list: %s (list %s)" % (t, listed()))
            pg.reload(); pg.wait_for_timeout(3000)
            t = texts()
            ck(0 <= at("an earlier question") < at("a new line") and at("a second chat") < 0 and sum("an earlier question" in x for x in t) == 1,
               "[desktop] and a reload shows it whole, once: %s" % t)
            # another chat opened while a reply is still coming: that reply's end must not take
            # the page back and clear the chat opened (12-05: the page went blank)
            pg.fill('#input', 'one more'); pg.keyboard.press('Enter')
            pg.wait_for_function("() => busy", timeout=10000)
            pg.locator('#sessions .sess', has_text="a second chat").first.click()
            pg.wait_for_timeout(1000); idle(); pg.wait_for_timeout(2500)
            t = texts()
            ck(at("a second chat") >= 0 and at("an earlier question") < 0, "[desktop] a chat opened while a reply was still coming stays on the page: %s" % t)
            ck(pg.evaluate("() => state.session") == pg.evaluate("() => (sessionList.find((s) => s.title === 'a second chat') || {}).id"), "[desktop] and is the chat open")
            allbtn = pg.locator('#btn-all')
            ck(allbtn.is_visible() and "every folder" in (allbtn.text_content() or ""), "[desktop] the menu offers every folder's chats")
            allbtn.click(); pg.wait_for_timeout(1500)
            labels = pg.eval_on_selector_all('.modal .grouplabel', "els => els.map(e => e.textContent)")
            ck(labels[:2] == ["proj \u00b7 here", "other-place"], "[desktop] every folder, this one first: %s" % labels)
            pg.locator('.modal .sess', has_text="a chat elsewhere").first.click(); pg.wait_for_timeout(3000)
            t = texts()
            ck(any("a chat elsewhere" in x for x in t) and not any("an earlier question" in x for x in t),
               "[desktop] a chat in another folder opens there: %s" % t)
            ck(pg.evaluate("() => state.dir") == OTHER, "[desktop] and hako is in that folder: %r" % pg.evaluate("() => state.dir"))
            pg.reload(); pg.wait_for_timeout(3000)
            ck(any("a chat elsewhere" in x for x in texts()), "[desktop] and a reload there shows it")
            b.close()
    except Exception as e:
        ck(False, "[desktop] the run stopped: " + str(e).split("\n")[0])
    finally:
        srv.kill()
else:
    print("(desktop part skipped: no built ../hako-code/hako)")
ck(not errors, "no page errors: %s" % errors[:3])
print("\n".join(res))
ok = all(r.startswith("ok") for r in res)
print("chats-test: " + ("ok" if ok else "FAIL"))
sys.exit(0 if ok else 1)
