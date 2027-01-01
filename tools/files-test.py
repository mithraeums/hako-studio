#!/usr/bin/env python3
"""Files in the page, against a real `hako --serve` (no model, no network): a file opens as what it
is, code as code, a table as a table, a sound with a play button, a web page at work in a frame that
can reach neither the page nor the network; the files a turn made stand under its reply.

Usage: python3 tools/files-test.py [path/to/hako] [chromium|webkit]"""
import atexit, http.server, json, os, shutil, socket, struct, subprocess, sys, tempfile, threading, time, urllib.request
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("pip install playwright && playwright install chromium")
HERE = os.path.dirname(os.path.realpath(__file__)); R = os.path.dirname(os.path.dirname(HERE))
HAKO = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else R + "/hako-code/hako"
ENGINE = sys.argv[2] if len(sys.argv) > 2 else "chromium"
if not os.path.exists(HAKO): sys.exit("missing hako binary: " + HAKO + " (build hako-code first)")
def port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
res = []
def ck(ok, what): res.append(ok); print("ok  " if ok else "FAIL", what, flush=True)

hits = []                                         # a stand-in for the network: whoever gets here got out
class Spy(http.server.BaseHTTPRequestHandler):
    def do_GET(self): hits.append(self.path); self.send_response(200); self.end_headers(); self.wfile.write(b"x")
    do_POST = do_GET
    def log_message(self, *a): pass
SPY = port(); spy = http.server.ThreadingHTTPServer(("127.0.0.1", SPY), Spy); threading.Thread(target=spy.serve_forever, daemon=True).start()

