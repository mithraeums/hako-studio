#!/usr/bin/env python3
"""Browser test of the studio page against a real `hako --serve` and the fake
engine from hako-code (no model, no network). Drives the page the way a person
does: a turn, an approval, the tool's output, the folder picker, two uploads of
one name, a desktop and a phone viewport, and no JS errors anywhere.

Needs python3 + `pip install playwright && playwright install chromium`, and a
built ../hako-code/hako. Usage: python3 tools/ui-test.py [path/to/hako]"""
import base64, os, re, sys, time, json, shutil, subprocess, tempfile, urllib.request
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("pip install playwright && playwright install chromium")
R = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HAKO = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else R + "/hako-code/hako"
FAKE = R + "/hako-code/tools/tty/fakehakm.py"
if not os.path.exists(HAKO): sys.exit("missing hako binary: " + HAKO + " (build hako-code first)")
W = tempfile.mkdtemp(prefix="studio-"); HOME = W + "/home"; PROJ = os.path.realpath(W) + "/proj"
os.makedirs(HOME + "/.hako/models/hako-sho"); os.makedirs(PROJ + "/sub")
open(HOME + "/.hako/models/hako-sho/hako-sho.mlf2", "w").write("fake")
open(HOME + "/.hakorc", "w").write("ai_provider=mithraeum\nai_model=hako-sho\nshow_splash=0\nai_auto_approve=0\n")
open(PROJ + "/alpha.txt", "w").write("a\n"); open(PROJ + "/sub/inner.txt", "w").write("i\n")
slug = PROJ.replace("/", "-"); os.makedirs(HOME + "/.hako/projects/" + slug)
open(HOME + "/.hako/projects/" + slug + "/trust", "w").write("granted=%d\n" % int(time.time()))
P = 18795; U = "http://127.0.0.1:%d" % P
srv = subprocess.Popen([HAKO, "--serve", "--web", R + "/hako-studio", "--port", str(P), "--dir", PROJ],
                       env=dict(os.environ, HOME=HOME, HAKO_HAKM=FAKE), stdin=subprocess.DEVNULL,
                       stdout=open(W + "/serve.out", "w"), stderr=subprocess.STDOUT)
time.sleep(1.2)
import atexit; atexit.register(srv.kill)    # a failed run must not leave its server holding the port
res = []
def ck(c, what): res.append(("ok  " if c else "FAIL") + " " + what)
def idle(pg, secs=20):
    end = time.time() + secs
    while time.time() < end:
        for btn in pg.locator('.ask:not(.settled) .row button.primary').all():
            try: btn.click()
            except Exception: pass
        if pg.inner_text('#send').strip() == 'send' and not pg.locator('.ask:not(.settled)').count(): return True
        pg.wait_for_timeout(200)
    return False
st = json.load(urllib.request.urlopen(U + "/api/state"))
ck(all(k in st for k in ("version", "dir", "provider")), f"/api/state has version/dir/provider ({st.get('version')}, {st.get('provider')})")
# Apple's floor is a 44 pt target: a tap anywhere in 44 x 44 around a control's middle
# lands on it (elementFromPoint 21 px up, down, left and right of its center)
TAPS44 = """(sel) => {
    const bad = [];
    for (const el of document.querySelectorAll(sel)) {
        const r = el.getBoundingClientRect();
        if (!r.width || !el.offsetParent && el.id !== 'tobottom') continue;
        const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
        for (const [dx, dy] of [[0, -21], [0, 21], [-21, 0], [21, 0]]) {
            const x = Math.min(Math.max(cx + dx, 0), innerWidth - 1), y = Math.min(Math.max(cy + dy, 0), innerHeight - 1);
            const hit = document.elementFromPoint(x, y);
            if (!hit || !el.contains(hit)) { bad.push((el.id || el.className || el.innerText.trim()) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); break; }
        }
    }
    return bad;
}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    # a home-screen app on iOS 26 (428x926): the window can claim the whole screen while fixed layers stop a status bar short
    pg = b.new_page(viewport={'width': 428, 'height': 879}, has_touch=True)
    pg.add_init_script("Object.defineProperty(navigator, 'standalone', { get: () => true }); Object.defineProperty(screen, 'height', { get: () => 926 }); Object.defineProperty(window, 'innerHeight', { get: () => 926 });")
    pg.goto(U); pg.wait_for_timeout(1000)
    ck(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--vh')") == '879px'
       and pg.evaluate("document.body.classList.contains('app')"), "home-screen app: the page is as tall as a fixed layer reaches, whatever the window claims")
    ck(pg.evaluate("""[...document.styleSheets].some((s) => [...s.cssRules].some((r) => r.media && r.media.mediaText.includes('display-mode: standalone')
        && [...r.cssRules].some((c) => c.selectorText === 'html' && c.style.height === '100vh')))"""), "home-screen app: the root height is 100vh, not 100% or dvh")
    ck('#probe' not in pg.content(), "the viewport probe is gone")
    ck(pg.evaluate("document.querySelector('header').getBoundingClientRect().top") >= 26, "home-screen app: the header clears the blur under the status bar")
    pg.close()
    # 12-22, the user's phone: a code session's chat ran past from its first line each time the app
    # loaded it, a screen at a time as the past came down the line. It is drawn out of sight and shown
    # once it is all in, on its last line; one quiet line says it is on its way
    pg = b.new_page(viewport={'width': 390, 'height': 700}, has_touch=True)
    pg.goto(U); pg.wait_for_timeout(1200)
    past = pg.evaluate("""async () => {
        const wait = (ms) => new Promise((r) => setTimeout(r, ms)), ev = (o) => esIncoming({ data: JSON.stringify(o) }), seen = () => document.querySelectorAll('#log .turn').length;
        es.close(); REMOTE_ID = '0'.repeat(32); log.textContent = ''; esOpen(); await wait(30);
        ev({ type: 'replay', n: 41 }); const out = [];
        for (let i = 0; i < 20; i++) { ev({ type: 'message', role: 'user', text: 'line ' + i }); ev({ type: 'message', role: 'ai', text: 'answer ' + i }); if (i % 7 === 3) { await wait(220); out.push(seen()); } }
        await wait(500);
        const w = document.querySelector('#log .thinking'), wr = w && w.getBoundingClientRect();
        out.push(w ? w.childNodes[1].data.trim() : 'no word', !!w && wr.top > 200 && wr.top < 500, getComputedStyle(w || document.body).opacity);
        ev({ type: 'done', turn: 20 });
        const l = document.getElementById('log'); out.push(seen(), l.scrollHeight - l.scrollTop - l.clientHeight < 3 && l.scrollHeight > l.clientHeight, !!document.querySelector('#log .thinking'));
        return out; }""")
    ck(past[:3] == [0, 0, 0] and past[6] == 40, f"a code session's past shows once it is all in, not a screen at a time (rows seen on the way {past[:3]}, then {past[6]})")
    ck(past[3] == 'catching up' and past[4] and past[5] == '1', f"meanwhile one quiet line in the middle says so ({past[3:6]})")
    ck(past[7] and not past[8], "then the chat is at its last line, and that word is gone")
    # a session that cannot be reached: a chat kept on the phone stays to read, with no error over it,
    # and is tried again once there is a network; with nothing to show, the error says why
    gone = pg.evaluate("""async () => {
        const wait = (ms) => new Promise((r) => setTimeout(r, ms)), id = REMOTE_ID, real = showSession, out = [];
        const none = (e) => { const ready = Promise.reject(e); ready.catch(() => {}); carriers.set(id, { id, ready, last: {}, att: { asks: new Set() }, up: () => false, keep() {}, close() {} }); watchRemote(id); };
        let asked = ''; window.showSession = (x) => { asked = x; };
        none(new TypeError('Load failed')); await wait(60);
        out.push(document.querySelectorAll('.modal').length, $('meta').textContent, document.querySelectorAll('#log .turn').length);
        window.dispatchEvent(new Event('online')); await wait(30); out.push(asked === id);
        log.textContent = ''; waiting(); none(new Error('that computer is not answering. is :remote on?')); await wait(60);
        out.push(document.querySelectorAll('.modal').length, !!document.querySelector('#log .thinking'));
        window.showSession = real; return out; }""")
    ck(gone[:4] == [0, 'offline', 40, True], f"with no network the chat stays to read, says offline, and connects when there is one ({gone[:4]})")
    ck(gone[4:] == [1, False], f"with no chat to show, the reason is said and nothing goes on waiting ({gone[4:]})")
    pg.close()
    # 2026-11-17, a day on the phone: a reply's markdown went in after add() scrolled, so once
    # the chat overflowed it stopped following, and a reconnect rebuilt it at its top.
    # The page's own event handler, fed a chat: no engine, nothing timed.
    pg = b.new_page(viewport={'width': 390, 'height': 844}, has_touch=True); pg.goto(U); pg.wait_for_timeout(1000)
    feed = """(n) => { for (let i = 0; i < n; i++) {
        esMessage({ data: JSON.stringify({ type: 'message', role: 'user', text: 'question ' + i }) });
        esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', text: 'Okay, here is the list:\\n\\n* `a`\\n* `b`\\n* `c`\\n\\nWhat next?' }) });
        esMessage({ data: JSON.stringify({ type: 'done' }) }); } }"""
    gap = lambda: pg.evaluate("$('log').scrollHeight - $('log').scrollTop - $('log').clientHeight")
    pg.evaluate(feed, 10); pg.wait_for_timeout(100)
    tall = pg.evaluate("[$('log').scrollHeight, $('log').clientHeight]")
    ck(tall[0] > tall[1] + 300 and gap() < 40, "a long chat follows each reply to its end (%d px from the bottom, %d tall in %d)" % (gap(), *tall))
    pg.evaluate("$('log').scrollTop = 100"); pg.wait_for_timeout(100)
    pg.evaluate(feed, 1); pg.wait_for_timeout(100)
    ck(pg.evaluate("$('log').scrollTop") < 400, "scrolled up to read, a new reply leaves the reader where they are")
    # 12-04, the hako app: scrolled up once (to read a reply as it came), the chat never
    # followed again, so every turn after it was a scroll down by hand
    pg.evaluate("$('log').scrollTop = 100"); pg.wait_for_timeout(100)
    pg.route('**/api/prompt', lambda r: r.fulfill(status=200, content_type='application/json', body='{"ok":true}'))   # the page's send, not the server's turn
    pg.fill('#input', 'next question'); pg.evaluate("$('input').form.requestSubmit()"); pg.wait_for_timeout(100)
    pg.unroute('**/api/prompt')
    ck(gap() < 40, "a question asked here while scrolled up takes the reader back down (%d px)" % gap())
    pg.evaluate(feed.replace("question ' + i", "more ' + i"), 1); pg.wait_for_timeout(100)
    ck(gap() < 40, "and the turns after it follow again (%d px)" % gap())
    # 12-04, snappy: over the relay the agent's echo of a sent line is a round trip away,
    # and the line waited for it. Drawn at once, faint; the echo confirms it, no second copy
    slow = lambda part, ms: pg.evaluate("""([part, ms]) => { const f = window.__fetch || (window.__fetch = window.fetch);
        window.fetch = (u, o) => String(u).includes(part) ? new Promise((r) => setTimeout(() => r(f(u, o)), ms)) : f(u, o); }""", [part, ms])
    fast = lambda: pg.evaluate("() => { if (window.__fetch) window.fetch = window.__fetch; }")
    pg.route('**/api/prompt', lambda r: r.fulfill(status=200, content_type='application/json', body='{"ok":true}'))
    slow('/api/prompt', 800)
    pg.fill('#input', 'said at once'); pg.evaluate("$('input').form.requestSubmit()"); pg.wait_for_timeout(120)
    sent = pg.evaluate("[...document.querySelectorAll('#log .turn.user')].filter(e => e.textContent.includes('said at once')).map(e => e.className)")
    ck(sent == ['turn user sending'], "a line sent shows at once, faint, before the agent answers (%r)" % sent)
    pg.wait_for_timeout(900); fast(); pg.unroute('**/api/prompt')
    pg.evaluate("esMessage({ data: JSON.stringify({ type: 'message', role: 'user', text: 'said at once' }) })"); pg.wait_for_timeout(100)
    sent = pg.evaluate("[...document.querySelectorAll('#log .turn.user')].filter(e => e.textContent.includes('said at once')).map(e => e.className)")
    ck(sent == ['turn user'], "and its echo confirms it, no second copy (%r)" % sent)
    pg.evaluate("esMessage({ data: JSON.stringify({ type: 'done' }) })")
    # 12-21 ("show them instantly always"): the pickers' lists were fetched behind the page once
    # the session said its provider, so even a page's first open of each draws at once
    slow('/api/models', 1500)
    pg.evaluate("() => { openModels(); }"); pg.wait_for_timeout(150)
    first = pg.evaluate("(document.querySelector('.modal') || {}).textContent || ''")
    ck('loading' not in first and 'hako-sho' in first, "a page's first model picker draws at once: its list came behind the page (%r)" % first[:60])
    pg.wait_for_timeout(1700); fast()
    pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    slow('/api/providers', 1500)
    pg.evaluate("() => { openProviderPicker(); }"); pg.wait_for_timeout(150)
    first = pg.evaluate("(document.querySelector('.modal') || {}).textContent || ''")
    ck('loading' not in first and 'models that run on this machine' in first, "and its first provider picker too (%r)" % first[:60])
    pg.wait_for_timeout(1700); fast()
    pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    # and the files sheet: the folder it opens on came behind the page too
    slow('/api/dirs', 1500)
    pg.evaluate("$('tab-files').click()"); pg.wait_for_timeout(150)
    rows = pg.evaluate("[...document.querySelectorAll('.modal .opt, #flist .row1')].map((e) => e.textContent)")
    ck(any('alpha.txt' in r for r in rows), "a page's first look at its files draws at once (%r)" % rows[:3])
    pg.wait_for_timeout(1700); fast(); pg.evaluate("closeFiles()")
    pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    # the turn so far, as hako's spinner has it: on the thinking line, then one line under the reply
    pg.evaluate("setBusy(true)")
    pg.evaluate("esMessage({ data: JSON.stringify({ type: 'usage', text: '2 calls \\u00b7 \\u2191~15k \\u2193' + '50' }) })")
    use = pg.evaluate("(document.querySelector('#log .thinking .use') || {}).textContent || ''")
    ck('2 calls' in use and '\u2191~15k' in use, "a running turn's calls and tokens show on its thinking line (%r)" % use)
    pg.evaluate("esMessage({ data: JSON.stringify({ type: 'done', use: '2 calls \\u00b7 \\u2191' + '14k \\u2193' + '80 \\u00b7 $0.04' }) })")
    rec = pg.evaluate("[...document.querySelectorAll('#log .receipt')].map(e => e.textContent)")
    ck(rec == ['2 calls \u00b7 \u219114k \u219380 \u00b7 $0.04'], "and the turn's total stays under its reply when it ends (%r)" % rec)
    pg.evaluate("setBusy(true)")
    ck(pg.evaluate("document.querySelectorAll('#log .receipt').length") == 0, "until the next turn starts")
    pg.evaluate("esMessage({ data: JSON.stringify({ type: 'done' }) })")
    # the pickers open on the list they last showed, then refresh: "loading…" was the wait
    pg.evaluate("openModels()"); pg.wait_for_function("document.querySelector('.modal') && !document.querySelector('.modal').textContent.includes('loading')", timeout=10000)
    pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    slow('/api/models', 1500)
    pg.evaluate("() => { openModels(); }"); pg.wait_for_timeout(150)     # not awaited: the look is while it fetches
    mtext = pg.evaluate("(document.querySelector('.modal') || {}).textContent || ''")
    ck('loading' not in mtext and 'hako-sho' in mtext, "the model picker opens on its last list at once (%r)" % mtext[:60])
    pg.wait_for_timeout(1700); fast()
    pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    pg.evaluate("openProviderPicker()"); pg.wait_for_function("document.querySelector('.modal') && !document.querySelector('.modal').textContent.includes('loading')", timeout=10000)
    pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    slow('/api/providers', 1500)
    pg.evaluate("() => { openProviderPicker(); }"); pg.wait_for_timeout(150)
    ptext = pg.evaluate("(document.querySelector('.modal') || {}).textContent || ''")
    ck('loading' not in ptext and 'models that run on this machine' in ptext, "and so does the provider picker (%r)" % ptext[:60])
    pg.wait_for_timeout(1700); fast()
    pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    pg.evaluate("clearLog()"); pg.evaluate(feed, 11); pg.wait_for_timeout(100)
    ck(gap() < 40, "a reconnect (the chat cleared and replayed) rebuilds it at its end, not its top (%d px)" % gap())
    # 11-23: the plan's usage as a ring (Claude's): the fullest window leads, a tap lists them all
    ck(pg.locator('#usage').is_hidden(), "usage: no ring before the provider says anything")
    now = int(time.time())
    st = lambda L, t='limits': pg.evaluate("([L, t]) => esMessage({ data: JSON.stringify({ type: t, limits: L }) })", [L, t])
    st({"main": 0, "note": "", "at": now, "windows": [{"name": "5h", "pct": 31, "reset": now + 7200}, {"name": "week", "pct": 5, "reset": now + 400000}]}, 'state')
    pg.wait_for_timeout(100)
    ck(pg.locator('#usage').is_visible() and pg.inner_text('#usage .n') == "31" and "5h" in pg.get_attribute('#usage', 'title'),
       "usage: the ring shows the 5 hours while the week is low")
    st({"main": 1, "note": "", "at": now, "windows": [{"name": "5h", "pct": 12, "reset": now + 7200}, {"name": "week", "pct": 93, "reset": now + 40000}]})
    pg.wait_for_timeout(100)
    ck(pg.inner_text('#usage .n') == "93" and "warn" in pg.get_attribute('#usage', 'class'), "usage: a week nearly gone leads, in the warning color")
    pg.click('#usage'); pg.wait_for_timeout(150)
    rows = pg.locator('.modal .lim .nm').all_inner_texts()
    ck(rows == ["this week", "5 hours"] and "11h" in pg.inner_text('.modal .lim'), f"usage: a tap lists every window, the headline first, with its reset ({rows})")
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    st({"main": 0, "note": "", "at": now, "windows": [{"name": "5h", "pct": 70, "reset": now - 5}, {"name": "week", "pct": 40, "reset": now + 40000}]})
    pg.wait_for_timeout(100)
    ck(pg.inner_text('#usage .n') == "40", "usage: a window past its reset gives way to the next fullest")
    # 12-30, the user: OpenAI's meter runs down, 100% to nothing. pct stays what is used, so the color and the order do too
    st({"main": 0, "note": "", "at": now, "windows": [{"name": "week", "pct": 93, "reset": now + 40000, "left": 1}, {"name": "5h", "pct": 22, "reset": now + 7200, "left": 1}]})
    pg.wait_for_timeout(100)
    down = [pg.inner_text('#usage .n'), pg.get_attribute('#usage', 'title').split(',')[0], "warn" in pg.get_attribute('#usage', 'class')]
    pg.click('#usage'); pg.wait_for_timeout(150)
    down += [pg.locator('.modal .lim .pc b').all_inner_texts(), pg.evaluate("[...document.querySelectorAll('.modal .lim .bar i')].map((i) => i.style.width)")]
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    ck(down == ["7", "week: 7% left", True, ["7% left", "78% left"], ["7%", "78%"]], f"usage: a window that counts down shows what is left, and warns when little is ({down})")
    st({"main": -1, "note": "$4.21 left", "at": now, "windows": []})
    pg.wait_for_timeout(100)
    ck(pg.inner_text('#usage') == "$4.21 left", "usage: a prepaid key shows its balance")
    st(None); pg.wait_for_timeout(100)
    ck(pg.locator('#usage').is_hidden(), "usage: another sign-in with nothing to say clears the ring")
    # 11-18: mid-turn the button only stopped, so nothing could be said until the turn
    # ended, and :mode auto waited behind the approvals it was for. Posts recorded, not sent.
    pg.evaluate("""window.__posts = []; window.fetch = (p, o) => { if (o && o.method === "POST") __posts.push([p, o.body]); return Promise.resolve(new Response('{"ok":true}')); };
        caps.add('stop'); setBusy(true);""")
    pg.fill('#input', 'and then the tests')
    ck(pg.inner_text('#send').strip() == 'queue', "mid-turn, something typed makes the button queue, not stop (%r)" % pg.inner_text('#send'))
    pg.press('#input', 'Enter'); pg.wait_for_timeout(100)
    ck(pg.is_visible('#queued') and 'and then the tests' in pg.inner_text('#queued') and not pg.input_value('#input')
       and not pg.evaluate("__posts.length"), "Enter queues it on the page and sends nothing yet")
    # its × was read as a multiplication sign (12-21)
    ck(pg.get_attribute('#queued .rm', 'aria-label') == 'remove from the queue', "the queued line's × says what it does to VoiceOver")
    ck(pg.inner_text('#send').strip() == 'stop', "the field empty again, the button stops")
    pg.fill('#input', ':mode auto'); pg.press('#input', 'Enter'); pg.wait_for_timeout(100)
    ck(pg.evaluate("JSON.stringify(__posts)") == '[["/api/slash",":mode auto"]]', "a command mid-turn goes now (%s)" % pg.evaluate("JSON.stringify(__posts)"))
    pg.evaluate("__posts.length = 0; esMessage({ data: JSON.stringify({ type: 'done' }) })"); pg.wait_for_timeout(100)
    ck(pg.evaluate("JSON.stringify(__posts)") == '[["/api/prompt","and then the tests"]]' and not pg.is_visible('#queued'),
       "the turn's done sends what was queued (%s)" % pg.evaluate("JSON.stringify(__posts)"))
    pg.evaluate("__posts.length = 0; caps.add('steer'); setBusy(true)"); pg.fill('#input', 'use tabs'); pg.press('#input', 'Enter')
    if pg.locator('#queued .go').count(): pg.click('#queued .go')
    pg.wait_for_timeout(100)
    ck(pg.evaluate("JSON.stringify(__posts)") == '[["/api/steer","use tabs"]]' and not pg.is_visible('#queued'),
       "send now goes into the running turn when hako steers (%s)" % pg.evaluate("JSON.stringify(__posts)"))
    pg.evaluate("__posts.length = 0; esMessage({ data: JSON.stringify({ type: 'done' }) })"); pg.wait_for_timeout(100)
    ck(pg.evaluate("__posts.length") == 0, "and its done sends nothing more")
    pg.evaluate("__posts.length = 0; caps.delete('steer'); setBusy(true)"); pg.fill('#input', 'stop and do this'); pg.press('#input', 'Enter')
    if pg.locator('#queued .go').count(): pg.click('#queued .go')
    pg.wait_for_timeout(100)
    ck(pg.evaluate("JSON.stringify(__posts)") == '[["/api/stop",""]]', "without steer, send now stops the turn (%s)" % pg.evaluate("JSON.stringify(__posts)"))
    pg.evaluate("__posts.length = 0; esMessage({ data: JSON.stringify({ type: 'done' }) })"); pg.wait_for_timeout(100)
    ck(pg.evaluate("JSON.stringify(__posts)") == '[["/api/prompt","stop and do this"]]', "and its done sends it")
    # 11-18: a turn's tool calls fold into one row, so the reply reads as the main thing
    pg.evaluate(r'''clearLog(); const f = (o) => esMessage({ data: JSON.stringify(o) });
        f({ type: 'message', role: 'user', text: 'look around' });
        f({ type: 'tool_start', display: 'list_dir .' }); f({ type: 'tool_end', display: '3 entries' }); f({ type: 'tool_result', text: 'a\nb' });
        f({ type: 'tool_start', display: 'read_file a' }); f({ type: 'tool_end', display: 'error: no such file' });
        f({ type: 'message', role: 'ai', by: 'sho', text: 'Here:\n\n```sh\nls -la\n```' }); f({ type: 'done' });''')
    head = pg.inner_text('#log > .work .whead') if pg.locator('#log > .work').count() else ''
    ck(pg.locator('#log > .work').count() == 1 and not pg.locator('#log > .tool').count()
       and 'worked' in head and '2 steps' in head and '1 failed' in head, "a turn's tool calls fold into one row (%r)" % head)
    ck(not pg.is_visible('#log > .work .wbody'), "folded until asked")
    if pg.locator('#log > .work .whead').count(): pg.click('#log > .work .whead')
    pg.wait_for_timeout(100)
    ck(pg.locator('#log > .work .wbody > .tool').count() == 5 and pg.is_visible('#log > .work .wbody'), "and opens to show each step")
    ck(pg.evaluate("[...$('log').children].map((e) => e.className.split(' ')[0]).join(',')") == 'turn,work,turn',
       "the reply follows the work, in order (%s)" % pg.evaluate("[...$('log').children].map((e) => e.className).join(' | ')"))
    ck(pg.locator('.model .codebox > .copy').count() == 1, "a code block in a reply has a copy button")
    ck('sho' in pg.inner_text('.model .who').lower() and pg.locator('.model .who .av').count() == 1, "a reply is marked with the hako that gave it")
    # 12-13, the user: "distinguish everything a lot better" in code. A reply its tool step
    # broke was two replies, a name and buttons on each; the step a grey line like the text
    one = pg.evaluate(r'''(async () => {
        clearLog(); const f = (o) => esMessage({ data: JSON.stringify(o) }), got = [];
        Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async (t) => { got.push(t); } } });
        f({ type: 'message', role: 'user', text: 'look around' });
        f({ type: 'message', role: 'ai', text: 'Let me look:' });
        f({ type: 'tool_start', display: 'list_dir .' }); f({ type: 'tool_end', display: '3 entries' });
        f({ type: 'message', role: 'ai', text: 'Found it.' }); f({ type: 'done' });
        await new Promise((r) => setTimeout(r, 150));
        const m = [...log.querySelectorAll('.turn.model')], shown = (e) => !!(e && e.offsetParent);
        const rc = m[1] && m[1].querySelector('.sayrow .copyr'); if (rc) rc.click();
        await new Promise((r) => setTimeout(r, 30)); delete navigator.clipboard;
        const h = log.querySelector('.work .whead'), cs = h && getComputedStyle(h);
        return [m.length, shown(m[0].querySelector('.who')), shown(m[1].querySelector('.who')),
                shown(m[0].querySelector('.sayrow')), shown(m[1].querySelector('.sayrow')), got,
                !!cs && parseFloat(cs.borderTopWidth) >= 1 && h.getBoundingClientRect().width < log.clientWidth * .8]; })()''')
    ck(one[:5] == [2, False, False, False, True], f"a reply its tool step breaks reads as one: no name between, its buttons once at the end {one[:5]}")
    who = pg.evaluate("""() => { const v = () => !!document.querySelector('#log .turn.model .who').offsetParent, a = v(); document.body.classList.add('many'); const b = v(); document.body.classList.remove('many'); return [a, b]; }""")
    ck(who == [False, True], f"[phone] who answers is said when more than one hako is here, and only then {who}")
    ck(one[5] == ["Let me look:\n\nFound it."], f"and copy takes the whole reply, both pieces {one[5]}")
    ck(one[6], "the tool step is a card of its own, not a grey line across the chat")
    pg.evaluate("esMessage({ data: JSON.stringify({ type: 'message', role: 'user', by: 'koi', to: 'sho', text: 'q' }) })")
    ck(pg.locator('.user.peer').count() == 1 and 'koi' in pg.inner_text('.user.peer .who').lower() and pg.inner_text('#send').strip() == 'send',
       "a line asked at another hako's pane shows as theirs, and starts no turn here")
    pg.evaluate("esMessage({ data: JSON.stringify({ type: 'message', role: 'user', text: ':say lunch?' }) }); esMessage({ data: JSON.stringify({ type: 'message', role: 'chat', by: 'koi', text: 'lunch?' }) })")
    ck(pg.locator('.turn.chat').count() == 1 and 'koi' in pg.inner_text('.turn.chat .who').lower() and ':say' not in pg.inner_text('#log'),
       "a :say line shows once, as a line between people, not as the command")
    was = pg.viewport_size; pg.set_viewport_size({'width': 1000, 'height': 700})      # how many pages is a desk's business (12-22)
    pg.evaluate("agentsNow = { me: 'sho', route: '', agents: [{ name: 'sho', me: true, state: 'busy' }, { name: 'koi' }] }; state.watching = 3; renderPresence()")
    ck(pg.locator('#presence .av').count() == 2 and pg.locator('#presence .av.busy').count() == 1 and '3 open' in pg.inner_text('#presence'),
       "the header shows who is on the chat, who is working, and how many pages are open")
    pg.set_viewport_size(was)
    pg.evaluate("""() => { agentsNow = { me: 'sho', route: '', agents: [{ name: 'sho', me: true, provider: 'mithraeum', model: 'hako-sho' },
        { name: 'claude', provider: 'nous', model: 'anthropic/claude-haiku-5.5' }, { name: 'gpt', provider: 'chatgpt', model: 'gpt-6-luna' },
        { name: 'key', provider: 'openai-api', model: 'gpt-6-luna' }, { name: 'x', provider: 'somewhere', model: 'claude-haiku-5-5' }] };
        for (const by of ['sho', 'claude', 'gpt', 'key', 'x', 'nobody']) esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', by, text: 'hi' }) }) }""")
    marks = pg.evaluate("[...document.querySelectorAll('#log .model .who .av')].slice(-6).map((v) => v.dataset.mark || '')")
    ck(marks == ['hako', 'nous', 'openai', 'openai', '', ''],
       "each reply wears its provider's mark: Claude through Nous shows Nous, a ChatGPT sign-in and an OpenAI key OpenAI (%r)" % marks)
    ck(pg.evaluate("[...document.querySelectorAll('#log .model .who .av svg')].every((s) => getComputedStyle(s).fill !== 'none')")
       and pg.locator('#log .model .who .av:not(.logo) b').count() >= 1,
       "the mark is drawn in the theme's color, an unknown model keeps its initial")
    pg.evaluate("settings.backdrop = 'stars'; paintBackdrop()")
    ck(pg.evaluate("$('backdrop').dataset.bg") == 'stars' and pg.evaluate("document.body.classList.contains('grain')"), "a background is drawn, grain on by default")
    pg.evaluate("settings.grain = false; settings.backdrop = 'image'; paintBackdrop()")
    ck(pg.evaluate("$('backdrop').dataset.bg") == '' and not pg.evaluate("document.body.classList.contains('grain')"), "an image never picked falls back to plain, and grain turns off")
    pg.evaluate("settings.grain = true; settings.backdrop = 'none'; saveSettings()")
    # 11-19: a call that asked first stays one row once answered (a real turn split it in two, the box between)
    pg.evaluate(r'''window.__posts = []; window.fetch = (p, o) => Promise.resolve(new Response('{"ok":true}'));
        const f = (o) => esMessage({ data: JSON.stringify(o) }); clearLog(); setBusy(true);
        f({ type: 'message', role: 'user', text: 'read it' });
        f({ type: 'tool_start', display: 'read_file main.c' });
        f({ type: 'tool_request', id: 7, name: 'read_file', subject: 'main.c', kind: 'read' });''')
    ck(pg.is_visible('#log > .ask .row button.primary'), "the open approval shows in the chat")
    pg.click('#log > .ask .row button.primary'); pg.wait_for_timeout(50)
    pg.evaluate(r'''const f = (o) => esMessage({ data: JSON.stringify(o) });
        f({ type: 'tool_end', display: '12 lines' }); f({ type: 'tool_result', text: 'int main' });
        f({ type: 'message', role: 'ai', text: 'It prints primes.' }); f({ type: 'done' });''')
    head = pg.inner_text('#log > .work .whead') if pg.locator('#log > .work').count() else ''
    ck(pg.locator('#log > .work').count() == 1 and not pg.locator('#log > .ask').count()
       and pg.locator('#log > .work .wbody .ask.settled').count() == 1 and '1 step' in head,
       "an answered approval folds into its turn's one row (%d rows, %r)" % (pg.locator('#log > .work').count(), head))
    pg.evaluate(r'''esMessage({ data: JSON.stringify({ type: 'tool_request', id: 9, name: 'mcp__demo__send', subject: '{"to": "a list"}', kind: 'tool' }) });''')
    card = pg.inner_text('#log > .ask')
    ck('{"to": "a list"}' in card and 'always run this tool' in card, "an MCP server's tool shows what it is given, and always means that tool (%r)" % card)
    pg.click('#log > .ask .row button.primary'); pg.wait_for_timeout(50)
    # 12-23: a stop ends the question too (hako 0.4.10), with no decision sent for it: the card stood on, its buttons doing nothing
    left = pg.evaluate(r'''(() => { const f = (o) => esMessage({ data: JSON.stringify(o) }), out = [];
        for (const end of [{ type: 'done' }, { type: 'error', text: 'no line' }]) {
            clearLog(); setBusy(true); f({ type: 'message', role: 'user', text: 'read it' }); f({ type: 'tool_start', display: 'read_file main.c' });
            f({ type: 'tool_request', id: 11, name: 'read_file', subject: 'main.c', kind: 'read' }); f({ type: 'choice_request', id: 12, question: 'which one', options: ['a', 'b'] });
            const was = log.querySelectorAll('.ask:not(.settled)').length; f(end);
            out.push(was, log.querySelectorAll('.ask:not(.settled)').length, [...log.querySelectorAll('.ask button')].filter((b) => b.offsetParent).length);
        } return out; })()''')
    ck(left == [2, 0, 0, 2, 0, 0], f"a turn that is over leaves no question standing, an approval or a choice ({left})")
    # and a line of text it asked for: the box stood on, on every other page once one had answered, and a second came over it when the state was read again
    text = pg.evaluate(r'''(() => { const f = (o) => esMessage({ data: JSON.stringify(o) }), was = replaying, m = { type: 'input_request', prompt: 'paste API key', hidden: 1 };
        const up = () => [document.querySelectorAll('.modal input').length, document.querySelectorAll('#pending').length], out = [];
        replaying = false; clearLog(); setBusy(true); f(m); document.querySelector('.modal input').value = 'half'; askInput(m); out.push(...up(), document.querySelector('.modal input').value);
        replaying = true; f({ type: 'done' }); out.push(...up()); replaying = false; f({ type: 'done' }); out.push(...up()); replaying = was; document.querySelectorAll('.scrim').forEach((x) => x.remove()); return out; })()''')
    ck(text == [1, 1, 'half', 1, 1, 0, 0], f"nor its box for a line of text: one box, kept while the past is drawn, gone with its turn ({text})")
    # 12-21 (the user's phone): back on a page left mid-turn, "thinking 12s" ran on over a turn that
    # was over, went, and the reply came. It says it is catching up, and holds until the replay is in
    pg.evaluate(r'''(() => { clearLog(); setBusy(false); REMOTE_ID = 'away-test';
        const f = (o) => esMessage({ data: JSON.stringify(o) }); f({ type: 'message', role: 'user', text: 'a long one' });
        window.__hide = (h) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h }); document.dispatchEvent(new Event('visibilitychange')); };
        __hide(true); })()''')
    pg.wait_for_timeout(2300)
    line = "(() => { const e = document.querySelector('#log .thinking'); return e ? e.innerText.replace(/\\s+/g, ' ').trim().replace(/^\\S+ /, '') : ''; })()"
    pg.evaluate("__hide(false)"); back = pg.evaluate(line)
    pg.evaluate(r'''(() => { const seen = window.__seen = []; esOpen();
        const look = () => { const l = document.getElementById('log'); seen.push([l.querySelector('.thinking') ? l.querySelector('.thinking').innerText.replace(/\s+/g, ' ') : '', /all of it/.test(l.innerText)]);
            if (seen.length < 60) requestAnimationFrame(look); }; look();
        const f = (o) => esIncoming({ data: JSON.stringify(o) });
        setTimeout(() => { f({ type: 'message', role: 'user', text: 'a long one' }); f({ type: 'message', role: 'ai', text: 'all of it' }); f({ type: 'done' }); }, 120); })()''')
    pg.wait_for_timeout(1400)
    seen = pg.evaluate("__seen")
    gap = [x for x in seen if not x[0] and not x[1]]; stale = [x for x in seen if 'thinking' in x[0]]
    ck(back == 'catching up' and not stale and not gap and seen[-1] == ['', True],
       f"back on a page left mid-turn it says it is catching up until the reply is there, never thinking, no gap ({back!r}, {len(stale)} frames thinking, {len(gap)} with neither)")
    # 12-22: an older hako's finished message was cut at 4 KB and took the place of the whole text streamed before it
    whole = pg.evaluate(r'''(() => { const f = (o) => esMessage({ data: JSON.stringify(o) }), all = Array.from({ length: 120 }, (x, i) => 'Paragraph ' + i + ' has words enough to fill a line of a reply.').join('\n\n');
        clearLog(); setBusy(false); f({ type: 'message', role: 'user', text: 'long' });
        for (let i = 0; i < all.length; i += 700) f({ type: 'delta', text: all.slice(i, i + 700) });
        f({ type: 'message', role: 'ai', text: all.slice(0, 3900) }); f({ type: 'done' });
        const n = (document.querySelector('#log .turn.model').innerText.match(/Paragraph/g) || []).length;
        f({ type: 'message', role: 'user', text: 'other' }); f({ type: 'delta', text: 'x'.repeat(6000) }); f({ type: 'message', role: 'ai', text: 'Another reply. ' + 'y'.repeat(3000) }); f({ type: 'done' });
        const last = [...document.querySelectorAll('#log .turn.model')].pop().innerText;
        return [n, /Another reply/.test(last)]; })()''')
    ck(whole == [120, True], f"a long reply keeps all it streamed when an older hako's finished copy is cut, and only then ({whole})")
    pg.evaluate("REMOTE_ID = ''")
    # 12-22: the stream's first word on a reopen. "resumed": the chat on screen stays and what came
    # meanwhile is added; "replay", or no word (an older hako): drawn over, shown when all of it is in
    picked = pg.evaluate(r'''(async () => { const f = (o) => esIncoming({ data: JSON.stringify(o) }), wait = (ms) => new Promise((r) => setTimeout(r, ms));
        const shown = () => document.getElementById('log');
        const words = () => ['first', 'second', 'third', 'fourth'].filter((w) => shown().innerText.includes(w)).join(' ');
        const say = (t) => { f({ type: 'message', role: 'ai', text: t }); f({ type: 'done' }); }, ask = () => f({ type: 'message', role: 'user', text: 'q' });
        clearLog(); setBusy(false); ask(); say('first'); await wait(200);
        const node = shown().querySelector('.turn'), out = [], look = (n) => out.push(n.isConnected + ' ' + words());
        esOpen(); f({ type: 'resumed', n: 2 }); say('second'); await wait(300); look(node);
        esOpen(); await wait(1900); f({ type: 'resumed', n: 0 }); await wait(3300); look(node);      /* its first word late: still the same chat */
        esOpen(); f({ type: 'replay', n: 3 }); ask(); await wait(500); look(node);      /* a slow line: two more on their way */
        say('third'); await wait(400); look(node);
        const n2 = shown().querySelector('.turn');
        esOpen(); ask(); say('fourth'); await wait(400); look(n2);
        return out.join(' / '); })()''')
    ck(picked == 'true first second / true first second / true first second / false third / false fourth',
       f"a reopened stream that picks up adds to the chat; one that replays shows once all of it is in ({picked})")
    pg.evaluate(r'''(() => { clearLog(); setBusy(false); esMessage({ data: JSON.stringify({ type: 'message', role: 'system', text: '\u25aa worked for 41s \u00b7 6 calls' }) }); })()''')
    ck(pg.inner_text('#log .turn.system').strip().startswith('worked for 41s'), "an older hako's black square before \"worked for\" (an emoji on iOS) is left out (%r)" % pg.inner_text('#log .turn.system'))
    # 12-21: an edit's diff came with its question and was never drawn, and one that ran
    # unasked (auto mode) came as "wrote" alone: the page shows what changes, as hako's terminal does
    pg.evaluate(r'''const f = (o) => esMessage({ data: JSON.stringify(o) }); clearLog(); setBusy(true);
        f({ type: 'message', role: 'user', text: 'fix it' }); f({ type: 'tool_start', display: 'edit_file a.c' });
        f({ type: 'tool_request', id: 8, name: 'edit_file', subject: 'a.c', kind: 'write',
            diff: '      ... 2 unchanged lines above\n    - int x = 1;\n    + int x = 2;\n' });''')
    dq = pg.evaluate("""(() => { const d = document.querySelector('#log > .ask .diff'), row = document.querySelector('#log > .ask .row');
        if (!d) return 'no diff';
        const c = (k) => { const e = d.querySelector('.' + k); return e ? e.textContent + '|' + getComputedStyle(e).color : '-'; };
        return [c('same'), c('del'), c('add'), !!(d.compareDocumentPosition(row) & Node.DOCUMENT_POSITION_FOLLOWING)].join(' / '); })()""")
    cols = [part.split('|')[-1] for part in dq.split(' / ')[:3]]
    ck(dq.lstrip().startswith('... 2 unchanged lines above|') and '- int x = 1;|' in dq and '+ int x = 2;|' in dq and dq.endswith('true')
       and len(set(cols)) == 3, f"an edit's approval shows its diff above the buttons, each kind of line its own color ({dq})")
    pg.click('#log > .ask .row button.primary'); pg.wait_for_timeout(50)
    pg.evaluate(r'''const f = (o) => esMessage({ data: JSON.stringify(o) });
        f({ type: 'tool_end', display: 'wrote a.c' });
        f({ type: 'tool_start', display: 'write_file b.txt' });
        f({ type: 'tool_end', display: 'wrote 3 bytes to b.txt (new file, 1 lines)', diff: '    + hi\n' });
        f({ type: 'message', role: 'ai', text: 'Done.' }); f({ type: 'done' });''')
    wd = pg.evaluate("""(() => [...document.querySelectorAll('#log > .work .wbody > .tool.result.diff')]
        .map((d) => [...d.children].map((e) => e.className + ':' + e.textContent).join(',')))()""")
    ck(wd == ['add:+ hi'], f"an edit that ran unasked shows its diff under its result, once, in its turn's row ({wd})")
    pg.close()
    # 12-22 (the user): pictures and sound in a reply, enlarged and saved. A file of the project
    # comes through hako, by its bytes; one on the web is not asked for until it is tapped
    import base64, struct, zlib
    def png(w, h):
        raw = b"".join(b"\0" + b"".join(bytes([(x * 255) // w, (y * 255) // h, 90]) for x in range(w)) for y in range(h))
        ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
        return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b"")
    open(PROJ + "/chart one.png", "wb").write(png(240, 150)); open(PROJ + "/notes.png", "w").write("KEY=FAKE\n")
    open(PROJ + "/beep.wav", "wb").write(b"RIFF" + struct.pack("<I", 36 + 4000) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 8000, 1, 8) + b"data" + struct.pack("<I", 4000) + b"\x80" * 4000)
    pg = b.new_page(viewport={'width': 390, 'height': 844}, has_touch=True)
    asked = []; pg.on('request', lambda r: asked.append(r.url))
    pg.route('**://pics.example/**', lambda r: r.fulfill(body=png(60, 40), content_type='image/png'))
    pg.goto(U); pg.wait_for_timeout(1200)
    say = lambda t, kind='message': pg.evaluate("([k, t]) => esMessage({ data: JSON.stringify(k === 'delta' ? { type: 'delta', text: t } : { type: 'message', role: 'ai', text: t }) })", [kind, t])
    pg.evaluate("clearLog(); esMessage({ data: JSON.stringify({ type: 'message', role: 'user', text: 'draw it' }) })")
    say("Here: ![live](chart%20one.png) and", 'delta'); pg.wait_for_timeout(400)
    ck(not [u for u in asked if '/api/media' in u] and '\u25a3 live' in pg.inner_text('#log'), "a reply still being written names its picture and does not load it at each word")
    say("Here you go.\n\n![the chart](chart%20one.png)\n\n![beep](./beep.wav)\n\n![notes](notes.png)\n\n![a cat](https://pics.example/cat.png?q=what-you-said)\n\n"
        "![dot](data:image/png;base64," + base64.b64encode(png(9, 9)).decode() + ")\n\n<img src=x onerror=alert(1)>")
    pg.evaluate("esMessage({ data: JSON.stringify({ type: 'done' }) })"); pg.wait_for_timeout(900)
    got = pg.evaluate("""(() => { const q = (x) => document.querySelector('#log .turn.model ' + x);
        return { chart: q('.media.img img[alt="the chart"]') ? q('.media.img img[alt="the chart"]').naturalWidth : 0, beep: q('audio') ? q('audio').duration : 0,
            dot: q('img[alt="dot"]') ? q('img[alt="dot"]').naturalWidth : 0, imgs: document.querySelectorAll('#log .turn.model img').length, text: q('').innerText }; })()""".replace("q('')", "document.querySelector('#log .turn.model')"))
    ck(got['chart'] == 240 and 0.4 < got['beep'] < 0.6 and got['dot'] == 9, f"a reply's picture and sound from the project are there to see and play, and one written into the reply ({got['chart']}, {got['beep']}, {got['dot']})")
    ck('notes.png is not a picture' in got['text'] and got['imgs'] == 2 and '<img src=x' in got['text'], "a file that is no picture says so, and a reply's HTML stays text (%d pictures)" % got['imgs'])
    ck('from pics.example, tap to show' in got['text'] and not [u for u in asked if 'pics.example' in u], "a picture on the web is not asked for, only named with its site")
    pg.screenshot(path=os.environ.get("SHOTS", W) + "/media-chat.png")
    pg.tap('#log .media.ask'); pg.wait_for_timeout(500)
    ck([u for u in asked if 'pics.example' in u] and pg.evaluate("[...document.querySelectorAll('#log .turn.model img')].some((i) => i.alt === 'a cat' && i.naturalWidth === 60)"), "a tap shows it")
    pg.tap('#log .media.img >> nth=0'); pg.wait_for_timeout(300)
    big = pg.evaluate("(() => { const i = document.querySelector('.viewer img'); return i ? [i.alt, Math.round(i.getBoundingClientRect().width)] : null; })()")
    pg.touchscreen.tap(195, 420); pg.touchscreen.tap(195, 420); pg.wait_for_timeout(200)
    big2 = pg.evaluate("(() => { const i = document.querySelector('.viewer img'); return i ? Math.round(i.getBoundingClientRect().width) : 0; })()")
    pg.screenshot(path=os.environ.get("SHOTS", W) + "/media-viewer.png")
    ink = pg.evaluate("(() => { const c = (e, k) => getComputedStyle(e)[k].match(/[\\d.]+/g).slice(0, 3).reduce((a, x) => a + +x, 0); return c(document.querySelector('.viewer .vbar button'), 'color') - c(document.querySelector('.viewer'), 'backgroundColor'); })()")
    ck(ink > 400, f"the viewer's buttons read on its dark ground ({ink})")
    pg.evaluate("navigator.canShare = () => true; navigator.share = (d) => { window.__shared = d.files[0].name + ' ' + d.files[0].type + ' ' + d.files[0].size; return Promise.resolve(); }; 0")
    pg.tap('.viewer .vbar button:has-text("save")'); pg.wait_for_timeout(200)
    shared = pg.evaluate("window.__shared || ''")
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    ck(big and big[0] == 'the chart' and big2 > big[1] * 2 and not pg.locator('.viewer').count(), f"a tap enlarges a picture, two taps closer, escape closes it ({big}, {big2})")
    ck(shared.startswith('the chart.png image/png '), f"save hands the picture itself to the phone's share sheet ({shared})")
    # 12-29: "save" on a PDF said "could not read": only pictures and words had a way out of the folder.
    # And in a folder hako was never let into, each file "had no look inside", with no word of why
    pdf = b'%PDF-1.7\n\x00\xff\xfe' + bytes(range(256)) * 40
    open(PROJ + "/sub/report.pdf", "wb").write(pdf); open(PROJ + "/sub/letter.md", "w").write("dear Mina\n")
    def opened(name):
        pg.evaluate("(n) => { openFile(state.dir + '/sub/' + n, { name: n, bytes: 9, mtime: 1 }); }", name); pg.wait_for_timeout(500)
        return pg.inner_text('.artv .abody')
    def saved():
        pg.evaluate("window.__shared = ''; window.__bytes = null; navigator.share = async (d) => { window.__bytes = [...new Uint8Array(await d.files[0].arrayBuffer())]; window.__shared = d.files[0].name + ' ' + d.files[0].type; }; 0")
        pg.tap('.artv .abar [aria-label^="save "]'); pg.wait_for_timeout(500)
        return pg.evaluate("[window.__shared, window.__bytes]")
    note = opened("letter.md"); name, got = saved()
    ck('dear Mina' in note and name.startswith('letter.md ') and bytes(got or []) == b'dear Mina\n', f"a letter is saved as it is ({name!r})")
    if pg.evaluate("fetch('/api/state').then((r) => r.json()).then((j) => 'trusted' in j)"):
        note = opened("report.pdf"); name, got = saved()
        ck(name == 'report.pdf application/pdf' and bytes(got or []) == pdf, f"a PDF is saved whole, by its name ({name!r}, {len(got or [])} of {len(pdf)} bytes)")
        pg.evaluate("post('/api/slash', ':trust revoke')"); pg.wait_for_timeout(700)
        note = opened("letter.md")
        ck('may not open files in this folder' in note and ':trust' in note, f"a folder hako was not let into says so, and what lets it in ({note!r})")
        pg.evaluate("post('/api/slash', ':trust')"); pg.wait_for_timeout(700)
        ck('dear Mina' in opened("letter.md"), "and after :trust the letter opens")
    else: ck(True, "saving a PDF, and a folder not trusted: skipped, this hako is older than both")
    pg.evaluate("closeArt()")
    shutil.rmtree(PROJ + "/sub"); os.makedirs(PROJ + "/sub"); open(PROJ + "/sub/inner.txt", "w").write("i\n")
    # 12-22: one the turn made and the reply only names is shown under it, once; one that is
    # only talked about, there since before the question, is not
    open(PROJ + "/logo.png", "wb").write(png(20, 20)); os.utime(PROJ + "/logo.png", (1.7e9, 1.7e9)); os.makedirs(PROJ + "/out", exist_ok=True)
    now = int(time.time()); at = lambda o: pg.evaluate("(o) => esMessage({ data: JSON.stringify(o) })", o)
    at({'type': 'message', 'role': 'user', 'text': 'plot it', 'at': now - 30})
    open(PROJ + "/out/new plot.png", "wb").write(png(33, 22)); open(PROJ + "/tone.wav", "wb").write(open(PROJ + "/beep.wav", "rb").read())
    at({'type': 'message', 'role': 'ai', 'text': 'I made `out/new plot.png` and ./tone.wav, next to logo.png. See https://pics.example/web.png too.', 'at': now + 1}); pg.wait_for_timeout(700)
    at({'type': 'message', 'role': 'ai', 'text': 'So `out/new plot.png` is ready.', 'at': now + 2}); at({'type': 'done'}); pg.wait_for_timeout(700)
    named = pg.evaluate("""(() => { const t = [...document.querySelectorAll('#log .turn.model')].slice(-2);
        return t.map((e) => [...e.querySelectorAll('.media img')].map((i) => i.alt + ' ' + i.naturalWidth).join() + '|' + e.querySelectorAll('audio').length).join(' / '); })()""")
    ck(named == 'new plot.png 33|1 / |0', f"a picture and a sound the turn made show under the reply that names them, once, and an old one it mentions does not ({named})")
    pg.close()
    # A phone's frame (12-24, the user: no bars, Claude's approach in hako's own look; 12-25: "icons for
    # the code, files, chats at the bottom"). A box at each upper corner, the box you write in at one
    # height on every screen, three icons under it. An iPhone 12 Pro Max, its insets too
    ctx = b.new_context(viewport={'width': 428, 'height': 926}, has_touch=True, is_mobile=True, color_scheme='light')
    ctx.add_init_script("Object.defineProperty(navigator, 'standalone', { get: () => true });")
    pg = ctx.new_page()
    ctx.new_cdp_session(pg).send('Emulation.setSafeAreaInsetsOverride', {'insets': {'top': 47, 'bottom': 34}})
    pg.goto(U); pg.wait_for_timeout(1000)
    pixels = lambda pts: pg.evaluate("""async ([b, pts]) => { const i = new Image(); i.src = 'data:image/png;base64,' + b; await i.decode();
        const c = Object.assign(document.createElement('canvas'), { width: i.width, height: i.height }), x = c.getContext('2d'); x.drawImage(i, 0, 0);
        return pts.map(([a, b]) => [...x.getImageData(a, b, 1, 1).data].slice(0, 3)); }""", [base64.b64encode(pg.screenshot()).decode(), pts])
    near = lambda a, b_, by=6: all(abs(x - y) <= by for x, y in zip(a, b_)); pink = lambda c: c[0] - c[1]      # the picture below is pink
    bars = lambda: pg.evaluate("[...document.querySelectorAll('header .ib, header .wordmark, header .title, aside .shead .ib, aside .wordmark')].filter((e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getBoundingClientRect().width).map((e) => (e.closest('header') ? 'page' : 'menu') + ' ' + (e.id || e.className))")
    seen = lambda sel: pg.evaluate("(s) => [...document.querySelectorAll(s)].filter((e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden').map((e) => e.id)", sel)
    pg.evaluate("document.querySelectorAll('.scrim').forEach((m) => m.remove()); $('modes').hidden = false; renderTabs(); setLanding(true); settings.grain = false; paintBackdrop()")
    pg.evaluate("inCode = () => document.body.classList.contains('code'); renderTabs()")      # as on the hosted page
    frame = lambda: pg.evaluate("""[['.cbox'], ['#tabbar'], ['header']].map(([q]) => { const r = document.querySelector(q).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(Math.round); })""")
    at = {}
    at['home'] = frame()
    icons = pg.evaluate("[...document.querySelectorAll('#tabbar button')].filter((b) => b.offsetParent).map((b) => [b.id, b.innerText.trim(), !!b.querySelector('svg'), /\\p{L}/u.test(b.getAttribute('aria-label') || '')])")
    ck(icons == [[x, '', True, True] for x in ('tab-chat', 'tab-code', 'tab-files')], f"[phone] chat, code and files are three icons, each with a name VoiceOver can say ({icons})")
    bare = pg.evaluate("[$('tabbar'), ...document.querySelectorAll('#tabbar button')].every((e) => { const c = getComputedStyle(e); return c.boxShadow === 'none' && c.borderTopWidth === '0px' && /, 0\\)$|transparent/.test(c.backgroundColor); })")
    ck(bare, "[phone] and they stand on the page itself: no bar, no pill")
    on = lambda: pg.evaluate("[...document.querySelectorAll('#tabbar [aria-current=page]')].map((b) => b.id)")
    ck(on() == ['tab-chat'], f"[phone] the greeting is chat's ({on()})")
    pg.click('#tab-files'); pg.wait_for_timeout(500); at['files'] = frame()
    fl = pg.evaluate("[document.querySelectorAll('.modal').length, [...document.querySelectorAll('#flist .row1 .nm')].map((e) => e.textContent), !!$('log').offsetParent, $('input').placeholder]")
    ck(on() == ['tab-files'] and fl[0] == 0 and 'alpha.txt' in fl[1] and not fl[2] and 'file' in fl[3], f"[phone] files is a screen of its own, with the folder's files in it ({fl})")
    pg.click('#flist .row1:has-text("alpha.txt")'); pg.wait_for_timeout(300)
    whole = pg.evaluate("(() => { const a = document.querySelector('.artv'); if (!a) return null; const r = a.getBoundingClientRect(); return [r.left, r.top, r.right - innerWidth, r.bottom - innerHeight].map(Math.round); })()")
    ck(whole == [0, 0, 0, 0] and not pg.locator('.scrim').count(), f"[phone] a tap on a file opens it over the whole screen, nothing asked first ({whole})")
    pg.click('.artv .afoot button:has-text("add to chat")'); pg.wait_for_timeout(200)
    ck(pg.evaluate("[attached.length, attached[0] && attached[0].name, !!document.querySelector('.artv')]") == [1, 'alpha.txt', False], "[phone] add to chat puts that file on the next message, back at the box")
    pg.evaluate("attached.splice(0); renderTray()")
    pg.click('#pgfind'); pg.keyboard.type('zzz'); none = pg.evaluate("[...document.querySelectorAll('#flist .row1')].filter((r) => r.offsetParent).length")
    pg.keyboard.press('Escape'); back = pg.evaluate("[...document.querySelectorAll('#flist .row1')].filter((r) => r.offsetParent).length")
    ck(none == 0 and back > 0, f"[phone] the glass at the corner looks through the files ({none} for a name not there, then {back})")
    pg.click('#tab-chat'); pg.wait_for_timeout(200)
    ck(on() == ['tab-chat'] and pg.locator('#greet').is_visible(), "[phone] chat's icon goes back to the greeting")
    # code's list: computers as headings, what each session said last or asks, the time or its state in a word
    pg.evaluate("""() => { window.__code = [codeList, learnTitle]; learnTitle = () => {};
        codeList = [['s1', 'laptop', 'atlas'], ['s2', 'desk', 'garden']].map(([id, host, base]) => ({ id, host, base, name: base, dir: '/x/' + base, device: id }));
        for (const c of codeList) carriers.set(c.id, { id: c.id, att: { asks: new Set(), busy: false, fresh: false }, close() {}, ready: Promise.resolve(), last: {} });
        carriers.get('s1').att.asks.add('t1'); carriers.get('s1').att.ask = 'may I use write_file: map.svg?'; carriers.get('s2').att.last = 'it runs at seven now';
        codeTitles.set('s1', 'a map of the beds'); codeTitles.set('s2', 'the frost warning'); codeWhen.set('s2', Date.now() / 1000 - 60);
        document.body.classList.add('code', 'codeland'); setLanding(true); renderChrome(); renderGreeting(); }""")
    pg.wait_for_timeout(200); at['code'] = frame()
    rows = pg.evaluate("[...document.querySelectorAll('#chooser > :is(.host, .pick[data-code])')].map((e) => e.innerText.replace(/\\s*\\n\\s*/g, ' | '))")
    ck(rows[0].lower() == 'laptop' and 'may I use write_file' in rows[1] and 'asks you' in rows[1] and rows[2].lower() == 'desk' and 'garden' in rows[3] and 'it runs at seven now' in rows[3] and 'asks' not in rows[3],
       f"[phone] code lists each computer's sessions with what they ask or said last ({rows})")
    # 12-25 (the user): no box to write in there, "a start a new session smaller bubble". The hako that
    # shares a folder begins another beside its own; several folders are asked about, one is not
    ck(pg.locator('#form').is_hidden() and pg.locator('#newsess').is_visible() and pg.evaluate(TAPS44, '#newsess') == [], "[phone] code has no box to write in, a bubble begins a session")
    pg.evaluate("""() => { window.__real = [codeSessions, showSession]; window.__spawn = []; window.__shown = []; window.__say = [404];
        for (const c of codeList) carriers.get(c.id).fetch = async (u, o) => { __spawn.push(c.id + ' ' + (o && o.method) + ' ' + u); const a = __say.length > 1 ? __say.shift() : __say[0]; return new Response(typeof a === 'number' ? '' : JSON.stringify(a), { status: typeof a === 'number' ? a : 200 }); };
        codeSessions = async () => [...codeList, { id: 's2/abcd1234', device: 's2', host: 'desk', dir: '/x/garden', base: 'garden', name: 'garden' }]; showSession = (id) => { __shown.push(id); }; }""")
    pg.click('#newsess'); pg.wait_for_timeout(200)
    ask = pg.locator('.modal .opt .nm').all_inner_texts()
    pg.click('.modal .opt:has-text("garden")'); pg.wait_for_timeout(500)
    old = pg.inner_text('.modal') if pg.locator('.modal').count() else ''
    ck(ask == ['atlas', 'garden'] and pg.evaluate("[__spawn, __shown]") == [['s2 POST /api/spawn'], []] and 'too old' in old and ':update' in old,
       f"[phone] with two folders shared it asks which, and says when the hako there is too old to begin one ({ask}, {old[:80]!r})")
    pg.click('.modal > .x'); pg.evaluate("() => { __say = [{ ok: false, full: true }, { ok: true, tag: 'abcd1234' }]; codeList = codeList.slice(1); renderChooser(); }")
    pg.click('#newsess'); pg.wait_for_timeout(300); full = pg.inner_text('.modal') if pg.locator('.modal').count() else ''
    ck('already' in full and 'end one' in full, f"[phone] and with as many as a hako begins, says so ({full[:90]!r})")
    pg.click('.modal > .x')
    pg.click('#newsess'); pg.wait_for_timeout(700)
    ck(pg.evaluate("__shown") == ['s2/abcd1234'] and pg.locator('.modal').count() == 0 and pg.inner_text('#newsess').strip() == 'new session',
       f"[phone] with one folder a tap begins it there and opens it ({pg.evaluate('__shown')})")
    pg.evaluate("() => { [codeSessions, showSession] = __real; }")
    dots = pg.evaluate("[...document.querySelectorAll('#chooser .pick[data-code]')].map((e) => getComputedStyle(e, '::after').content)")
    ck(set(dots) == {'none'}, f"[phone] a state is said once, in a word, not in a dot beside it too ({dots})")
    pg.evaluate("closeNav(); document.body.classList.remove('codeland', 'code'); renderChrome(); renderGreeting()")
    asks = pg.evaluate("[$('tab-code').classList.contains('asks'), $('tab-code').getAttribute('aria-label')]")
    ck(asks == [True, 'code, a session asks you'], f"[phone] elsewhere, code's icon says that a session asks ({asks})")
    pg.evaluate("() => { for (const id of ['s1', 's2']) { carriers.delete(id); codeTitles.delete(id); codeWhen.delete(id); } [codeList, learnTitle] = __code; renderChrome(); }")
    pg.click('#burger'); pg.wait_for_timeout(400)
    ck(seen('#modes .ib') == [] and pg.locator('#btn-new').is_visible() and pg.locator('#btn-search').is_visible() and pg.locator('#m-models').is_visible(), "[phone] the menu has search, new and the models, and leaves chat and code to the icons")
    pg.evaluate("closeNav()"); pg.wait_for_timeout(350)
    # 12-25 (the user): "matching the rest of the menus for settings, model provider, add device and all
    # that". Every one is a page over the chat: whole width, up from the foot, its name whole beside
    # the box that shuts it, nothing wider than the screen, no second way to shut it in its foot
    menus = {'settings': 'openSettings()', 'models': 'openModels()', 'provider': 'openProviderPicker()', 'usage': 'openUsage()', 'mode': 'openModePicker()', 'all chats': 'openAllChats()', 'profile': 'openProfile()'}
    bad = []
    for w in (320, 428):
        pg.set_viewport_size({'width': w, 'height': 926}); pg.wait_for_timeout(120)
        for name, js in menus.items():
            pg.evaluate("() => { " + js + "; }"); pg.wait_for_timeout(420)
            r = pg.evaluate("""() => { const m = document.querySelector('.modal'), b = m.getBoundingClientRect(), x = m.querySelector(':scope > .x').getBoundingClientRect(), t = document.createRange();
                t.selectNodeContents(m.querySelector('h2'));
                const wide = [...m.querySelectorAll('.body *')].filter((e) => { const q = e.getBoundingClientRect(); return q.width && !e.closest('.tiles') && (q.right > innerWidth + 1 || q.left < -1); }).length;
                const foot = [...m.querySelectorAll('.foot button')].filter((e) => e.getClientRects().length).map((e) => e.textContent);
                return [b.left === 0 && b.right === innerWidth && Math.abs(b.bottom - innerHeight) < 1, t.getBoundingClientRect().right <= x.left, x.width === 44 && x.height === 44, wide, foot.filter((w) => /^(close|done|cancel)$/.test(w)).length]; }""")
            if r != [True, True, True, 0, 0]: bad.append((w, name, r))
            pg.click('.modal > .x'); pg.wait_for_timeout(60)
            if pg.locator('.modal').count(): bad.append((w, name, 'still open')); pg.evaluate("document.querySelectorAll('.scrim').forEach((e) => e.remove())")
    ck(not bad, f"[phone] every menu is a page of its own, shut by the box at its corner ({bad or list(menus)})")
    pg.evaluate("openSettings()"); pg.wait_for_timeout(350)
    # 12-26, seen in an iPhone simulator, whose signs are wide: the row of indicators ran off the edge.
    # And a picture behind the chat was blurred in a band between the corners, a bar after all
    over = pg.evaluate("""() => [...document.querySelectorAll('.modal .seg')].map((e) => { e.querySelectorAll('button').forEach((b) => { b.textContent = 'WWWWWWWW'; }); return e.scrollWidth - e.clientWidth; })""")
    band = pg.evaluate("getComputedStyle(document.querySelector('header')).backdropFilter || getComputedStyle(document.querySelector('header')).webkitBackdropFilter")
    ck(over and max(over) <= 1 and band == 'none', f"[phone] a row of choices stays in its frame whatever its signs' width, and no band is blurred between the corners ({over}, {band})")
    pg.click('.modal > .x'); pg.evaluate("openSettings()"); pg.wait_for_timeout(350)
    one = pg.evaluate("[document.querySelectorAll('.modal .stabs').length, [...document.querySelectorAll('.modal .spane')].filter((e) => e.getClientRects().length).map((e) => e.dataset.pane), [...document.querySelectorAll('.modal .opt.fact')].map((e) => e.querySelector('.nm').textContent)]")
    ck(one[:2] == [0, ['hako', 'look', 'data']] and one[2][-3:] == ['model', 'provider', 'mode'], f"[phone] settings is one page, no tabs ({one})")
    said = pg.evaluate("document.querySelector('.modal .spane[data-pane=data] .note').textContent")      # it said there was no account
    ck('~/.hako/projects/' in said and 'We keep no copy' in said and 'no account' not in said, f"[phone] settings says where chats live, and that we keep no copy ({said!r})")
    pg.click('.modal .opt.fact:has-text("model")'); pg.wait_for_timeout(500)
    ck(pg.locator('.modal h2').all_inner_texts() == ['models'] and 'hako-sho' in pg.inner_text('.modal .opt.sel') and 'add a provider' in pg.inner_text('.modal'), "[phone] its model row opens the models' own page: the one at work marked, and a way to add a provider")
    hint = pg.evaluate("[document.querySelector('.modal input[type=search]'), $('input')].map((e) => getComputedStyle(e, '::placeholder').color)")
    ck(hint[0] == hint[1], f"[phone] the hint in a menu's box is as readable as the one in the box you write in ({hint})")      # the browser's own gray, by day hardly there
    pg.fill('.modal input[type=search]', 'qwen-9'); pg.wait_for_timeout(100)
    typed = pg.locator('.modal .opt').all_inner_texts()
    pg.fill('.modal input[type=search]', 'SHO'); pg.wait_for_timeout(100)
    ck(len(typed) == 1 and 'use \u201cqwen-9\u201d' in typed[0] and pg.locator('.modal .opt .nm').all_inner_texts() == ['hako-sho'], f"[phone] typing there finds a model, or takes the name as typed ({typed})")
    pg.click('.modal > .x')
    # usage asks by itself when what it has is old, and says why when the provider said no
    pg.evaluate("""() => { window.__u = [post, JSON.stringify(state)]; window.__sent = []; Object.assign(state, { provider: 'anthropic', limits: null });
        post = (u, b) => { __sent.push(b); if (b === ':usage ask') setTimeout(() => { quietEcho(b); quietReply('limits:   not known: the sign-in ran out (401)'); }, 60); return Promise.resolve(new Response('{}')); }; openUsage(); }""")
    pg.wait_for_timeout(120); early = pg.inner_text('.modal .body')
    pg.wait_for_timeout(900); late = pg.inner_text('.modal .body')
    ck(pg.evaluate("__sent") == [':usage ask'] and 'asking' in early + late and 'the sign-in ran out (401)' in late, f"[phone] usage asks the provider by itself, and says why it was refused ({early!r}, {late!r})")
    # a pasted key has no plan to ask about: "nothing reported yet" left one waiting for it on that page (12-26)
    pg.click('.modal > .x')
    pg.evaluate("""() => { post = (u, b) => { if (b === ':usage ask') setTimeout(() => { quietEcho(b); quietReply('limits:   none reported yet (they come with the next reply, where the provider sends them)'); }, 60); return Promise.resolve(new Response('{}')); };
        Object.assign(state, { provider: 'nous', limits: null }); openUsage(); }""")
    pg.wait_for_timeout(1200); none = pg.inner_text('.modal .body')
    ck('the numbers come with the next reply' in none and 'nous' in none.lower(), f"[phone] and where there is nothing to ask, when the numbers come ({none!r})")
    pg.click('.modal > .x')
    # another command still running answers first: its line was taken for usage's, "nothing yet" stood there
    # and the numbers that came after it were never drawn (12-26)
    pg.evaluate("""() => { const at = Math.floor(Date.now() / 1000), five = (pct) => takeState({ limits: { main: 0, at, windows: [{ name: '5h', pct, reset: at + 7000 }] } }); window.__five = five; window.__took = [];
        post = (u, b) => { quietEcho(b); setTimeout(() => __took.push(quietReply('signed in to anthropic')), 60); setTimeout(() => { five(13); __took.push(quietReply('limits: 5h 13% used')); }, 1600); return Promise.resolve(new Response('{}')); };
        Object.assign(state, { provider: 'anthropic', limits: null }); openUsage(); }""")
    pg.wait_for_timeout(1300); early = pg.inner_text('.modal .body'); pg.wait_for_timeout(700); late = pg.inner_text('.modal .body')
    ck('asking' in early and '13%' in late and 'asking' not in late, f"[phone] usage waits for its own answer when another command's comes first ({early!r}, {late!r})")
    ck(pg.evaluate("__took") == [False, True], f"[phone] and leaves that one's line to the chat ({pg.evaluate('__took')})")
    pg.evaluate("__five(44)"); pg.wait_for_timeout(100)
    ck('44%' in pg.inner_text('.modal .body'), f"[phone] numbers that come while it is open are drawn ({pg.inner_text('.modal .body')!r})")
    pg.evaluate("() => { __took = []; post = (u, b) => { quietEcho(b); setTimeout(() => __took.push(quietReply('limits: 5h 56% left')), 60); return Promise.resolve(new Response('{}')); }; }")
    pg.click('.modal button:has-text("refresh")'); pg.wait_for_timeout(500)
    # 12-30: a key and a sign-in of one house go by names of their own from hako v0.4.11. From the one to the other
    # the page took the old name for the new and asked the provider it had just left for its models
    turn = pg.evaluate("""async () => { const was = [window.fetch, providersSeen.get(REMOTE_ID), state.provider, heardProvider]; let now = 'openai';
        window.fetch = () => Promise.resolve(new Response(JSON.stringify({ provider: now, model: 'm' })));
        const rows = (...n) => providersSeen.set(REMOTE_ID, { providers: n.map((name) => ({ name })) }), out = [];
        rows('openai', 'openai-api'); out.push(await settledOnProvider('openai-api', 500)); now = 'openai-api'; out.push(await settledOnProvider('openai-api', 500));
        rows('chatgpt', 'openai', 'anthropic-api'); now = 'anthropic'; out.push(await settledOnProvider('anthropic-api', 500));
        window.fetch = was[0]; if (was[1]) providersSeen.set(REMOTE_ID, was[1]); else providersSeen.delete(REMOTE_ID); state.provider = was[2]; heardProvider = was[3]; return out; }""")
    ck(turn == [False, True, True], f"[phone] a switch from a sign-in to a key is done when hako says the key's name, and an older hako's short one counts ({turn})")
    ck(pg.evaluate("__took") == [True], f"[phone] an answer that says what is left is usage's own too, not a line for the chat ({pg.evaluate('__took')})")
    pg.click('.modal > .x'); pg.evaluate("() => { post = __u[0]; state = JSON.parse(__u[1]); renderMeta(); }")
    pg.evaluate(feed, 12); pg.wait_for_timeout(300); at['chat'] = frame()
    ck(len({str(v[1:]) for v in at.values()}) == 1 and len({str(v[0]) for k, v in at.items() if k != 'code'}) == 1 and at['chat'][0][3] <= at['chat'][1][1] and at['chat'][1][3] <= 926, f"[phone] the frame stands still: the box you write in, the icons and the corners are in one place on every screen ({at})")
    ck(seen('header .ib') == ['back', 'more'], f"[phone] an open chat has a way back and its own menu at the corners ({seen('header .ib')})")
    pg.click('#more'); pg.wait_for_timeout(200)
    ck(pg.locator('.pop button', has_text='find').is_visible(), "[phone] the dots by a chat's name offer find")
    pg.evaluate("closePop()")
    short = pg.evaluate(TAPS44, '#attach, #send, #cmodel, #cmode, #tabbar button, header .ib')
    ck(not short, f"[phone] and what is around an open chat takes a thumb ({short or 'all'})")
    pg.evaluate("""async () => { const c = Object.assign(document.createElement('canvas'), { width: 90, height: 190 }), x = c.getContext('2d'); x.fillStyle = '#f0f'; x.fillRect(0, 0, 90, 190);
        await keepBackdrop(new File([await new Promise((r) => c.toBlob(r, 'image/png'))], 'p.png', { type: 'image/png' })); $('log').scrollTop = $('log').scrollHeight; }""")
    pg.wait_for_timeout(300)
    pg.click('#back'); pg.wait_for_timeout(450)
    peek = pg.evaluate("[document.querySelector('main').getBoundingClientRect().left, document.querySelector('aside').getBoundingClientRect().right].map(Math.round)")
    ck(peek[0] == peek[1] and 44 < 428 - peek[0] < 90, f"[phone] the menu out over a chat: the page steps aside whole and shows its edge ({peek})")
    # the card's left edge is at 364, its corners a 44 px round: 2 px in from each corner is outside it
    menu, top, foot_, card, high, higher = pixels([(340, 500), (367, 2), (367, 923), (369, 500), (410, 36), (425, 12)])      # 369: the chat's own margin, no words
    ck(pink(menu) < 12 and pink(top) < 12 and pink(foot_) < 12, f"[phone] a picture behind the chat ends at the card's round corners (menu {menu}, corners {top} {foot_})")
    ck(pink(card) > 40 and pink(high) > 40 and near(high, higher), f"[phone] and it fills the card to the top, with no band and no words under the clock ({card}, {high}, {higher})")
    pg.evaluate("closeNav()"); pg.wait_for_timeout(350)
    ck([x for x in bars() if x.startswith('page')], f"[phone] the menu shut, the page has its own corners again ({bars()})")
    pg.click('#back'); pg.wait_for_timeout(400); pg.click('#btn-new'); pg.wait_for_timeout(900)
    ck(seen('header .ib') == ['burger'] and pg.evaluate("document.body.classList.contains('landing')"), "[phone] a new chat, from the menu, is the greeting again")
    # 12-23: before a folder is opened it said "your files stay on this machine", while a cloud model reads the ones it opens
    said = pg.evaluate("() => { settings.consented = false; consentNotice(() => {}); const m = document.querySelector('.modal'), t = m.innerText; m.closest('.scrim').remove(); return t; }")
    ck("we see none of it" in said and "provider" in said and "the files hako opens" in said and "auto" in said and "stay on this machine" not in said,
       f"[phone] opening a folder says what goes to a cloud model's provider ({said[:420]!r})")
    pg.evaluate("mediaPut('backdrop', null)"); ctx.close()
    # 12-23: on an iPad held upright a greeting on two lines filled the page's width, and its mark stood
    # at the far left of it, 90 to 160 px from the words. Beside them or right above them, at every width
    pg = b.new_page(viewport={'width': 1000, 'height': 1000}); pg.goto(U); pg.wait_for_timeout(1000)
    pg.evaluate("setLanding(true)"); stray, above = [], 0
    for w in (320, 390, 430, 600, 720, 721, 744, 768, 800, 820, 834, 900, 960, 1024, 1112, 1180, 1366):
        pg.set_viewport_size({'width': w, 'height': 1000})
        got = pg.evaluate("""() => { const g = $('greet'), s = g.querySelector('span'), was = s.textContent;
            const out = Object.values(GREETINGS).flat().map((t) => { s.textContent = t;
                const r = document.createRange(); r.selectNodeContents(s); const l = [...r.getClientRects()], m = g.querySelector('svg').getBoundingClientRect();
                const left = Math.min(...l.map((x) => x.left)), right = Math.max(...l.map((x) => x.right)), top = Math.min(...l.map((x) => x.top));
                const over = m.bottom <= top + 4;
                return [t, over, over ? Math.abs((m.left + m.right) / 2 - (left + right) / 2) <= 3 && top - m.bottom <= 20 : left - m.right >= 4 && left - m.right <= 18, right <= innerWidth && left >= 0]; });
            s.textContent = was; return out; }""")
        above += sum(1 for x in got if x[1]); stray += [(w, x[0][:24]) for x in got if not x[2] or not x[3]]
    ck(len(got) == 15 and not stray and above, f"the greeting's mark stays with its words, all fifteen at seventeen widths ({len(stray)} stray {stray[:3]})")
    pg.close()
    for name, vp in (("desk", {'width': 1280, 'height': 800}), ("phone", {'width': 390, 'height': 844})):
        pg = b.new_page(viewport=vp, has_touch=(name == "phone"))
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        # notes.png is a key in a picture's name (made above): hako refuses it, and the browser writes that down by itself
        no = []; pg.on('console', lambda m: (no if m.location.get('url', '').endswith('notes.png') else errs).append(m.text) if m.type == 'error' else None)
        if name == "phone":   # a stand-in visualViewport, so the test can open "the keyboard" the way iOS does
            pg.add_init_script("""window.__vv = Object.assign(new EventTarget(), { width: 390, height: 844, offsetTop: 0, offsetLeft: 0, scale: 1 });
                Object.defineProperty(window, 'visualViewport', { get: () => window.__vv, configurable: true });""")
        pg.goto(U); pg.wait_for_timeout(1500)
        ck(not errs, f"[{name}] page loads with no JS errors {errs[:2]}")
        if name == "phone": pg.evaluate("setLanding(true)")   # the chats sent above left one open
        tb = pg.evaluate("(() => { const t = $('tabbar').getBoundingClientRect(), f = $('form').getBoundingClientRect(), a = document.querySelector('aside').getBoundingClientRect(); return [t.top >= f.bottom - 1, t.left >= a.left && t.right <= a.right && t.bottom < innerHeight / 3, getComputedStyle($('tab-files'), '::after').content]; })()")
        ck(tb[0 if name == "phone" else 1] and not tb[1 if name == "phone" else 0] and (name == "phone" or "files" in tb[2]),
           f"[{name}] chat and files: icons under a phone's box, words at the top of a desk's menu {tb}")
        # 12-10, the user: "the go down arrow is also an oval" (a finger's 40px button floor stretched it)
        rd = pg.evaluate("""(() => { const b = document.getElementById('tobottom'); if (!b) return null;
            b.classList.add('show'); const r = b.getBoundingClientRect(); b.classList.remove('show');
            return [Math.round(r.width), Math.round(r.height), matchMedia('(pointer: coarse)').matches]; })()""")
        ck(rd and rd[0] == rd[1] and rd[0] >= 30, f"[{name}] the button to the newest is as wide as tall, and big enough to find {rd[:2]}")       # its tap is 44 (TAPS44)
        ck(pg.locator('#cmodel').is_visible() and pg.locator('#cmode').is_visible(), f"[{name}] the model and the mode sit in the box")
        # on a phone the corners float over the chat, and the menu pushes the page aside
        look = pg.evaluate("""(() => { const h = document.querySelector('header'), l = $('log'), was = document.body.classList.contains('landing'); document.body.classList.remove('landing');
            const pad = l.getBoundingClientRect().top + parseFloat(getComputedStyle(l).paddingTop), foot = h.getBoundingClientRect().bottom; document.body.classList.toggle('landing', was);
            document.body.classList.add('nav'); const tr = getComputedStyle(document.querySelector('main')).transform; document.body.classList.remove('nav');
            return [getComputedStyle(h).position, pad + 1 >= foot, tr !== 'none']; })()""")
        ck(look == ['absolute', True, name == "phone"], f"[{name}] the corners float over the chat (its first line starts under them)" + (", the menu pushes the page" if name == "phone" else ", the menu stands beside it") + " %s" % look)
        ck(pg.evaluate("document.documentElement.scrollWidth") <= vp['width'], f"[{name}] no sideways scroll")
        # a touch screen reacts to taps, not hovers: every :hover rule is for pointers only
        loose = pg.evaluate("""(() => { const out = [];
            const walk = (rules, gated) => { for (const r of rules) {
                if (r.cssRules && r.media) walk(r.cssRules, gated || /hover:\\s*hover/.test(r.media.mediaText));
                else if (r.selectorText && r.selectorText.includes(':hover') && !gated) out.push(r.selectorText); } };
            for (const s of document.styleSheets) walk(s.cssRules, false); return out; })()""")
        ck(not loose, f"[{name}] every :hover style sits in @media (hover: hover), so a tap never leaves one stuck {loose[:3]}")
        if name == "phone":
            pg.evaluate("setLanding(false)")
            # the keyboard opens: iOS shrinks the visible box to 420 and pans it 360 down to show the field
            box = lambda: pg.evaluate("""(() => { const b = document.body.getBoundingClientRect(), f = $('form').getBoundingClientRect();
                return [Math.round(b.top), Math.round(b.bottom), Math.round(f.bottom)]; })()""")
            pg.evaluate("__vv.height = 420; __vv.offsetTop = 360; __vv.dispatchEvent(new Event('resize')); __vv.dispatchEvent(new Event('scroll'))")
            pg.wait_for_timeout(200); kb = box()
            ck(kb[0] == 360 and kb[1] == 780 and kb[2] >= 760,
               f"[phone] with the keyboard open the page fills the visible box, composer at its foot over the keyboard (body {kb[0]}-{kb[1]}, form ends {kb[2]})")
            ck(not pg.locator('#tabbar').is_visible(), "[phone] the icons step aside while the keyboard is up")
            # 11-26 (the user, typing on the iPhone): tighter, like Claude's: + and the model in the box, send a round arrow
            row = pg.evaluate("""(() => { const v = (e) => !!(e && e.offsetParent); const m = $('cmodel'), s = $('send');
                return [v($('attach')), v(m), m.textContent, v($('cmode')),
                        Math.round(s.getBoundingClientRect().width), s.textContent, s.dataset.act]; })()""")
            ck(row[0] and row[1] and row[2] and row[3] and row[4] <= 40 and row[5] == 'send' and row[6] == 'send',
               "[phone] typing: the box holds +, the model and the mode, send is a round arrow (the word kept for readers) %r" % row)
            pg.evaluate("__vv.height = 844; __vv.offsetTop = 0; __vv.dispatchEvent(new Event('resize'))")
            pg.wait_for_timeout(200); shut = box()
            ck(shut[0] == 0 and shut[1] == 844 and shut[2] == round(pg.evaluate("$('tabbar').getBoundingClientRect().top")),
               f"[phone] closing it puts the composer back over the icons (body {shut[0]}-{shut[1]}, form ends {shut[2]})")
            # 11-29 on the iPhone (iOS 26): the window shrank with the keyboard as well, so the page
            # never saw it up: the tab bar and the pill row stayed over it, the composer pushed up
            pg.evaluate("""(() => { window.__follow = true;
                Object.defineProperty(window, 'innerHeight', { get: () => window.__follow ? __vv.height : 844, configurable: true });
                $('input').focus(); __vv.height = 430; __vv.offsetTop = 0; __vv.dispatchEvent(new Event('resize')); })()""")
            pg.wait_for_timeout(200)
            k26 = pg.evaluate("[document.body.classList.contains('kb'), !!$('tabbar').offsetParent, Math.round($('form').getBoundingClientRect().bottom)]")
            ck(k26[:2] == [True, False] and k26[2] <= 430,
               f"[phone] iOS 26, the window shrinking with the keyboard too: the page still sees it up, icons aside, composer on it {k26}")
            pg.evaluate("$('input').blur(); __vv.height = 844; __vv.dispatchEvent(new Event('resize')); window.__follow = false")
            pg.wait_for_timeout(200)
            back = pg.evaluate("[document.body.classList.contains('kb'), !!$('tabbar').offsetParent]")
            ck(back == [False, True], f"[phone] and puts the icons back when it goes down {back}")
            # 11-29 (the user's screen video): the page jumped while the keyboard slid, iOS telling it
            # late: once a field takes focus the page follows the visible box every frame, unasked
            pg.evaluate("$('input').focus(); __vv.height = 430; __vv.offsetTop = 120")    # no events: the way iOS lags
            pg.wait_for_timeout(150)
            ch = pg.evaluate("[document.body.classList.contains('kb'), getComputedStyle(document.documentElement).getPropertyValue('--vt').trim()]")
            ck(ch == [True, '120px'], f"[phone] while the keyboard slides the page follows the visible box each frame, not only on iOS's late events {ch}")
            pg.evaluate("$('input').blur(); __vv.height = 844; __vv.offsetTop = 0; __vv.dispatchEvent(new Event('resize'))")
            pg.wait_for_timeout(200)
            # 10-28 on the iPhone: with the keyboard up, a swipe scrolled the DOCUMENT and the fixed
            # page stayed behind, the bar at the top with a keyboard's height of blank under it
            pg.evaluate("__vv.height = 420; __vv.offsetTop = 360; __vv.dispatchEvent(new Event('resize')); __vv.dispatchEvent(new Event('scroll'))")
            pg.wait_for_timeout(150)
            pg.evaluate("""(() => { const d = document.createElement('div'); d.id = 'tall'; d.style.cssText = 'position:absolute;top:0;height:3000px;width:1px';
                document.documentElement.appendChild(d); window.scrollTo(0, 380); })()""")
            pg.wait_for_timeout(250)
            sy = pg.evaluate("window.scrollY"); kb2 = box()
            ck(sy == 0 and kb2[0] == 360 and kb2[2] >= 760,
               f"[phone] a page scroll under the open keyboard is undone, the composer stays on the keyboard (scrollY {sy}, body {kb2[0]}-{kb2[1]}, form ends {kb2[2]})")
            pg.evaluate("__vv.offsetTop = 300; __vv.dispatchEvent(new Event('scroll'))"); pg.wait_for_timeout(150); kb3 = box()
            ck(kb3[0] == 300 and kb3[1] == 720, f"[phone] and it re-pans when the visible box moves (body {kb3[0]}-{kb3[1]})")
            moved = pg.evaluate("""(() => { const go = (el) => { const t = new Touch({ identifier: 1, target: el, clientX: 20, clientY: 20 });
                const e = new TouchEvent('touchmove', { cancelable: true, bubbles: true, touches: [t], targetTouches: [t], changedTouches: [t] });
                el.dispatchEvent(e); return e.defaultPrevented; }; return [go(document.querySelector('header')), go($('log'))]; })()""")
            ck(moved == [True, False], f"[phone] with the keyboard up a swipe on the header cannot move the page, the chat still scrolls ({moved})")
            pg.evaluate("$('tall').remove(); __vv.height = 844; __vv.offsetTop = 0; __vv.dispatchEvent(new Event('resize'))"); pg.wait_for_timeout(150)
            # the menu is a drawer on a phone, and the header always carries the wordmark
            ck(not pg.locator('aside').is_visible() and pg.locator('#back').is_visible() and pg.locator('#more').is_visible(),
               "[phone] the menu starts closed, an open chat shows the way back and its dots")
            pg.click('#back'); pg.wait_for_timeout(350)
            ck(pg.locator('aside').is_visible() and pg.locator('#btn-new').is_visible(), "[phone] back, from a chat of this page, opens the list of them")
            bg = pg.evaluate("getComputedStyle(document.querySelector('aside')).backgroundColor")
            ck(bg.startswith('rgb(') , f"[phone] the drawer is solid, the chat never shows through it ({bg})")
            pg.mouse.click(380, 420); pg.wait_for_timeout(350)
            ck(not pg.locator('aside').is_visible(), "[phone] a tap beside it closes it again")
            pg.click('#back'); pg.wait_for_timeout(350); pg.click('#btn-new'); pg.wait_for_timeout(1200)
            ck(pg.locator('body.landing').count() == 1 and pg.locator('#greet').is_visible() and not pg.locator('aside').is_visible()
               and pg.evaluate("document.documentElement.scrollWidth") <= 390,
               "[phone] new (from the drawer) closes it and shows the landing, greeting and all, no sideways scroll")
            # a computer's own page is one folder: chat and files (code is the hosted page's)
            vis = pg.evaluate("[...document.querySelectorAll('#tabbar button')].filter((b) => b.offsetParent).map((b) => b.id)")
            ck(vis == ['tab-chat', 'tab-files'], f"[phone] under the box: chat and files ({vis})")
            pg.click('.hello .where'); pg.wait_for_timeout(500)
            ck(pg.locator('.modal.sheet').is_visible(), "[phone] the folder named under the greeting opens the folder browser")
            # its path field sat beside new folder, home, close and open, which left it 18 px wide (12-21)
            fw = pg.evaluate("(() => { const i = document.querySelector('.modal.sheet .foot input'); return i ? Math.round(i.getBoundingClientRect().width) : 0; })()")
            ck(fw >= 200, f"[phone] the folder browser's path field is wide enough to type in ({fw} px)")
            # VoiceOver reads a button by its label or its text: "/" and "../" came out as
            # punctuation (12-21). Every button in the sheet says a word
            mute = pg.evaluate("""(() => [...document.querySelectorAll('.modal.sheet button')]
                .filter((b) => b.offsetParent && !/[\\p{L}\\p{N}]/u.test(b.getAttribute('aria-label') || b.innerText || ''))
                .map((b) => (b.className || b.tagName) + ' ' + JSON.stringify(b.innerText.trim())))()""")
            nup = pg.evaluate("document.querySelectorAll('.modal.sheet .crumb').length + ' crumbs, up row ' + !!document.querySelector('.modal.sheet .opt[aria-label]')")
            ck(not mute and 'up row true' in nup, f"[phone] each button in the folder browser has a name VoiceOver can say ({mute or nup})")
            # its crumbs were 23 px wide for "/" and 40 tall, as were its buttons (12-21)
            short = pg.evaluate(TAPS44, '.modal.sheet .crumb, .modal.sheet .foot button')
            ck(not short, f"[phone] the folder browser's crumbs and buttons take a tap anywhere in 44 x 44 around their middle ({short or 'all'})")
            pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
            # Apple's floor is a 44 pt target: a tap anywhere in 44 x 44 around a control's
            # middle lands on it (the composer, the header, the pills, the to-newest ring)
            pg.evaluate("$('tobottom').classList.add('show')")
            taps = pg.evaluate(TAPS44, '.where, #attach, #send, header .ib, #tobottom, #cmodel, #cmode, #tabbar button')
            pg.evaluate("$('tobottom').classList.remove('show')")
            ck(not taps, f"[phone] each control takes a tap anywhere in 44 x 44 around its middle ({taps or 'all'})")
            pg.click('#burger'); pg.wait_for_timeout(350); pg.click('#acct button'); pg.wait_for_timeout(300)
            ck(pg.locator('.modal h2').all_inner_texts() == ['settings'] and pg.locator('.modal .body > .opt').first.evaluate("(e) => e.classList.contains('me')"), "[phone] you, at the menu's foot, opens settings, and you are its first row")
            pg.click('.modal > .x'); pg.evaluate("closeNav()"); pg.wait_for_timeout(350)
            pg.evaluate("$('modes').hidden = false; renderTabs()")
            vis = pg.evaluate("[...document.querySelectorAll('#tabbar button')].filter((b) => b.offsetParent).map((b) => b.id)")
            ck(vis == ['tab-chat', 'tab-code', 'tab-files'], f"[phone] the hosted page and the app have code between them ({vis})")
            pg.evaluate("$('modes').hidden = true; renderTabs()")
            # 12-22, the user's phone: the menu, the name and the marks each had a pill, and the marks
            # ran off the screen ("remot"). All of it is on the screen at any width, whatever there is to
            # say; only a long name is cut
            pg.evaluate("""() => { window.__was = [JSON.stringify(state), agentsNow, renderChrome];
                Object.assign(state, { remote: true, watching: 3, turns: 41, update: { latest: 'v0.5.0', current: 'v0.4.9' },
                    limits: { main: 0, windows: [{ name: '5 hours', used: 1, limit: 1, pct: 100, reset: 0 }] } });
                agentsNow = { me: 'sho', route: '', agents: [{ name: 'sho', me: true, state: 'busy' }, { name: 'koi', state: 'idle' }] };
                landing = false; document.body.classList.remove('landing'); renderFrame(); }""")
            off = []
            for w in (320, 375, 390, 430):
                pg.set_viewport_size({'width': w, 'height': 844})
                for name_ in ('garden', 'why the frost warning comes a day late in the north beds'):
                    for say in ('', 'reconnecting: that computer is not answering. is :remote on?'):
                        got = pg.evaluate("""([name, say]) => { renderInd(); renderUsage(); renderPresence(); metaHold = 0; renderMeta(); if (say) { $('meta').textContent = say; $('meta').classList.remove('turns'); }
                            renderFrame(); const h = document.querySelector('header'), t = $('title'), e = h.querySelector('.hend'), W = innerWidth; t.textContent = name;
                            const seen = [...h.querySelectorAll('*')].filter((x) => x.getClientRects().length && !x.closest('svg'));
                            const out = seen.filter((x) => { const r = x.getBoundingClientRect(); return r.left < -0.5 || r.right > W + 0.5; }).map((x) => x.id || x.className || x.textContent);
                            const tr = t.getBoundingClientRect(), er = e.getBoundingClientRect(), marks = [...e.children].filter((x) => x.getClientRects().length);
                            for (let k = 1; k < marks.length; k++) if (marks[k].getBoundingClientRect().left < marks[k - 1].getBoundingClientRect().right - 1) out.push('over ' + (marks[k].id || marks[k].className));
                            if (tr.right > er.left + 0.5) out.push('the name under the marks');
                            if (tr.width < Math.min(t.scrollWidth, 55)) out.push('no room for the name: ' + Math.round(tr.width));
                            if (name === 'garden' && t.scrollWidth > t.clientWidth + 1) out.push('a short name cut');
                            if (say && $('tsub').textContent !== say) out.push('the trouble is not said');
                            return out; }""", [name_, say])
                        if got: off.append((w, name_[:8], bool(say), got[:3]))
            ck(not off, f"[phone] the header's name and marks are all on the screen, apart, and trouble on the line is said under the name ({off[:3] or 'four widths, short and long names, connected and not'})")
            pg.set_viewport_size(vp)
            pg.evaluate("() => { state = JSON.parse(__was[0]); agentsNow = __was[1]; metaHold = 0; renderChrome(); renderMeta(); }")
            fade = pg.evaluate("(() => { const c = getComputedStyle($('log')); return c.webkitMaskImage || c.maskImage; })()")
            ck('gradient' in fade, "[phone] and the chat fades out under them, so it never reads through")
            # the ring back to the newest sat over the end of a line of the chat; and the model's name was
            # cut in its chip with half the row empty
            low = pg.evaluate("""async () => { const was = JSON.stringify(state); document.body.classList.remove('landing');
                Object.assign(state, { provider: 'nous', model: 'deepseek/deepseek-v3.2-exp' }); renderPills();
                const tb = $('tobottom'); tb.classList.add('show'); await new Promise((r) => setTimeout(r, 250));
                const r = tb.getBoundingClientRect(), l = $('log').getBoundingClientRect(), box = document.querySelector('.cbox').getBoundingClientRect(), n = $('cmodel').querySelector('.nm');
                const last = $('cmode').getBoundingClientRect();
                const out = [r.top >= l.bottom - 1 && r.bottom <= box.bottom, last.right <= r.left && r.right <= $('send').getBoundingClientRect().left, n.textContent, n.scrollWidth <= n.clientWidth + 1];
                tb.classList.remove('show'); state = JSON.parse(was); renderPills(); return out; }""")
            ck(low[0] and low[1], f"[phone] the ring back to the newest covers none of the chat, nor its neighbors in the box {low[:2]}")
            ck(low[2] == 'deepseek-v3.2-exp' and low[3], f"[phone] a model from a router is named whole, without its maker ({low[2]}, whole {low[3]})")
            wk = pg.evaluate("""() => { const w = document.createElement('div'); w.className = 'work'; w.innerHTML = '<button class="whead"><span class="car">\u203a</span><span class="lbl">worked \u00b7 1 step</span></button>';
                $('log').appendChild(w); document.body.classList.remove('landing'); w.scrollIntoView({ block: 'center' }); const h = w.firstChild.getBoundingClientRect().height; return Math.round(h); }""")
            tap = pg.evaluate(TAPS44, '.work > .whead')
            pg.evaluate("() => { $('log').querySelector(':scope > .work').remove(); setLanding(!landing); setLanding(!landing); }")
            ck(wk <= 34 and not tap, f"[phone] a row of work is as tall as its words, its tap as tall as a thumb ({wk} px, {tap or 'taps right'})")
            # 11-04 on the iPhone: the keyboard came up over the profile sheet and its name field
            # sat under it: the sheet was laid out on the whole screen, not the visible box, and once
            # the page undoes iOS's scroll the box is back at the top (offset 0, 420 tall)
            pg.evaluate("openProfile()"); pg.wait_for_timeout(200)
            pg.evaluate("__vv.height = 420; __vv.offsetTop = 0; __vv.dispatchEvent(new Event('resize')); __vv.dispatchEvent(new Event('scroll'))")
            pg.wait_for_timeout(200)
            r = pg.evaluate("(() => { const i = document.querySelector('.modal .profile input:not([type=file])'), r = i && i.getBoundingClientRect(); return r && [Math.round(r.top), Math.round(r.bottom)]; })()")
            ck(r and r[0] >= 0 and r[1] <= 420, f"[phone] with the keyboard up the profile name field is above it, in the visible box 0-420 ({r})")
            pg.evaluate("__vv.height = 844; __vv.offsetTop = 0; __vv.dispatchEvent(new Event('resize'))")
            pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
            # 11-29 (the user: light and sleek, like iMessage, Claude, Telegram; no fetched fonts):
            # the chat in the phone's own sans, your lines a bubble with no label, code still mono
            ty = pg.evaluate("""(() => { const u = add('turn user', 'you', 'what is in bed 2?'), m = document.createElement('div');
                m.className = 'turn model'; m.innerHTML = '<div class="md"><p>bed 2 has <code>frost</code></p></div>'; $('log').appendChild(m);
                const cs = getComputedStyle(u), tl = parseFloat(cs.borderTopLeftRadius), br = parseFloat(cs.borderBottomRightRadius);
                const r = [cs.fontFamily.includes('system-ui'), tl >= 16 && br < tl, !u.querySelector('.who').offsetParent,
                           getComputedStyle(m.querySelector('code')).fontFamily.includes('monospace')];
                u.remove(); m.remove(); return r; })()""")
            ck(ty == [True, True, True, True], f"[phone] the chat in the phone's own sans, your lines a bubble with no label, code still mono {ty}")
            # 12-10, the user: a code block's copy was a 40 px "copy" button over the code, and a
            # reply had no copy of its own. An icon in the block's corner; copy beside read aloud
            cp = pg.evaluate("""(async () => {
                const before = log.children.length, got = [];
                Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async (t) => { got.push(t); } } });
                esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', text: 'Here:\\n\\n```\\nls -la\\n```\\n\\nDone.' }) });
                await new Promise((r) => setTimeout(r, 150));
                const row = [...log.querySelectorAll('.turn.model')].pop();
                const cb = row && row.querySelector('.codebox > .copy'), rc = row && row.querySelector('.sayrow .copyr');
                const r = cb ? cb.getBoundingClientRect() : { width: 99, height: 99 };
                if (cb) cb.click(); await new Promise((r) => setTimeout(r, 30));
                if (rc) rc.click(); await new Promise((r) => setTimeout(r, 30));
                const done = !!(rc && rc.classList.contains('done'));
                delete navigator.clipboard;
                while (log.children.length > before) log.lastElementChild.remove();
                return [Math.round(r.height), Math.round(r.width), !!(cb && cb.querySelector('svg')), got, done];
            })()""")
            ck(cp[0] <= 28 and cp[1] <= 30 and cp[2], f"[phone] a code block's copy is a small icon in its corner ({cp[0]}x{cp[1]})")
            ck(len(cp[3]) == 2 and cp[3][0].strip() == "ls -la" and cp[3][1] == "Here:\n\n```\nls -la\n```\n\nDone." and cp[4],
               f"[phone] a reply has copy beside read aloud: the block copies its code, the reply its whole text {cp[3]}")
            ck(not pg.evaluate("[...document.styleSheets].some((s) => [...s.cssRules].some((r) => r.constructor.name === 'CSSFontFaceRule'))"),
               "[phone] no font is fetched: no @font-face anywhere")
            ck(not errs, f"[phone] no JS errors {errs[:2]}")
            pg.close(); continue
        bg = lambda: pg.evaluate("getComputedStyle(document.body).backgroundColor")
        ck(bg() == "rgb(236, 231, 218)", f"no theme in the rc: the default is mithraeum, the site's paper under a light system ({bg()})")
        pg.emulate_media(color_scheme="dark"); pg.wait_for_timeout(150)
        ck(bg() == "rgb(13, 12, 10)", f"and night when the system goes dark ({bg()})")
        pg.emulate_media(color_scheme="light"); pg.wait_for_timeout(150)
        # light or dark by hand, for mithraeum and terminal alike
        pg.evaluate("settings.appearance = 'dark'; paintTheme('mithraeum')")
        ck(bg() == "rgb(13, 12, 10)", f"appearance dark: night under a light system ({bg()})")
        pg.evaluate("paintTheme('terminal')")
        ck(bg() == "rgb(28, 28, 30)", f"terminal, the plain black and white, has its dark too ({bg()})")
        pg.evaluate("settings.appearance = 'auto'; paintTheme('terminal')")
        ck(bg() == "rgb(255, 255, 255)", f"and its light under a light system on auto ({bg()})")
        pg.evaluate("paintTheme('mithraeum')")
        pg.click('#tab-files'); pg.wait_for_timeout(400)
        ck("alpha.txt" in pg.inner_text('#flist') and pg.locator('aside').is_visible() and pg.locator('#tab-files').get_attribute('aria-current') is not None or "alpha.txt" in pg.inner_text('#flist'), "files, in the menu, shows the folder beside it")
        if os.path.exists(PROJ + "/notes.png"):
            look = "Object.fromEntries([...document.querySelectorAll('#made .mc')].map((c) => { const v = c.querySelector('.pv'); return [c.querySelector('.nm').textContent, v.style.backgroundImage ? 'picture' : v.querySelector('svg') ? 'file' : '']; }))"
            pg.wait_for_function("(() => { const m = " + look + "; return m['chart one.png'] && m['notes.png']; })()", timeout=8000)
            cards = pg.evaluate(look)
            ck(cards['chart one.png'] == 'picture' and cards['notes.png'] == 'file' and no, f"made lately shows a picture small, and what is none as a file {cards}")
        pg.click('#tab-chat'); pg.wait_for_timeout(300)
        pg.click('.hello .where'); pg.wait_for_timeout(1000)
        ck("sub" in pg.inner_text('.modal'), "the folder named under the greeting opens the folder browser")
        pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
        geo = pg.evaluate("""(() => { const g = $('greet').getBoundingClientRect(), f = $('form').getBoundingClientRect(), s = $('stage').getBoundingClientRect();
            return [g.left + g.width / 2, s.left + s.width / 2, f.top, f.bottom, s.top, s.bottom, g.bottom]; })()""")
        ck(pg.locator('body.landing').count() == 1 and abs(geo[0] - geo[1]) < 3 and geo[5] - geo[3] <= 30 and geo[4] + 0.25 * (geo[5] - geo[4]) < geo[6] <= geo[2],
           f"an empty chat is the landing: greeting in the middle, the composer at the foot, where it stays in a chat {[round(x) for x in geo]}")
        part = pg.evaluate("$('greet').dataset.part"); hour = time.localtime().tm_hour
        want = "dawn" if 5 <= hour < 8 else "morning" if 8 <= hour < 12 else "afternoon" if 12 <= hour < 17 else "evening" if 17 <= hour < 22 else "night"
        gt = pg.inner_text('#greet').strip()
        ck(part == want and gt and gt == gt.lower(), f"the greeting is for the hour ({part}) and lowercase ({gt!r})")
        ck(pg.locator('#sessions .sess').count() == 0, "a session with no prompt in it is not listed")
        ck((pg.locator('#wordmark').get_attribute('aria-label') or '') == 'code' and pg.locator('#wordmark svg').is_visible(),
           "the menu's wordmark says code (hako on a computer)")
        pg.click('#btn-side'); pg.wait_for_timeout(400)
        ck(not pg.locator('aside').is_visible() and pg.locator('#burger').is_visible() and pg.evaluate("$('tabbar').getBoundingClientRect().top >= $('form').getBoundingClientRect().bottom - 1"),
           "the fold button hides the menu entirely; chat and files stand under the box then, and the header has a button to bring it back")
        pg.reload(); pg.wait_for_timeout(1500)
        ck(not pg.locator('aside').is_visible(), "a reload keeps it folded (remembered in this browser)")
        pg.evaluate("document.activeElement && document.activeElement.blur()"); pg.keyboard.press('ControlOrMeta+b'); pg.wait_for_timeout(400)
        ck(pg.locator('aside').is_visible() and not pg.locator('#burger').is_visible(), "ctrl+b (cmd+b) brings it back")
        pg.keyboard.press('ControlOrMeta+b'); pg.wait_for_timeout(400)
        ck(not pg.locator('aside').is_visible(), "and folds it again")
        pg.click('#burger'); pg.wait_for_timeout(400)
        ck(pg.locator('aside').is_visible(), "the header button brings it back too")
        # the command menu: none without the core's table, the old behavior
        if pg.evaluate("state.commands") is None:
            pg.fill('#input', ':th'); pg.wait_for_timeout(150)
            ck(pg.locator('#cmdmenu').is_hidden(), "a core that sends no commands table gets no menu")
        pg.evaluate("""takeState({ commands: [
            { n: 'theme', p: ':', c: 'settings', a: '[name]', d: 'pick a theme' }, { n: 'help', p: ':', c: 'app', a: '', d: 'what hako can do' },
            { n: 'compact', p: '/', c: 'model', a: '', d: 'shrink the conversation' }, { n: 'brief', p: '/', c: 'skill', a: '', d: 'short answers' },
            { n: 'name', p: ':', c: 'session', a: '[name]', d: 'name this chat' } ] })""")
        pg.fill('#input', ''); pg.type('#input', ':th'); pg.wait_for_timeout(150)
        ck(pg.locator('#cmdmenu').is_visible() and pg.locator('#cmdmenu .cmd').first.inner_text().startswith(':theme') and "settings" in pg.inner_text('#cmdmenu'),
           "typing : opens the command menu, prefix matches first, the category at the right")
        pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
        ck(pg.locator('#cmdmenu').is_hidden() and pg.input_value('#input') == ':th', "esc closes the menu only, the line stays")
        pg.fill('#input', ''); pg.type('#input', '/'); pg.wait_for_timeout(100)
        n_all = pg.locator('#cmdmenu .cmd').count()
        ck(n_all == 5 and pg.locator('#cmdmenu .cmd').first.inner_text().startswith('/'), f"/ lists every command, the model's own (/) first ({n_all})")
        pg.keyboard.press('ArrowDown'); pg.keyboard.press('Tab'); pg.wait_for_timeout(100)
        ck(pg.input_value('#input') == '/compact', f"arrows move, tab completes the picked one ({pg.input_value('#input')!r})")
        pg.fill('#input', ''); pg.type('#input', ':na'); pg.keyboard.press('Tab'); pg.wait_for_timeout(100)
        ck(pg.input_value('#input') == ':name ', "a command that takes an argument completes with a space after it")
        pg.fill('#input', ''); pg.type('#input', ':hel'); pg.keyboard.press('Enter'); pg.wait_for_timeout(1500)
        ck(":help" in pg.inner_text('#log') and pg.input_value('#input') == '', "enter on a part of a command runs the picked one")
        idle(pg)
        pg.fill('#input', 'hey'); pg.click('#send')
        pg.wait_for_selector('.turn.model', timeout=20000)
        ck(len(pg.inner_text('.turn.model')) > 0, "a plain turn gets a reply")
        fb = pg.evaluate("[$('form').getBoundingClientRect().bottom, innerHeight]")
        ck(pg.locator('body.landing').count() == 0 and not pg.locator('#greet').is_visible() and fb[1] - fb[0] < 40,
           f"once the chat starts the composer is at the foot and the greeting gone ({fb})")
        if pg.evaluate("typeof speechSynthesis") != "undefined":
            say = pg.locator('.turn.model .say').first
            say.click(); pg.wait_for_timeout(200)
            on = pg.locator('.turn.model .say.on').count()
            on_name = say.get_attribute('aria-label')
            say.click(); pg.wait_for_timeout(200)
            ck(on == 1 and pg.locator('.turn.model .say.on').count() == 0, "each reply has a read-aloud button; a second tap stops it")
            # its title turned to "stop reading" and its spoken name stayed "read aloud" (12-21)
            ck(on_name == 'stop reading' and say.get_attribute('aria-label') == 'read aloud',
               f"VoiceOver hears what the read-aloud button will do: stop while it reads ({on_name!r}, then {say.get_attribute('aria-label')!r})")
            # iOS speaks only from inside the tap: an await before speak() (the voice
            # list) left it silent until a second tap (12-01, the user's phone)
            sync = pg.evaluate("""(() => {
                const calls = [], keep = [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance];
                speechSynthesis.speak = (u) => calls.push(u.text);
                speechSynthesis.getVoices = () => [{ name: 'here', lang: navigator.language || 'en-US', localService: true, default: true }];
                window.SpeechSynthesisUtterance = function (t) { this.text = t; };
                const b = document.querySelector('.turn.model .say');
                b.click(); const n = calls.length; b.click();
                [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance] = keep;
                return n;
            })()""")
            ck(sync > 0, f"read aloud starts speaking inside the tap, not after a wait ({sync})")
            # 12-08, the user listening: numbers came out in another language. Only foreign
            # voices on the list took the first of them; no list yet left the language unset
            tongue = pg.evaluate("""(async () => {
                const got = [], keep = [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance];
                window.SpeechSynthesisUtterance = function (t) { this.text = t; };
                speechSynthesis.speak = (u) => got.push([u.lang || '', u.voice ? u.voice.lang : '']);
                const b = document.querySelector('.turn.model .say');
                speechSynthesis.getVoices = () => [{ name: 'a', lang: 'ar-SA', localService: true, default: true }, { name: 'j', lang: 'ja-JP', localService: true }];
                b.click(); const foreign = got.splice(0); b.click();
                speechSynthesis.getVoices = () => [];
                b.click(); await new Promise((r) => setTimeout(r, 1500)); const none = got.splice(0); b.click();
                [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance] = keep;
                const mine = (navigator.language || 'en-US').split('-')[0];
                const ok = (l) => l.length > 0 && l.every(([lang, v]) => lang.split('-')[0] === mine && (!v || v.split('-')[0] === mine));
                return { foreign: ok(foreign), none: ok(none), seen: JSON.stringify([foreign[0], none[0]]) };
            })()""")
            ck(tongue["foreign"], f"read aloud never takes a voice in another language ({tongue['seen']})")
            best = pg.evaluate("""(() => { const l = (navigator.language || 'en-US'), b = l.split('-')[0];
                const v = (name, lang, d) => ({ name, lang, localService: true, default: !!d, voiceURI: '' });
                const small = v('small', l, 1), enh = v('Ava (Enhanced)', l), prem = v('Zoe (Premium)', b + '-ZZ'), other = v('Kyoko (Premium)', 'xx-XX');
                const n = (list) => (voice.pick(list) || {}).name;
                return [n([small, enh, other]), n([small, enh, prem, other]), n([other, v('first', l), small])].join(' / '); })()""")
            ck(best == 'Ava (Enhanced) / Zoe (Premium) / small', f"read aloud takes the best voice installed in your language, else the device's own ({best})")
            ck(tongue["none"], f"read aloud says its language before the voice list has loaded ({tongue['seen']})")
            # 12-07, the phone: a turn came in pieces and each had to be played on its own.
            # The button is under each reply; a tap reads from there on, and what the turn
            # says while it reads joins, until the turn ends
            run = pg.evaluate("""(async () => {
                const calls = [], keep = [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance];
                speechSynthesis.speak = (u) => { calls.push(u.text); setTimeout(() => u.onend && u.onend(), 5); };
                speechSynthesis.getVoices = () => [{ name: 'here', lang: navigator.language || 'en-US', localService: true, default: true }];
                window.SpeechSynthesisUtterance = function (t) { this.text = t; };
                const wait = (ms) => new Promise((r) => setTimeout(r, ms));
                const msg = (t) => esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', text: t }) });
                const before = log.children.length;   /* its rows go again after: later checks count the chat's */
                setBusy(true);
                msg('First piece.');
                esMessage({ data: JSON.stringify({ type: 'tool_start', display: 'read_file a.txt' }) });
                msg('Second piece.');
                const rows = [...document.querySelectorAll('#log .turn.model')].slice(-2);
                const bottom = rows.length === 2 && rows.every((r) => r.lastElementChild.classList.contains('sayrow') && r.lastElementChild.querySelector('.say'))
                    && !document.querySelector('#log .who .say');
                rows[0].querySelector('.say').click();
                await wait(120);
                const first = calls.slice(), waiting = voice.waiting && !!document.querySelector('.say.on');
                msg('Third piece.');
                await wait(120);
                const joined = calls.slice();
                setBusy(false);
                const ended = !voice.from && !voice.waiting && !document.querySelector('.say.on');
                while (log.children.length > before) log.lastElementChild.remove();
                work = null;
                [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance] = keep;
                return { bottom, first, waiting, joined, ended };
            })()""")
            ck(run["bottom"], "read aloud: the button is under each reply, not by its name")
            ck(run["first"] == ["First piece.", "Second piece."], f"read aloud: one tap reads the turn's pieces in order ({run['first']})")
            ck(run["waiting"] and run["joined"] == ["First piece.", "Second piece.", "Third piece."],
               f"read aloud: a reply that comes while it reads is read too ({run['joined']})")
            ck(run["ended"], "read aloud: when the turn ends, so does the run")

            # 12-10, Android: while it reads, the lock screen and the shade show a player
            # with the chat's name. Pause stops the voice (Chrome there cannot pause it),
            # play reads that part again, next and back move a part, stop ends the reading
            mp = pg.evaluate("""(async () => {
                const us = [], acts = {}, ms = navigator.mediaSession;
                const keep = [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance, speechSynthesis.cancel, media.on];
                let cancels = 0;
                speechSynthesis.speak = (u) => us.push(u);
                speechSynthesis.cancel = () => { cancels++; };
                speechSynthesis.getVoices = () => [{ name: 'here', lang: navigator.language || 'en-US', localService: true, default: true }];
                window.SpeechSynthesisUtterance = function (t) { this.text = t; };
                ms.setActionHandler = (a, f) => { acts[a] = f; };
                media.on = true;
                const wait = (ms) => new Promise((r) => setTimeout(r, ms));
                const texts = () => us.map((u) => u.text[0]);
                const before = log.children.length;
                esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', text: 'A part.\\n\\nB part.\\n\\nC part.' }) });
                const row = [...document.querySelectorAll('#log .turn.model')].pop();
                row.querySelector('.say').click();
                await wait(50);
                const shown = ms.metadata && ms.metadata.artist === 'hako' && ms.metadata.title === (currentTitle() || 'reading aloud')
                    && ms.playbackState === 'playing' && ['play', 'pause', 'nexttrack', 'previoustrack', 'stop'].every((a) => typeof acts[a] === 'function');
                const queued = texts().join('');
                us[0].onstart();
                acts.nexttrack(); us[3].onstart();
                const next = texts().join('') === 'ABCBC' && cancels === 1;
                acts.pause();
                const paused = ms.playbackState === 'paused' && cancels === 2 && !!document.querySelector('.say.on');
                acts.play();
                const again = texts().slice(5).join('') === 'BC' && ms.playbackState === 'playing';
                us[5].onstart(); acts.previoustrack();
                const back = texts().slice(7).join('') === 'ABC';
                us[2].onend();                              /* a queue that was stopped ends: the reading goes on */
                const stale = !!document.querySelector('.say.on');
                acts.stop();
                const stopped = !document.querySelector('.say.on') && ms.metadata === null && ms.playbackState === 'none' && acts.play === null;
                while (log.children.length > before) log.lastElementChild.remove();
                [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance, speechSynthesis.cancel, media.on] = keep;
                delete ms.setActionHandler;
                return { shown, queued, next, paused, again, back, stale, stopped, seen: texts().join('') };
            })()""")
            ck(mp["shown"] and mp["queued"] == "ABC", f"read aloud on Android: a player with the chat's name, every button wired ({mp})")
            ck(mp["next"] and mp["back"], f"read aloud on Android: next and back move a part ({mp['seen']})")
            ck(mp["paused"] and mp["again"], f"read aloud on Android: pause stops the voice, play reads that part again ({mp['seen']})")
            ck(mp["stale"] and mp["stopped"], "read aloud on Android: a stopped queue's end is ignored; stop ends the reading and the player")

        # 12-07, the phone: a way back to the newest from up the chat; an app edge in the
        # page's own color; a picture behind the chat that shows, and a GIF that moves
        tb = pg.evaluate("""(async () => {
            const wait = (ms) => new Promise((r) => setTimeout(r, ms));
            const before = log.children.length, b = document.getElementById('tobottom');
            if (!b) return { atEnd: false, up: false, lit: false, down: false };
            for (let i = 0; i < 30; i++) esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', text: 'line ' + i + '\\n\\nmore words to fill the chat' }) });
            await wait(100);
            const atEnd = !b.classList.contains('show');
            log.scrollTop = 0; log.dispatchEvent(new Event('scroll')); await wait(250);
            const up = b.classList.contains('show') && !b.classList.contains('new');
            esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', text: 'one more' }) }); await wait(100);
            const lit = b.classList.contains('new');
            b.click(); await wait(900);
            const down = log.scrollHeight - log.scrollTop - log.clientHeight < 40 && !b.classList.contains('show') && follow;
            while (log.children.length > before) log.lastElementChild.remove();
            return { atEnd, up, lit, down };
        })()""")
        ck(tb["atEnd"] and tb["up"], f"to the newest: no button at the bottom, one once scrolled up ({tb})")
        ck(tb["lit"], "to the newest: it lights when more comes in below")
        ck(tb["down"], "to the newest: a tap goes down and follows again")
        ring = pg.evaluate("""(() => {
            const cs = getComputedStyle(document.getElementById('tobottom')), b2 = document.getElementById('tobottom').getBoundingClientRect();
            const x = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d');      /* as painted: a color can be a mix, and see-through */
            const rgb = (c) => { for (const k of [getComputedStyle(document.body).backgroundColor, c]) { x.fillStyle = k; x.fillRect(0, 0, 1, 1); } return [...x.getImageData(0, 0, 1, 1).data].slice(0, 3); };
            const lum = (c) => { const [r, g, b] = rgb(c).map((v) => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * r + .7152 * g + .0722 * b; };
            const a = lum(cs.color), b = lum(cs.backgroundColor);
            return [Math.round((Math.max(a, b) + .05) / (Math.min(a, b) + .05) * 10) / 10, b2 && b2.width];
        })()""")
        ck(ring[0] >= 4.5 and ring[1] >= 34, f"to the newest: its arrow stands out (contrast {ring[0]}, {ring[1]} px wide)")
        # 12-09, an idea from the field (OpenCode's find in session): on a phone, the way
        # back to a line said an hour ago
        fd = pg.evaluate("""(async () => {
            const wait = (ms) => new Promise((r) => setTimeout(r, ms));
            const before = log.children.length, btn = document.getElementById('find-btn');
            if (!btn) return { ok: false };
            for (let i = 0; i < 24; i++) esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', text: (i % 6 === 0 ? 'the walrus said hello ' : 'filler words ') + i + '\\n\\nmore lines to fill the chat' }) });
            await wait(150);
            log.scrollTop = log.scrollHeight; log.dispatchEvent(new Event('scroll')); await wait(100);
            btn.click(); await wait(50);
            const f = document.getElementById('find');
            const bar = !document.getElementById('findbar').hidden && document.activeElement === f && document.querySelector('header').classList.contains('finding');
            f.value = 'Walrus'; f.dispatchEvent(new Event('input')); await wait(300);
            const count = document.getElementById('fcount').textContent;
            const inView = (r) => { const b = r.getBoundingClientRect(), lb = log.getBoundingClientRect(); return !!r && b.top >= lb.top && b.bottom <= lb.bottom; };
            const newest = finder.at === finder.hits.length - 1 && inView(finder.hits[finder.at]);
            f.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await wait(100);
            const older = document.getElementById('fcount').textContent;
            document.getElementById('find-up').click(); document.getElementById('find-up').click(); await wait(100);
            const far = document.getElementById('fcount').textContent === '1 of 4' && inView(finder.hits[finder.at]) && !follow;
            const painted = !window.CSS || !CSS.highlights || (!!CSS.highlights.get('find') && CSS.highlights.get('find').size === finder.hits.length);
            const untouched = !log.querySelector('mark') && log.textContent.includes('the walrus said hello 6');
            f.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await wait(50);
            const closed = document.getElementById('findbar').hidden && !document.querySelector('header').classList.contains('finding')
                && (!window.CSS || !CSS.highlights || CSS.highlights.get('find').size === 0);
            while (log.children.length > before) log.lastElementChild.remove();
            return { ok: true, bar, count, newest, older, far, painted, untouched, closed };
        })()""")
        ck(fd["ok"] and fd["bar"] and fd["count"] == "4 of 4" and fd["newest"], f"find in this chat: the header turns into a find bar, counts the matches (any case), shows the newest ({fd})")
        ck(fd.get("older") == "3 of 4" and fd.get("far"), "find in this chat: enter and the up arrow step back to older matches, each brought into view")
        ck(fd.get("painted") and fd.get("untouched") and fd.get("closed"), "find in this chat: matches are painted over the chat, never written into it, and esc clears them")
        ck(pg.evaluate("getComputedStyle(document.documentElement).backgroundColor === getComputedStyle(document.body).backgroundColor"),
           "the page's root wears its ground, so no host color shows at an edge")
        with pg.expect_file_chooser() as fc:
            pg.evaluate("pickBackdropImage()")
        gif = os.path.join(W, "wall.gif")
        one = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")
        pad = b"\x21\xfe" + (b"\xff" + b"x" * 255) * 13600 + b"\x00"    # a comment block: 3.5 MB, past the old 2 MB keep (12-10)
        open(gif, "wb").write(one[:19] + pad + one[19:])
        fc.value.set_files(gif); pg.wait_for_timeout(1200)
        kept = lambda: pg.evaluate("""(async () => { const v = await mediaGet('backdrop').catch(() => null);
            const img = getComputedStyle(document.getElementById('backdrop')).getPropertyValue('--bd-img').trim();
            return [v ? v.type : '', v ? v.buf.byteLength : 0, img.slice(0, 10)]; })()""")
        k = kept()
        ck(k[0] == "image/gif" and k[1] > 3.4e6 and k[2] == 'url("blob:',
           "a 3.5 MB GIF behind the chat is kept as the file it is, so it moves (%s)" % k)
        f = pg.evaluate("getComputedStyle(document.getElementById('backdrop'), '::before').filter + ' ' + getComputedStyle(document.getElementById('backdrop'), '::before').opacity")
        ck("grayscale" not in f and float(f.split()[-1]) >= .45, f"a picture behind the chat shows in its own colors ({f})")
        pg.reload(); pg.wait_for_timeout(1500); k = kept()
        ck(k[0] == "image/gif" and k[2] == 'url("blob:', "and it is still there after a reload (%s)" % k)
        # the iPhone app picks it natively (a page's picker hands over a still JPEG of a GIF)
        pg.evaluate("""(b64) => { window.webkit = { messageHandlers: { pick: { postMessage: () => setTimeout(() => window.hakoPicked(b64, 'image/gif'), 50) } } }; pickBackdropImage(); }""",
                    base64.b64encode(one[:19] + pad[:200000] + b"\x00" + one[19:]).decode())
        pg.wait_for_timeout(1200); k = kept()
        ck(k[0] == "image/gif" and 1e5 < k[1] < 3e5 and k[2] == 'url("blob:', "the app's own picker hands its GIF over whole (%s)" % k)
        # 12-10, the user's phone: its picture was still the one an older page kept as a data URL
        # in localStorage (the file store empty), megabytes of text in a CSS property, and the
        # GIF looked still. On start it moves into the file store and shows through a blob: URL
        pg.evaluate("""async (b64) => { await mediaPut('backdrop', null); setBackdropFile(null);
            localStorage.setItem('hako-backdrop', 'data:image/gif;base64,' + b64); settings.backdrop = 'image'; saveSettings(); }""",
                    base64.b64encode(one[:19] + pad[:300000] + b"\x00" + one[19:]).decode())
        pg.reload(); pg.wait_for_timeout(1800); k = kept()
        old = pg.evaluate("localStorage.getItem('hako-backdrop')")
        ck(k[0] == "image/gif" and 2e5 < k[1] < 4e5 and k[2] == 'url("blob:' and old is None,
           "a picture an older page kept as text moves into the file store on start and shows as a file (%s, left in localStorage: %s)" % (k, old is not None))
        pg.evaluate("delete window.webkit; mediaPut('backdrop', null); setBackdropFile(null); settings.backdrop = 'none'; saveSettings(); paintBackdrop()")
        # a reply still streaming wore "hako", then its hako's name once done (12-01)
        idle(pg); pg.fill('#input', 'DRIP please'); pg.click('#send')
        pg.wait_for_selector('.turn.model.live', timeout=20000)
        lw = pg.evaluate("(() => { const w = document.querySelector('.turn.model.live .who'); return w ? w.textContent.trim() : ''; })()")
        pg.wait_for_function("!document.querySelector('.turn.model.live')", timeout=30000); pg.wait_for_timeout(500)
        fw = pg.evaluate("(() => { const m = [...document.querySelectorAll('.turn.model .who')].pop(); return m ? m.textContent.trim() : ''; })()")
        ck(lw and lw == fw, f"a reply streaming in wears the name it ends with ({lw!r} then {fw!r})")
        # 12-11, the user: "bubbles are the way to go ... so you can really tell what's yours".
        # The desktop drew your line as a labelled box (YOU, 12 px corners); a bubble now, as on a phone
        ub = pg.evaluate("""(() => { const u = [...document.querySelectorAll('#log .turn.user:not(.peer)')].pop(), cs = getComputedStyle(u);
            return [parseFloat(cs.borderTopLeftRadius) >= 16 && parseFloat(cs.borderBottomRightRadius) < 10, !u.querySelector('.who').offsetParent,
                    cs.backgroundColor !== getComputedStyle(document.body).backgroundColor && cs.backgroundColor !== 'rgba(0, 0, 0, 0)',
                    (() => { const L = u.parentElement, r = L.getBoundingClientRect().right - parseFloat(getComputedStyle(L).paddingRight); return u.getBoundingClientRect().right > r - 8; })()]; })()""")
        ck(ub == [True, True, True, True], f"[desktop] your line is a filled bubble at the right with no label {ub}")
        ck("sho" in pg.inner_text('#cmodel') and pg.inner_text('#cmode').strip() == 'ask' and pg.inner_text('#tsub').strip() == os.path.basename(PROJ),
           f"in the composer the model and the mode, under the chat's name its folder ({pg.inner_text('#cmodel')!r}, {pg.inner_text('#cmode')!r}, {pg.inner_text('#tsub')!r})")
        pg.wait_for_timeout(800)
        idle(pg); pg.fill('#input', 'TOOL please'); pg.click('#send')
        pg.wait_for_selector('.ask .row button', timeout=20000)
        ck(True, "a tool-approval box appears in ask mode")
        pg.click('.ask .row button.primary')
        pg.wait_for_selector('.tool.result', state='attached', timeout=20000)
        pg.click('.work .whead >> nth=-1')            # folded with the turn's other steps: open it
        ck("alpha.txt" in pg.inner_text('.tool.result'), "the tool's OUTPUT is shown, not just its name")
        pg.wait_for_selector('.turn.model li code', timeout=20000)
        ck(pg.locator('.turn.model li code').count() >= 3 and '`' not in pg.inner_text('.turn.model >> nth=-1'),
           "a reply's markdown renders: the list is a list, `code` is code, no stray backticks")
        pg.wait_for_timeout(1000)
        idle(pg)
        # 12-04 (the app): a chat opened from the list read as another app (arrows, an "end of
        # saved history" line), and every reply in it wore the provider on now
        pg.evaluate("() => { resumeSession(state.session); }"); pg.wait_for_timeout(2500)
        hv = pg.evaluate("""(() => ({ work: document.querySelectorAll('#log .work').length,
            endline: document.querySelector('#log').textContent.includes('end of saved history'),
            marks: [...document.querySelectorAll('#log .turn.model .who .av')].map((v) => v.dataset.provider || '') }))()""")
        ck(hv['work'] >= 1 and not hv['endline'], "a chat opened from the list is drawn as it ran: its steps fold and open, no end-of-history line (%r)" % hv)
        ck(hv['marks'] and all(m == 'mithraeum' for m in hv['marks']), "and each reply wears the provider that wrote it (%r)" % hv['marks'])
        # 12-21: a chat seen in this page is back on screen at once when switched to, and the
        # replay takes its place in one go: no empty screen for a round trip, no doubled rows
        n0 = pg.evaluate("document.querySelectorAll('#log .turn').length")
        slow('/api/history', 1500)
        pg.evaluate("() => { resumeSession(state.session); }"); pg.wait_for_timeout(150)
        n1 = pg.evaluate("document.querySelectorAll('#log .turn').length")
        pg.wait_for_timeout(2600); fast()
        n2 = pg.evaluate("document.querySelectorAll('#log .turn').length")
        ck(n0 > 0 and n1 == n0, "a chat seen in this page is back on screen at once when switched to (%d rows, %d at 150 ms)" % (n0, n1))
        ck(n2 == n0, "and its replay takes its place, no row doubled (%d after)" % n2)
        # and its history is asked for as the switch starts, beside the :resume, once: not a
        # round trip after it (a copy one row short, the "resumed" line, is the same chat)
        slow('/api/slash', 1500)
        pg.evaluate("""() => { const f = window.fetch, t0 = performance.now(); window.__hq = [];
            window.fetch = (u, o) => { if (String(u).includes('/api/history')) window.__hq.push(Math.round(performance.now() - t0)); return f(u, o); };
            resumeSession(state.session); }""")
        pg.wait_for_timeout(2800); fast()
        hq = pg.evaluate("window.__hq"); n3 = pg.evaluate("document.querySelectorAll('#log .turn').length")
        ck(len(hq) == 1 and hq[0] < 100 and n3 == n0, "a switch asks for its chat's history as it starts, once (%r, %d rows)" % (hq, n3))
        # a chat's replay that lands after the page switched on to another chat is not drawn
        # into that one (two quick taps: the first chat's rows came in over the second's)
        slow('/api/history', 600)
        lr = pg.evaluate("""async () => { const s0 = state.session, n = log.querySelectorAll('.turn').length;
            const p = renderHistory(s0); state.session = 'switched-away'; await p; state.session = s0;
            return [n, log.querySelectorAll('.turn').length]; }""")
        fast()
        ck(lr[0] > 0 and lr[0] == lr[1], "a chat's replay that lands after a switch away is not drawn there (%r rows before and after)" % lr)
        pm = pg.evaluate("""(() => { esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', text: 'from claude', provider: 'anthropic', model: 'claude-haiku-5-5' }) });
            const v = [...document.querySelectorAll('#log .turn.model .who .av')].pop(); return [v.dataset.mark || '', v.parentNode.textContent.trim()]; })()""")
        ck(pm[0] == 'anthropic' and pm[1].lower().startswith('claude'), "a reply from another provider wears its mark and name, not the current one's (%r)" % pm)
        lg = pg.evaluate("""(() => { const v = avatar('gpt'); return v.dataset.mark || ''; })()""")
        ck(lg == 'openai', "a reply logged before replies said their provider takes its mark from its name (%r)" % lg)
        pg.evaluate("esMessage({ data: JSON.stringify({ type: 'done' }) })"); idle(pg)
        upl = W + "/up.txt"; open(upl, "w").write("uploaded\n")
        with pg.expect_file_chooser() as fc: pg.click('#attach')
        fc.value.set_files(upl)
        pg.wait_for_timeout(400)
        pg.fill('#input', 'here is a file'); pg.click('#send'); pg.wait_for_timeout(2500)
        ck(os.path.exists(PROJ + "/up.txt"), "an attached file lands in the project")
        pg.fill('#input', ''); pg.focus('#input'); pg.keyboard.press('ArrowUp')
        first = pg.input_value('#input'); pg.keyboard.press('ArrowUp'); second = pg.input_value('#input')
        pg.keyboard.press('ArrowDown'); pg.keyboard.press('ArrowDown')
        ck(first.startswith('here is a file') and second == 'TOOL please' and pg.input_value('#input') == '',
           f"up/down walk what was sent and come back to the empty draft ({first!r}, {second!r})")
        idle(pg)
        open(upl, "w").write("second\n")
        with pg.expect_file_chooser() as fc: pg.click('#attach')
        fc.value.set_files(upl); pg.wait_for_timeout(300)
        pg.fill('#input', 'again'); pg.click('#send'); pg.wait_for_timeout(2500)
        ck(open(PROJ + "/up.txt").read() == "uploaded\n" and len([f for f in os.listdir(PROJ) if f.startswith("up")]) == 2,
           f"a second upload of the same name does not overwrite ({sorted(os.listdir(PROJ))})")
        idle(pg)
        pg.fill('#input', ':model'); pg.click('#send'); pg.wait_for_timeout(1200)
        ck(pg.locator('.modal').count() == 1 and "hako-sho" in pg.inner_text('.modal'),
           ":model opens the model picker, listing the installed model")
        pg.locator('.modal button', has_text='close').first.click(); pg.wait_for_timeout(400)
        ck(pg.locator('#btn-settings').count() == 0, "settings left the menu's rows")
        pg.click('#acct-btn'); pg.wait_for_timeout(200)
        ck(pg.locator('.modal h2').all_inner_texts() == ['settings'] and pg.locator('.modal .body > .opt').first.evaluate("(e) => e.classList.contains('me')"),
           "you, at the foot of the menu, opens settings, and you are its first row")
        pg.wait_for_timeout(300)
        tiles = pg.locator('.modal .tile')
        ck(tiles.count() == 20 and tiles.nth(0).get_attribute('data-theme') == 'mithraeum' and tiles.nth(1).get_attribute('data-theme') == 'terminal'
           and pg.locator('.modal .grouplabel', has_text='light or dark').count() == 1,
           f"settings show mithraeum first, terminal next, 20 themes as previews, then light or dark ({tiles.count()})")
        before = pg.inner_text('#log')
        for t in ('nord', 'washi', 'gruvbox'):
            pg.locator(f'.modal .tile[data-theme="{t}"]').click(); pg.wait_for_timeout(250)
        ck(pg.locator('.modal').count() == 1 and pg.locator('.modal .tile.sel').get_attribute('data-theme') == 'gruvbox'
           and pg.locator('.modal .tile.sel').count() == 1,
           "tapping themes previews them in place, settings stays open, one marked")
        # compact: light or dark, a background and an indicator are each one line of choices; grain and voice are switches
        pg.locator('.modal .seg button[data-k="dark"]').click(); pg.wait_for_timeout(150)
        ck(pg.evaluate("settings.appearance") == 'dark' and pg.locator('.modal .seg button.sel[data-k="dark"]').count() == 1, "light or dark is one line, a tap picks")
        pg.locator('.modal .seg button[data-k="auto"]').click()
        pg.locator('.modal .seg button[data-k="rays"]').click(); pg.wait_for_timeout(150)
        ck(pg.evaluate("$('backdrop').dataset.bg") == 'rays', "a background is one tap")
        pg.locator('.modal .seg button[data-k="none"]').first.click()
        g = pg.locator('.modal .swrow', has_text='paper grain')
        g.click(); pg.wait_for_timeout(100)
        ck(g.get_attribute('aria-checked') == 'false' and not pg.evaluate("document.body.classList.contains('grain')"), "paper grain is a switch")
        g.click()
        pg.locator('.modal .seg button[data-k="moon"]').click()
        ck(pg.evaluate("settings.spinner") == 'moon' and pg.locator('.modal').count() == 1, "the thinking indicator is one tap and settings stays open")
        ck(pg.locator('.modal .stabs').count() == 0 and all(pg.locator(f'.modal [data-pane="{k}"]').is_visible() for k in ("hako", "look", "data"))
           and "sho" in pg.inner_text('.modal [data-pane="hako"]') and "forget settings" in pg.inner_text('.modal [data-pane="data"]'),
           "settings is one page, no tabs: hako with the model, the look, your data with the forget button")
        pg.locator('.modal .seg button[data-k="braille"]').click()
        pg.keyboard.press('Escape'); pg.wait_for_timeout(1200)
        if os.environ.get("DEBUG"):
            import difflib; a = pg.inner_text('#log')
            print("META:", pg.inner_text('#meta'), len(before), len(a), list(difflib.unified_diff(before.splitlines(), a.splitlines(), lineterm=""))[:14])
        ck(pg.inner_text('#log') == before and "theme: gruvbox" in (pg.text_content('#meta') + pg.inner_text('#tsub')),
           "closing settings says the theme in the status line, nothing in the chat")
        sess = os.popen(f"cat {HOME}/.hako/projects/*/sessions/*.jsonl 2>/dev/null").read()
        ck("theme:" not in sess, "and nothing about the theme in the session log")
        # the rc's own theme (state.theme), a custom one in slots, indicators, a session name
        pg.evaluate("takeState({ theme: 'nord' })"); pg.wait_for_timeout(100)
        ck(bg() == "rgb(46, 52, 64)", f"the rc's theme from state is applied ({bg()})")
        pg.evaluate("takeState({ theme: 'mine', theme_slots: { bg: '#101820', fg: '#f2aa4c', accent: '#f2aa4c', err: '#ff5555' } })"); pg.wait_for_timeout(100)
        ck(bg() == "rgb(16, 24, 32)", f"and a custom rc theme renders from its slots ({bg()})")
        pg.evaluate("takeState({ remote: 1, update: { current: '0.2.10', latest: '0.2.11' } })"); pg.wait_for_timeout(100)
        ck("remote" in pg.inner_text('#ind') and "0.2.11" in pg.inner_text('#ind'), f"remote and an update show quietly in the header ({pg.inner_text('#ind')!r})")
        pg.evaluate("takeState({ theme: 'gruvbox', theme_slots: null, remote: 0, update: null })")
        # 11-04 on the phone: every tap on the chat already open resumed it again (a "resumed" line each time on the desktop)
        sent = []; on_req = lambda q: sent.append(q.post_data or '') if q.url.endswith('/api/slash') else None
        pg.on('request', on_req)
        cur = pg.locator('#sessions .sess.cur')
        if cur.count(): cur.first.click(); pg.wait_for_timeout(400)
        pg.remove_listener('request', on_req)
        ck(cur.count() and not any(':resume' in x for x in sent) and pg.locator('#log .turn.user').count(),
           f"tapping the chat that is already open just shows it, no :resume ({sent}, {cur.count()}, {pg.locator('#log .turn.user').count()})")
        pg.locator('#sessions .sessrow').first.hover(); pg.locator('#sessions .sessrow .act.more').first.click(); pg.wait_for_timeout(200)
        pg.locator('.pop button', has_text='rename').click(); pg.wait_for_timeout(300)
        pg.fill('.modal input', 'pong night'); pg.keyboard.press('Enter'); pg.wait_for_timeout(1500)
        state_file = os.popen(f"cat {HOME}/.hako/projects/*/state 2>/dev/null").read()
        echoed = pg.locator('.turn.user', has_text=':name').count() + pg.locator('.turn.system', has_text='chat named').count()
        ck(pg.inner_text('#title') == 'pong night' and not echoed and "pong night" in pg.inner_text('#sessions')
           and "session_name=pong night" in state_file,
           f"rename on the open session names it through hako (:name), quietly; header and list show it ({pg.inner_text('#title')!r}, echoed {echoed})")
        # pin, archive, view all: kept by hako beside the chat, so another device sees them
        n0 = pg.locator('#sessions .sessrow').count()
        pg.locator('#sessions .sessrow').first.hover(); pg.locator('#sessions .sessrow .act.more').first.click(); pg.wait_for_timeout(150)
        pg.locator('.pop button', has_text='pin').click(); pg.wait_for_timeout(200)
        ck(not pg.locator('#pinned-wrap').is_hidden() and "pong night" in pg.inner_text('#pinned') and "pong night" not in pg.inner_text('#sessions'),
           "pin moves a chat up into pinned, out of recents")
        marks = os.popen(f"cat {HOME}/.hako/projects/*/sessions/*.mark 2>/dev/null").read()
        other = b.new_page(viewport=vp); other.goto(U); other.wait_for_timeout(1500)
        ck(marks.strip() == "pinned" and "pong night" in other.inner_text('#pinned') and pg.evaluate("settings.pins.length") == 0,
           f"hako keeps the pin (a .mark sidecar, not this browser), and a fresh browser sees it ({marks.strip()!r})")
        other.close()
        pg.locator('#pinned .sessrow').first.hover(); pg.locator('#pinned .sessrow .act.more').first.click(); pg.wait_for_timeout(150)
        pg.locator('.pop button', has_text='archive').click(); pg.wait_for_timeout(200)
        ck(pg.locator('#pinned-wrap').is_hidden() and "pong night" not in pg.inner_text('#sessions') and not pg.locator('#btn-all').is_hidden(),
           "archive tucks it away (unpinned) and view all appears")
        pg.click('#btn-all'); pg.wait_for_timeout(300)
        pg.locator('.modal .tabs button', has_text='archived').click(); pg.wait_for_timeout(150)
        ck("pong night" in pg.inner_text('.modal .sessions') and "archived 1" in pg.inner_text('.modal .tabs'),
           "view all shows it under archived")
        pg.locator('.modal .sessrow').first.hover(); pg.locator('.modal .sessrow .act.more').first.click(); pg.wait_for_timeout(150)
        pg.locator('.pop button', has_text='unarchive').click(); pg.wait_for_timeout(150)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
        ck("pong night" in pg.inner_text('#sessions') and pg.locator('#sessions .sessrow').count() == n0,
           "unarchive brings it back to recents")
        # profile: a name, and a picture that never leaves the browser
        pg.click('#acct-btn'); pg.locator('.modal .body > .opt.me').click(); pg.wait_for_timeout(200)
        pg.fill('.modal .profile input:not([type=file])', 'Zach'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
        ck("Zach" in pg.inner_text('#acct') and pg.inner_text('#acct .avatar').lower() == "z", "a name in profile shows at the foot, its first letter as the face")
        px = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='
        pg.click('#acct-btn'); pg.locator('.modal .body > .opt.me').click(); pg.wait_for_timeout(200)
        pg.set_input_files('.modal .profile input[type=file]', files=[{"name": "me.png", "mimeType": "image/png", "buffer": __import__('base64').b64decode(px)}])
        pg.wait_for_timeout(400); pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
        av = pg.evaluate("settings.avatar")
        ck(av.startswith("data:image/jpeg") and "url(" in pg.evaluate("$('acct').querySelector('.avatar').style.backgroundImage")
           and not any(f.startswith('me') for f in os.listdir(PROJ)),
           f"a picture is cut down to a small jpeg kept in settings, shown at the foot, nothing written to the folder ({len(av)} chars)")
        # a pasted screenshot: a chip on the tray, then [image #N] in the message and the bytes in hako's images dir
        pg.evaluate("""(() => { const px = atob('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==');
            const dt = new DataTransfer(); dt.items.add(new File([Uint8Array.from(px, (c) => c.charCodeAt(0))], 'image.png', { type: 'image/png' }));
            $('input').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); })()""")
        pg.wait_for_timeout(300)
        ck(pg.evaluate("(() => { const c = document.querySelector('#tray .chip.pic'); return !!c && c.style.backgroundImage.startsWith('url(\"blob:') && c.textContent.includes('pasted-'); })()"), "a pasted image is on the tray as the picture it is")
        rmn = pg.get_attribute('#tray .rm', 'aria-label') or ''
        ck(rmn.startswith('remove pasted-'), f"its × names what it removes to VoiceOver ({rmn!r})")
        pg.fill('#input', 'what is this'); pg.click('#send'); pg.wait_for_timeout(2500)
        imgs = os.popen(f"ls {HOME}/.hako/projects/*/images/ 2>/dev/null").read().split()
        ck("what is this [image #1]" in pg.inner_text('#log') and any(i.endswith("-1.png") for i in imgs) and not pg.inner_text('#tray').strip(),
           "sending it gives the message [image #1], keeps the png in hako's images dir, and clears the tray (%s)" % imgs)
        ck(not os.path.exists(PROJ + "/image.png") and not any(f.startswith("pasted-") for f in os.listdir(PROJ)),
           "and puts nothing in the project folder")
        # 12-08, the user walking: listen while looking at something else. In the iPhone app
        # the phone's own speech reads (the app's "say" handler), handed the rest of the chat at once
        nat = b.new_page(viewport=vp)
        nat.add_init_script("window.__said = []; window.webkit = { messageHandlers: { say: { postMessage: (m) => window.__said.push(JSON.parse(JSON.stringify(m))) } } };")
        nat.goto(U); nat.wait_for_timeout(1500)
        nv = nat.evaluate("""(async () => {
            const before = log.children.length;
            for (const t of ['first reply here', 'second reply here', 'third one']) esMessage({ data: JSON.stringify({ type: 'message', role: 'ai', text: t }) });
            await new Promise((r) => setTimeout(r, 100));
            const rows = [...log.children].slice(before).filter((c) => c.querySelector('.sayrow .say'));
            if (rows.length < 3) return { n: rows.length };
            window.__said.length = 0;
            rows[0].querySelector('.sayrow .say').click();
            const said = window.__said.slice(), all = said[0] ? said[0].parts.join(' ') : '';
            const one = said.length === 1 && said[0].op === 'say' && all.includes('first reply') && all.includes('third one') && !!said[0].lang;
            const on = !!voice.btn;
            if (window.hakoSaid) window.hakoSaid(said[0] ? said[0].gen : -1);
            const ended = !voice.btn;
            rows[1].querySelector('.sayrow .say').click(); rows[1].querySelector('.sayrow .say').click();
            const stopped = window.__said.length > 1 && window.__said[window.__said.length - 1].op === 'stop';
            return { one, on, ended, stopped, n: said.length };
        })()""")
        nat.close()
        ck(nv.get('one') and nv.get('on'), f"in the app, read aloud hands the phone the rest of the chat in one go ({nv})")
        ck(nv.get('ended') and nv.get('stopped'), "the app says when it is done reading, and a second tap stops it")
        # 12-08, the user: "jump back into exactly where you were". A reload (the app's restart)
        # came back at the bottom
        pg.set_viewport_size({'width': vp['width'], 'height': 420}); pg.wait_for_timeout(400)
        p0 = pg.evaluate("""(() => { const l = log; if (l.scrollHeight - l.clientHeight < 200) return null;
            l.scrollTop = Math.round((l.scrollHeight - l.clientHeight) / 3); l.dispatchEvent(new Event('scroll'));
            const t = l.getBoundingClientRect().top, a = [...l.children].find((c) => c.getBoundingClientRect().bottom > t + 1);
            return { text: a.textContent.slice(0, 60), off: Math.round(t - a.getBoundingClientRect().top) }; })()""")
        pg.wait_for_timeout(700)
        pg.reload(); pg.wait_for_timeout(2500)
        p1 = pg.evaluate("""(() => { const l = log, t = l.getBoundingClientRect().top, a = [...l.children].find((c) => c.getBoundingClientRect().bottom > t + 1);
            return { text: a ? a.textContent.slice(0, 60) : '', off: a ? Math.round(t - a.getBoundingClientRect().top) : -1,
                bottom: l.scrollHeight - l.scrollTop - l.clientHeight < 40 }; })()""")
        ck(bool(p0) and p1['text'] == p0['text'] and abs(p1['off'] - p0['off']) < 4 and not p1['bottom'],
           f"a reload comes back on the line being read, not at the bottom ({p0} {p1})")
        pg.set_viewport_size(vp); pg.wait_for_timeout(300)
        # 12-08, the user: back in the app the chat blinked, dropped to the bottom, and reading
        # stopped. A reconnect replays into a chat out of sight, swapped in on the same line
        if pg.evaluate("typeof speechSynthesis") != "undefined":
            rc = pg.evaluate("""(async () => {
                const wait = (ms) => new Promise((r) => setTimeout(r, ms)), shown = () => document.getElementById('log');
                const msgs = []; for (let i = 0; i < 24; i++) msgs.push(JSON.stringify({ type: 'message', role: 'ai', text: 'row ' + i + ' of the reconnect\\n\\nwords to make it tall' }));
                for (const d of msgs) esMessage({ data: d });
                await wait(300);
                const find = () => [...shown().children].find((c) => c.textContent.includes('row 8 of the reconnect'));
                const a = find();
                shown().scrollTop += a.getBoundingClientRect().top - shown().getBoundingClientRect().top + 10;
                shown().dispatchEvent(new Event('scroll')); await wait(100);
                const at0 = a.getBoundingClientRect().top - shown().getBoundingClientRect().top;
                const keep = [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance, speechSynthesis.cancel];
                let cancelled = 0;
                speechSynthesis.speak = () => {}; speechSynthesis.cancel = () => { cancelled++; };
                speechSynthesis.getVoices = () => [{ name: 'here', lang: navigator.language || 'en-US', localService: true, default: true }];
                window.SpeechSynthesisUtterance = function (t) { this.text = t; };
                a.querySelector('.sayrow .say').click(); cancelled = 0;
                esOpen();
                const kept = shown().children.length > 20;
                for (const d of msgs) esIncoming({ data: d });          /* no first word: an older hako, which replays */
                await wait(600);
                const b = find(), at1 = b ? b.getBoundingClientRect().top - shown().getBoundingClientRect().top : 1e9;
                const reading = !!voice.btn && voice.btn.isConnected && cancelled === 0;
                voice.stop();
                [speechSynthesis.speak, speechSynthesis.getVoices, window.SpeechSynthesisUtterance, speechSynthesis.cancel] = keep;
                return { kept, same: !!b && b !== a && Math.abs(at1 - at0) < 3, at0: Math.round(at0), at1: Math.round(at1), reading };
            })()""")
            ck(rc['kept'], f"a reconnect keeps the chat up while it catches up, no blink ({rc})")
            ck(rc['same'], "and swaps the caught-up chat in on the same line")
            ck(rc['reading'], "and reading aloud goes on through it")
        ck(not errs, f"no JS errors through the whole session {errs[:2]}")
    b.close()
srv.kill()
passed = all(r.startswith("ok") for r in res)
print("\n".join(res)); print("RESULT:", "PASS" if passed else "FAIL")
shutil.rmtree(W, ignore_errors=True)
sys.exit(0 if passed else 1)      # a failed check fails make test (it printed FAIL and exited 0, to 12-21)