W = os.path.realpath(tempfile.mkdtemp(prefix="studio-files-")); atexit.register(lambda: shutil.rmtree(W, ignore_errors=True))
HOME, PROJ = W + "/home", W + "/garden"; KEEP = HOME + "/.hako/projects/" + PROJ.replace("/", "-")
os.makedirs(KEEP); os.makedirs(PROJ + "/src"); os.makedirs(PROJ + "/out")
open(HOME + "/.hakorc", "w").write("ai_provider=mithraeum\nshow_splash=0\n"); open(KEEP + "/trust", "w").write("granted=%d\n" % time.time())
def put(name, data): open(PROJ + "/" + name, "wb").write(data if isinstance(data, bytes) else data.encode())
PY = 'import json\n\nLIMIT = 2.5  # degrees\n\ndef frost(t):\n    """true when\n    a night is cold"""\n    return t < LIMIT and "<b>no</b>" != None\n'
put("src/frost.py", PY)
put("src/long.c", "".join("int f%d(void) { return %d; } /* n */\n" % (i, i) for i in range(1, 6001)))
put("seeds.csv", 'seed,bed,euro\n"beet, red",1,2.10\n"say ""hi""",2,11.00\n' + "".join("bean %d,3,1.00\n" % i for i in range(600)))
put("notes.md", "# notes\n\n- water\n\nsee [the code](src/frost.py)\n")
put("rain.wav", b"RIFF" + struct.pack("<I", 36 + 24000) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 8000, 1, 8) + b"data" + struct.pack("<I", 24000) + b"\x80" * 24000)
put("beds.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="80" height="40"><rect width="80" height="40" fill="green"/><script>top.hacked=1</script></svg>')
put("empty.txt", "")
put("data.bin", bytes(range(256)) * 8)
OUT = "http://127.0.0.1:%d" % SPY
put("plan.html", """<!doctype html><style>p{color:rgb(1,2,3)}</style><p id=o>still</p><script>
const o = document.getElementById('o'); let seen = [];
for (const [k, f] of [['page', () => parent.document.title], ['top', () => top.document.body.id], ['kept', () => localStorage.length], ['cookie', () => document.cookie]]) { try { f(); seen.push(k); } catch (e) {} }
o.textContent = 'at work, sees: ' + (seen.join() || 'nothing');
const tries = [() => fetch('%s/fetch').catch(() => 0), () => { new Image().src = '%s/img'; }, () => navigator.sendBeacon('%s/beacon', 'x'), () => { document.body.style.backgroundImage = 'url(%s/css)'; },
  () => document.head.append(Object.assign(document.createElement('script'), { src: '%s/script' })), () => document.body.append(Object.assign(document.createElement('iframe'), { src: '%s/frame' })),
  () => window.open('%s/open'), () => { top.location = '%s/top'; }, () => { const f = document.createElement('form'); f.action = '%s/form'; document.body.append(f); f.submit(); }];
for (const t of tries) try { t(); } catch (e) {}
</script>""".replace("%s", OUT))
put("leave.html", "<p>leaving</p><script>location = '%s/nav?what-it-read'</script>" % OUT)

P = port(); U = "http://127.0.0.1:%d" % P
srv = subprocess.Popen([HAKO, "--serve", "--web", os.path.dirname(HERE), "--port", str(P), "--dir", PROJ], env=dict(os.environ, HOME=HOME, HAKO_UPDATE_CHECK="0"),
                       stdin=subprocess.DEVNULL, stdout=open(W + "/out.txt", "w"), stderr=subprocess.STDOUT)
atexit.register(srv.kill)
for _ in range(80):
    try: urllib.request.urlopen(U, timeout=1).read(1); break
    except Exception: time.sleep(.1)

with sync_playwright() as p:
    b = getattr(p, ENGINE).launch()
    def page(w, h, **k):
        pg = b.new_page(viewport={"width": w, "height": h}, **k); pg.set_default_timeout(6000); pg.errs = []
        pg.on("pageerror", lambda e: pg.errs.append(str(e))); pg.on("dialog", lambda d: (pg.errs.append("asked: " + d.message), d.dismiss()))
        pg.goto(U); pg.wait_for_function("typeof state !== 'undefined' && caps.has('media') && !!state.dir"); return pg
    pg = page(1280, 800, reduced_motion="reduce")
    BODY = ".artv .abody"
    def open_(name, line=0):
        pg.evaluate("([n, l]) => openFile(state.dir + '/' + n, { name: n.split('/').pop() }, l)", [name, line])
        pg.wait_for_function("!!document.querySelector('.artv .abody') && !document.querySelector('.artv .abody').textContent.startsWith('opening')")

    # code as code
    open_("src/frost.py")
    got = pg.evaluate("""() => { const c = document.querySelector('.codev'); if (!c) return null; const has = (w) => { const e = [...c.querySelectorAll('i')].find((x) => x.textContent === w); return e ? e.className : ''; };
        return { rows: c.querySelectorAll('.cl').length, text: [...c.querySelectorAll('.cl')].map((l) => l.textContent.replace(/\\n$/, '')).join('\\n') + '\\n', def: has('def'), num: has('2.5'), note: has('# degrees'), doc: has('    a night is cold\"\"\"') || has('a night is cold\"\"\"'),
            no: getComputedStyle(c.querySelector('.cl'), '::before').content, b: c.querySelectorAll('b').length }; }""")
    ck(got and got["rows"] == 8 and got["text"] == PY and got["b"] == 0, "code opens as code: every line there, letter for letter, its HTML left as text")
    ck(got and len({got["def"], got["num"], got["note"], got["doc"], ""}) == 5 and "counter" in got["no"], f"its words, numbers, notes and strings each have a color, a string over two lines too, and lines are numbered ({got and [got[k] for k in ('def', 'num', 'note', 'doc', 'no')]})")
    cols = pg.evaluate("() => { const c = [...new Set([...document.querySelectorAll('.codev i')].map((e) => e.className))].map((k) => getComputedStyle(document.querySelector('.codev i.' + k)).color); return [c.length, new Set(c).size]; }")
    ck(cols[0] >= 4 and cols[1] >= 3, f"and the colors are told apart ({cols})")
    side = pg.evaluate("() => { const a = document.querySelector('.artv').getBoundingClientRect(), f = $('form').getBoundingClientRect(); return [f.right <= a.left + 1, a.right <= innerWidth, f.width > 300, a.width > 400]; }")
    ck(all(side), f"on a desk it stands beside the chat, both wide enough to use ({side})")
    t0 = time.time(); open_("src/long.c"); took = time.time() - t0
    n = pg.evaluate("[document.querySelectorAll('.codev .cl').length, document.querySelector('.codev').textContent.includes('f6000(')]")
    ck(took < 1.5 and n[0] < 2000 and n[1], f"six thousand lines open at once, only what is near is colored ({took:.2f} s, {n[0]} rows drawn)")
    open_("src/long.c", 4321); pg.wait_for_timeout(150)
    here = pg.evaluate("() => { const h = document.querySelector('.codev .here'), r = h && h.getBoundingClientRect(), b = document.querySelector('.abody').getBoundingClientRect(); return h ? [h.textContent.slice(0, 9), r.top >= b.top && r.bottom <= b.bottom] : null; }")
    ck(here == ["int f4321", True], f"a line that is asked for is marked and in view ({here})")

    open_("plan.html"); pg.click('.artv .aseg button:has-text("code")')
    mix = pg.evaluate("() => { const c = document.querySelector('.codev'), has = (w) => { const e = [...c.querySelectorAll('i')].find((x) => x.textContent === w); return e ? e.className : ''; }; return [has('<script'), has('const'), has('color'), has('for')]; }")
    ck(mix == ["k", "k", "k", "k"], f"a page's own script and style are colored as what they are ({mix})")
    at = lambda o: pg.evaluate("(o) => esMessage({ data: JSON.stringify(o) })", o)
    at({"type": "message", "role": "ai", "text": "So:\n\n```python\nif x:\n    y = '<i>1</i>'  # one\n```\n\n```\nif plain\n```"}); at({"type": "done"})
    blk = pg.evaluate("[...document.querySelectorAll('#log .turn.model pre code')].map((c) => [c.textContent, [...c.querySelectorAll('i')].map((i) => i.className).join('')])")
    ck(blk == [["if x:\n    y = '<i>1</i>'  # one", "ksc"], ["if plain", ""]], f"code in a reply is colored too, letter for letter, and one with no name of a language is left plain ({blk})")

    # a table, a page of notes, a sound, a drawing, nothing, no idea
    open_("seeds.csv")
    tb = pg.evaluate("() => { const t = document.querySelector('.tablev'); if (!t) return null; const c = [...t.querySelectorAll('tbody tr')]; return [[...t.querySelectorAll('th')].map((x) => x.textContent).join('|'), [...c[0].children].map((x) => x.textContent).join('|'), c[1].children[0].textContent, getComputedStyle(c[0].children[2]).textAlign, c.length, document.querySelector('.abar i').textContent]; }")
    ck(tb == ["seed|bed|euro", "beet, red|1|2.10", 'say "hi"', "right", 400, "table, 602 rows"], f"a table opens as a table: quotes read, numbers to the right, its rows counted ({tb})")
    pg.click(".artv .morerow"); ck(pg.locator(".tablev tbody tr").count() == 602, "and the rest of its rows on a tap")
    pg.click('.artv .aseg button:has-text("text")'); ck('"beet, red",1' in pg.inner_text(BODY), "and as its text")
    open_("notes.md")
    ck(pg.locator(BODY + " h1").count() == 1 and pg.locator(BODY + " li").count() == 1, "notes open as a page")
    pg.click(BODY + " .fref"); pg.wait_for_selector(".codev"); ck(pg.inner_text(".abar b") == "frost.py", "and a link in them opens the file it names")
    open_("rain.wav")
    pg.wait_for_function("document.querySelector('.artv audio').duration > 0")
    before = pg.evaluate("[document.querySelector('.artv audio').paused, document.querySelector('.artv .play').getAttribute('aria-label'), document.querySelector('.artv .play').getBoundingClientRect().width >= 44]")
    pg.click(".artv .play")
    try: pg.wait_for_function("document.querySelector('.artv audio').currentTime > 0", timeout=5000)
    except Exception: pass
    now = pg.evaluate("[document.querySelector('.artv audio').currentTime, document.querySelector('.artv .play').getAttribute('aria-label')]")
    pg.click(".artv .play"); pg.wait_for_timeout(100)
    ck(before == [True, "play rain.wav", True] and now[0] > 0 and now[1] == "pause rain.wav" and pg.evaluate("document.querySelector('.artv audio').paused"), f"a sound has a play button that plays it, and pauses it ({before}, {now})")
    pg.click(".artv .play"); open_("beds.svg"); pg.wait_for_timeout(200)
    ck(pg.evaluate("[!playing || playing.paused, document.querySelector('.artv img.whole').naturalWidth, window.hacked === undefined]") == [True, 80, True], "another file opened stops the sound; a drawing is drawn, its script asleep")
    pg.click('.artv .aseg button:has-text("code")'); ck("<rect" in pg.inner_text(BODY), "and as its code")
    open_("empty.txt"); e = pg.inner_text(BODY); open_("data.bin"); d = pg.inner_text(BODY); open_("nope.py"); m = pg.inner_text(BODY)
    ck("nothing in it" in e and "no look inside" in d and "there is no nope.py" in m, f"an empty file, one of no known kind and one that is not there each say so ({e!r}, {d[:30]!r}, {m[:30]!r})")

    # a web page, at work and shut in
    if pg.evaluate("caps.has('frame')"):
        open_("plan.html"); pg.wait_for_timeout(1200)
        fr = [f for f in pg.frames if f.url.endswith("/frame.html")]
        said = fr[0].evaluate("[document.getElementById('o').textContent, getComputedStyle(document.getElementById('o')).color]") if fr else None
        ck(said == ["at work, sees: nothing", "rgb(1, 2, 3)"], f"a web page is at work, script and style, and sees neither this page nor what it keeps ({said})")
        ck(not hits and pg.url.startswith(U) and len(b.contexts) and pg.locator(".artv").count() == 1, f"nine ways out of it, none open ({hits or 'nothing got out'})")
        pg.mouse.click(1000, 400); pg.wait_for_timeout(150); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        ck(pg.locator(".artv").count() == 0, "escape closes it from inside the page too")
        # as the hosted site sends it, with no header to shut it in
        pg.route("**/frame.html?bare", lambda q: q.fulfill(body=open(HERE + "/frame.html").read(), content_type="text/html"))
        rtc = pg.evaluate("""async () => { const go = (box) => new Promise((done) => { const f = document.createElement('iframe'); if (box) f.setAttribute('sandbox', box); let got = 'silent';
                const hear = (e) => { if (e.source === f.contentWindow) { if (e.data === 'hako-frame') f.contentWindow.postMessage('<script>parent.postMessage("ran as " + origin + ", " + typeof RTCPeerConnection, "*")<\\/script>', '*'); else got = e.data; } };
                addEventListener('message', hear); f.src = 'frame.html?bare'; f.onload = () => { try { f.contentWindow.postMessage('<script>parent.postMessage("ran as " + origin + ", " + typeof RTCPeerConnection, "*")<\\/script>', '*'); } catch (e) {} };
                document.body.append(f); setTimeout(() => { removeEventListener('message', hear); f.remove(); done(got); }, 600); });
            return [await go('allow-scripts'), await go('')]; }""")
        ck(rtc == ["ran as null, undefined", "silent"], f"the frame works shut in only: put in a page without the sandbox it takes nothing, so nothing handed to it runs as this site ({rtc})")
        open_("leave.html"); pg.wait_for_timeout(700)
        ck(not hits and pg.url.startswith(U), f"nor can it leave for another address with what it read ({hits or 'stayed'})")
        ck(pg.evaluate("getComputedStyle(document.querySelector('.framev')).display !== 'none' && document.querySelector('.framev').getAttribute('sandbox')") == "allow-scripts", "its frame allows scripts and nothing else")
    else: ck(True, "a web page at work: skipped, this hako has no frame.html")
    pg.evaluate("caps.delete('frame')"); open_("plan.html"); pg.wait_for_timeout(400)
    ck(pg.evaluate("(() => { const f = document.querySelector('.framev'); return [f.getAttribute('sandbox'), f.srcdoc.includes('still')]; })()") == ["", True] and not hits, "on a hako without the frame it is shown still, its scripts asleep")
    pg.evaluate("caps.add('frame')")
    pg.keyboard.press("Escape"); ck(pg.locator(".artv").count() == 0, "escape closes it")
    ck(not [e for e in pg.errs if "sandbox" not in e and "insecure" not in e and "allow-" not in e], f"nothing was asked and nothing went wrong ({pg.errs[:2]})")

    # names in a reply, and what its turn made
    now_ = int(time.time())
    os.utime(PROJ + "/seeds.csv", (1.7e9, 1.7e9))
    at({"type": "message", "role": "user", "text": "make me the plan", "at": now_ - 20})
    put("out/plan.pdf", b"%PDF-1.4\n"); put("out/costs.csv", "a,b\n1,2\n"); put("src/new.py", "x = 1\n")
    at({"type": "message", "role": "ai", "text": "I made `out/plan.pdf` and `out/costs.csv`, with `src/new.py`, from `seeds.csv`. See `src/frost.py:3`, [the table](out/costs.csv) and `console.log`, `e.key`, `npm run build.js -- -x`.", "at": now_ + 1})
    at({"type": "done"}); pg.wait_for_selector(".fgot", timeout=4000)
    rows = pg.evaluate("[...document.querySelectorAll('.fgot .fopen b')].map((e) => e.textContent)")
    ck(rows == ["plan.pdf", "costs.csv", "new.py"], f"the files a turn made stand under its reply, one that was there before does not ({rows})")
    refs = pg.evaluate("[...document.querySelectorAll('#log .turn.model .fref')].map((e) => e.textContent)")
    ck(refs == ["out/plan.pdf", "out/costs.csv", "src/new.py", "seeds.csv", "src/frost.py:3", "the table"], f"names and links in a reply open their files, words that only look like one do not ({refs})")
    at({"type": "message", "role": "ai", "text": "So `out/plan.pdf` is ready.", "at": now_ + 2}); at({"type": "done"}); pg.wait_for_timeout(500)
    ck(pg.locator(".fgot").count() == 1, "named again in the same turn it is not put there twice")
    pg.click('#log .fref:has-text("frost.py:3")'); pg.wait_for_selector(".codev .here"); ck(pg.inner_text(".codev .here").startswith("LIMIT = 2.5"), "a name with a line number opens at that line")
    pg.click('.fgot .fopen:has-text("costs.csv")'); pg.wait_for_selector(".tablev"); ck(pg.locator(".tablev tbody tr").count() == 1, "a tap on one under the reply opens it")
    put("out/costs.csv", "a,b\n1,2\n3,4\n"); at({"type": "done"})
    try: pg.wait_for_function("document.querySelectorAll('.tablev tbody tr').length === 2", timeout=4000); fresh = True
    except Exception: fresh = False
    ck(fresh, "a file that is open and written again shows what it says now")
    pg.click('.artv .afoot button:has-text("add to chat")'); pg.wait_for_timeout(200)
    ck(pg.evaluate("[attached.map((a) => a.name).join(), !!document.querySelector('.artv')]") == ["out/costs.csv", True] or pg.evaluate("attached.length") == 1, "add to chat puts it on the next message, and on a desk it stays open")
    # at 1280 there is no room for the menu as well: it folded by itself, and its button brings it over both
    gone = pg.locator("aside").is_visible(); pg.click("#back"); pg.wait_for_timeout(400)
    over = pg.evaluate("() => { const a = document.querySelector('aside').getBoundingClientRect(), t = document.elementFromPoint(a.left + 40, a.top + 300); return [a.left >= 0, !!t && !!t.closest('aside'), !!document.querySelector('.artv')]; }")
    pg.mouse.click(700, 420); pg.wait_for_timeout(400); shut = pg.locator("aside").is_visible()
    pg.keyboard.press("ControlOrMeta+b"); pg.wait_for_timeout(400); key = pg.locator("aside").is_visible()
    ck([gone, over, shut, key] == [False, [True, True, True], False, True], f"with a file open the menu makes way, its button and ctrl+b bring it over both, a tap beside it puts it back ({[gone, over, shut, key]})")
    pg.evaluate("attached.splice(0); renderTray()"); pg.click("#btn-new"); pg.wait_for_timeout(700)
    ck(pg.locator("aside").is_visible() and not pg.evaluate("document.body.classList.contains('side-off')"), "and with the file gone the menu stands where it stood")
    ck(pg.locator(".artv").count() == 0, "a new chat puts it away")

    # one frame at every width: nothing cut off, nothing over the edge, with a file open and without
    at({"type": "message", "role": "user", "text": "hello", "at": now_}); at({"type": "message", "role": "ai", "text": "Hi, see `src/frost.py`.", "at": now_ + 1}); at({"type": "done"})
    bad = []
    for opened in (False, True):
        if opened: open_("src/frost.py")
        for w in list(range(1400, 340, -40)) + [1360, 1359, 1024, 1023, 721, 720]:
            pg.set_viewport_size({"width": w, "height": 800}); pg.wait_for_timeout(30)
            o = pg.evaluate("""() => { const W = innerWidth, out = [], vis = (e) => e && e.getClientRects().length > 0, r = (e) => e.getBoundingClientRect();
                if (document.documentElement.scrollWidth > W) out.push('wider than the window');
                const a = document.querySelector('.artv');
                for (const e of [$('form'), $('send'), $('attach'), $('title'), $('more'), ...(a ? [a, ...a.querySelectorAll('.abar button, .afoot button')] : [])]) if (vis(e) && (r(e).left < -1 || r(e).right > W + 1)) out.push('off the edge: ' + (e.id || e.className));
                if (a && W >= 1024 && r($('form')).right > r(a).left + 1) out.push('the box under the file');
                if (a && W < 1024 && (r(a).left > 0 || r(a).right < W)) out.push('the file not whole');
                if (!a && r($('form')).width < Math.min(W - 40, 300)) out.push('the box is thin');
                const side = document.querySelector('aside'); if (vis(side) && W >= 1024 && r(side).right > r($('form')).left + 1) out.push('the menu over the box');
                return out; }""")
            if o: bad.append((w, opened, o))
    ck(not bad, f"a window pulled from 1400 to 360 cuts nothing off, with a file open and without ({bad[:3] or 'thirty-three widths, twice'})")
    pg.close()

    # a phone: a file over the whole screen, thumbs
    k = {"has_touch": True}
    if ENGINE == "chromium" or ENGINE == "webkit": k["is_mobile"] = True
    pg = page(390, 844, **k)
    open_("src/frost.py"); pg.wait_for_timeout(300)
    ph = pg.evaluate("() => { const r = document.querySelector('.artv').getBoundingClientRect(); return [r.left, r.top, r.right - innerWidth, r.bottom - innerHeight].map(Math.round).join() + ' ' + [...document.querySelectorAll('.artv .abar button')].filter((e) => e.getClientRects().length).every((e) => e.getBoundingClientRect().width >= 40 && e.getBoundingClientRect().height >= 40) + ' ' + (document.querySelector('.abody').scrollWidth <= innerWidth); }")
    ck(ph == "0,0,0,0 true true", f"[phone] a file takes the whole screen, its buttons a thumb's size, long lines folded ({ph})")
    pg.tap('.artv .abar [aria-label^="close "]'); ck(pg.locator(".artv").count() == 0, "[phone] and one tap closes it")
    ck(not pg.errs, f"[phone] no errors ({pg.errs[:2]})")
    b.close()
print("%s: %s" % (ENGINE, "PASS, %d checks" % len(res) if all(res) else "FAIL, %d of %d" % (res.count(False), len(res))))
sys.exit(0 if all(res) else 1)
