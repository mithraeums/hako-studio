#!/usr/bin/env python3
"""The relay, end to end, in a real browser. A real `hako` runs `:remote on` in
a pty against a local relay (relay/relay --dev); headless Chromium with a
virtual passkey (prf on) opens the link page, makes the account with an
invite and links the computer. Then the browser forgets everything (a fresh
device), signs in with the passkey, which unwraps the account key, picks the
computer, and runs a turn on it through the relay. Fake engine, no network.

Needs playwright + chromium, a built ../hako-code/hako, relay/relay and a
`make site RELAY_URL=http://127.0.0.1:18793` dist (make remote-test does both)."""
import base64, glob, os, re, sys, time, pty, fcntl, termios, struct, select, signal, subprocess, tempfile
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("pip install playwright && playwright install chromium")
R = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HAKO = os.environ.get("HAKO_BIN") or R + "/hako-code/hako"; FAKE = R + "/hako-code/tools/tty/fakehakm.py"
RELAY = R + "/hako-studio/relay/relay"; DIST = R + "/hako-studio/dist-remote"   # its own build: dist/ may be serving a hand test
RP, SP = 18793, 8794
STUDIO = "http://localhost:%d" % SP
for f in (HAKO, RELAY, DIST + "/index.html"):
    if not os.path.exists(f): sys.exit("missing " + f)
W = tempfile.mkdtemp(prefix="remote-"); HOME = W + "/home"; PROJ = os.path.realpath(W) + "/proj"
if os.environ.get("DEBUG"): print("work dir", W)
os.makedirs(HOME + "/.hako/models/hako-sho"); os.makedirs(PROJ)
open(PROJ + "/beds.py", "w").write("beds = 4  # raised\n"); open(PROJ + "/plan.html", "w").write("<p id=o>still</p><script>document.getElementById('o').textContent = 'at work'</script>")
open(HOME + "/.hako/models/hako-sho/hako-sho.mlf2", "w").write("fake")
open(HOME + "/.hakorc", "w").write("ai_provider=mithraeum\nai_model=hako-sho\nshow_splash=0\nai_auto_approve=0\n")
slug = PROJ.replace("/", "-"); os.makedirs(HOME + "/.hako/projects/" + slug)
open(HOME + "/.hako/projects/" + slug + "/trust", "w").write("granted=%d\n" % int(time.time()))
procs = []
def bg(args, **kw):
    p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=open(W + "/" + os.path.basename(args[0]) + ".out", "w"),
                         stderr=subprocess.STDOUT, **kw)
    procs.append(p); return p
import atexit
atexit.register(lambda: [p.kill() for p in procs])
invite, invite2 = subprocess.check_output([RELAY, "invite", "2", "-d", W + "/relay"]).decode().split()
# a fake GitHub and Google: authorize sends the browser straight back with a
# code, and the code (with the client secret) trades for a token that reads
# /user (GitHub) or /v1/userinfo (Google)
GP = 18797
import http.server, urllib.parse, json as _json
GH = {"code": "good", "hits": 0}      # which GitHub user authorize answers for, and how often it was asked
class FakeGitHub(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def answer(self, code, body, loc=None):
        self.send_response(code)
        if loc: self.send_header("Location", loc)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if u.path == "/login/oauth/authorize" and q.get("client_id") == ["Iv1.test"]:
            GH["hits"] += 1
            return self.answer(302, b"", STUDIO + "/?code=" + GH["code"] + "&state=" + q["state"][0])
        if u.path == "/o/oauth2/v2/auth" and q.get("client_id") == ["g.test"] and q.get("redirect_uri") == [STUDIO + "/"] and q.get("scope") == ["openid"]:
            return self.answer(302, b"", STUDIO + "/?state=" + q["state"][0] + "&code=4%2Fgood&scope=openid&authuser=0&prompt=consent")
        if u.path == "/user" and self.headers.get("Authorization") == "Bearer gho_one":
            return self.answer(200, _json.dumps({"login": "octo", "id": 4242}).encode())
        if u.path == "/user" and self.headers.get("Authorization") == "Bearer gho_two":
            return self.answer(200, _json.dumps({"login": "kat", "id": 5151}).encode())
        if u.path == "/v1/userinfo" and self.headers.get("Authorization") == "Bearer ya29.one":
            return self.answer(200, b'{\n  "sub": "110169484474386276334"\n}')
        self.answer(401, b'{"message":"Bad credentials"}')
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        if self.path == "/token":
            f = urllib.parse.parse_qs(body)
            ok = f.get("client_secret") == ["GOCSPX-sek"] and f.get("code") == ["4/good"] and f.get("redirect_uri") == [STUDIO + "/"]
            return self.answer(200 if ok else 400, b'{"access_token": "ya29.one", "id_token": "e30.e30.x"}' if ok else b'{"error": "invalid_grant"}')
        ok = "client_secret=sekret" in body and ("code=good" in body or "code=fresh" in body)
        tok = b"gho_two" if "code=fresh" in body else b"gho_one"
        self.answer(200, b'{"access_token":"' + tok + b'","token_type":"bearer"}' if ok else b'{"error":"bad_verification_code"}')
import threading
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", GP), FakeGitHub).serve_forever, daemon=True).start()
open(W + "/relay/github", "w").write("Iv1.test sekret\n")
open(W + "/relay/google", "w").write("g.test GOCSPX-sek\n")
bg([RELAY, "-p", str(RP), "-d", W + "/relay", "-o", STUDIO, "-l", "300", "--dev", "-G", "http://127.0.0.1:%d" % GP, "-v"])
bg(["python3", R + "/hako-studio/tools/serve-static.py", DIST, str(SP)])
time.sleep(0.8)

# the desktop: hako in a wide pty, so the link line does not wrap
pid, fd = pty.fork()
if pid == 0:
    os.chdir(PROJ)
    os.execve(HAKO, [HAKO], dict(os.environ, HOME=HOME, HAKO_HAKM=FAKE, FAKE_LOG=W + "/engine.log", TERM="xterm-256color",
              HAKO_RELAY_URL="http://127.0.0.1:%d" % RP, HAKO_STUDIO_URL=STUDIO, HAKO_NO_BROWSER="1"))
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 400, 0, 0))
atexit.register(lambda: os.kill(pid, signal.SIGKILL))
seen = b""
# read the pty all the time: a full pty buffer blocks hako mid-turn
import threading
def reader():
    global seen
    while True:
        r, _, _ = select.select([fd], [], [], 0.2)
        if r:
            try: seen += os.read(fd, 65536)
            except OSError: return
threading.Thread(target=reader, daemon=True).start()
def pump(secs=0.2): time.sleep(secs)
def until(pat, secs=15):
    end = time.time() + secs
    while time.time() < end:
        pump(0.2)
        m = re.search(pat, re.sub(rb"\x1b\[[0-9;?]*[A-Za-z]", b"", seen))
        if m: return m
    return None
pump(2.0)
# 11-28 (the user): what was said at the desk before :remote on must reach a page too
os.write(fd, b"said before remote\r")
until(rb"said before remote[\s\S]*What next\?[\s\S]*worked for", 20)
os.write(fd, b":remote on 8797\r")
m = until(rb"(http://localhost:\d+/#link=[\w-]{43}\.[\w-]{22})(?![\w-])")
res = []
def ck(c, what): res.append(("ok  " if c else "FAIL") + " " + what)
sys.excepthook = lambda t, e, tb: (print("\n".join(res)), sys.__excepthook__(t, e, tb))      # a run that stops says how far it came
ck(m is not None, "desktop: :remote on shows a link page, short (base64url, a 16-byte secret)")
QRB = "\u2588\u2580\u2580\u2580\u2580\u2580\u2588".encode()      # a QR's finder pattern, top row
time.sleep(0.5)
ck(QRB not in seen and b"shows it as a QR code" in seen, "desktop: a link, like a sign-in, no QR until asked")
mq = len(seen)
os.write(fd, b":remote\r"); time.sleep(2); os.write(fd, b"\r"); time.sleep(1.5)       # the panel: show a QR code
ck(QRB in seen[mq:] and b"link this computer" in seen[mq:], "desktop: :remote draws the link as a QR code on request")
link = m.group(1).decode() if m else STUDIO
if not m and os.environ.get("DEBUG"): print("TTY0:", [l.strip()[:200] for l in re.sub(rb"\x1b\[[0-9;?]*[A-Za-z]", b"", seen).decode(errors="replace").splitlines() if "remote" in l or "link" in l or "rror" in l])

# a phone has the account (or sign in) as a row in settings, behind the name at the menu's foot
ACCOUNT = """() => { document.getElementById('acct-btn').click();
    [...document.querySelectorAll('.modal .opt')].find((o) => /^(account|sign in)$/.test((o.querySelector('.nm') || o).textContent)).click(); }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 1280, 'height': 800})
    pg = ctx.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    cdp = ctx.new_cdp_session(pg)
    cdp.send('WebAuthn.enable')
    cdp.send('WebAuthn.addVirtualAuthenticator', {'options': {'protocol': 'ctap2', 'transport': 'internal',
             'hasResidentKey': True, 'hasUserVerification': True, 'isUserVerified': True, 'hasPrf': True,
             'automaticPresenceSimulation': True}})
    pg.goto(link); pg.wait_for_selector('.modal', timeout=10000)
    pg.wait_for_timeout(1500)
    if os.environ.get("DEBUG"): print("LINKMODAL:", link[:60], [mo.inner_text().replace("\n", " | ") for mo in pg.locator('.modal').all()])
    pg.fill('.modal input >> nth=0', invite)
    pg.click('.modal button:has-text("new account")')
    pg.wait_for_selector('.modal .note:has-text("linked")', timeout=15000)
    ck(True, "page: the passkey makes the account and links the computer")
    ck('#link=' not in pg.url, "page: the link secret leaves the address bar")
    kc = pg.evaluate("""(() => {
        const p = hex(hk.random(32)), i = hex(hk.random(16)), s = hk.random(16), sh = hex(s).padEnd(64, '0');
        const now = keyCode('#link=' + b64u(unhex(p)) + '.' + b64u(s), 'link', 32), old = keyCode('#link=' + p + '.' + sh, 'link', 32);
        const pr = keyCode('#pair=' + b64u(unhex(i)) + '.' + b64u(s), 'pair', 16), po = keyCode('#pair=' + i + '.' + sh, 'pair', 16);
        const bad = [keyCode('#link=' + p.slice(2) + '.' + sh, 'link', 32), keyCode('#pair=' + b64u(unhex(i)) + '.x', 'pair', 16), keyCode('#pair=' + i, 'pair', 16)];
        return now[1] === p && now[2] === sh && old[1] === p && old[2] === sh && pr[1] === i && pr[2] === sh && po[1] === i && bad.every((x) => x === null);
    })()""")
    ck(kc, "page: reads the short link code and an older hako's hex one alike, and refuses a cut one")
    ck(until(rb"remote: linked") is not None, "desktop: linked, the account key arrived")
    # 11-28 (the user): a chat that had been going at the desk showed nothing on a page's
    # first look until something was sent from it. One turn at the desk before the page opens it.
    os.write(fd, b"words from the desk\r")
    ck(until(rb"words from the desk[\s\S]*Okay", 20) is not None, "desktop: a turn at the desk before the page looks")

    # a fresh device: nothing stored, the same synced passkey
    pg.goto(STUDIO + "/"); pg.wait_for_timeout(500)
    pg.evaluate("new Promise(r => { const q = indexedDB.deleteDatabase('hako-account'); q.onsuccess = q.onerror = q.onblocked = r; })")
    pg.goto(STUDIO + "/"); pg.wait_for_timeout(1500)
    if pg.locator('.modal').count(): pg.locator('.modal button').last.click()
    ck(pg.locator('#modes').count() == 1 and pg.locator('#modes').get_attribute('hidden') is None,
       "page: signed out, the menu still offers chat · code (a home-screen app starts with nothing stored)")
    pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(400)
    pg.click('#burger'); pg.wait_for_timeout(600)             # the menu, open over the page
    ck(pg.locator('#btn-search').is_visible() and pg.locator('#modes').is_hidden()
       and pg.locator('#tab-code').is_visible() and pg.locator('#tab-chat').is_visible(),
       "page: on a phone chat and code are the icons', the open menu does not offer them twice (12-10, the user)")
    pg.evaluate("closeNav()"); pg.set_viewport_size({'width': 1280, 'height': 800}); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('mode-code').click()")
    pg.wait_for_selector('.modal button:has-text("sign in with a passkey")', timeout=10000)
    sheet = pg.locator('.modal').inner_text()
    ck("closed beta" in sheet and "never your chats" in sheet and "this browser" in sheet
       and pg.locator('.modal button:has-text("request access")').count() == 1,
       "page: signed out, code says it is a closed beta, what an account keeps, and offers to request access")
    pg.locator('.modal button:has-text("close")').last.click()
    pg.goto(STUDIO + "/#signin"); pg.wait_for_selector('.modal button:has-text("sign in with a passkey")', timeout=10000)
    ck(pg.locator('.modal input').first.is_hidden(), "page: #signin asks for no invite")
    pg.click('.modal button:has-text("sign in with a passkey")')
    host = os.uname().nodename.split('.')[0]
    row = pg.wait_for_selector('.modal .opt:has-text("proj")', timeout=15000)
    ck(host in row.inner_text() and pg.locator('.modal .opt:not(:has-text("add a device")):not(:has-text("your devices"))').count() == 1
       and "signed in with a passkey" in pg.locator('.modal').inner_text() and "signed in with a passkey" in pg.inner_text('#acct'),
       "page: a fresh device signs in, the passkey unwraps the key, the code session shows by folder and host (and only it)")
    row.click()
    pg.wait_for_function("location.hash.startsWith('#remote=')", timeout=5000)
    pg.wait_for_timeout(2500)
    ck(until(rb"a device on your account connected") is not None, "desktop: the page's session arrives")
    ck(pg.evaluate("(() => { const r = [...document.querySelectorAll('#log .turn.user')].find((e) => e.textContent.includes('words from the desk')); return !!r && r.getClientRects().length > 0 && !document.body.classList.contains('landing'); })()"),
       "page: the first look at a chat shows what was said at the desk before it (%r)" % pg.inner_text('#log')[:160])
    ck(pg.evaluate("""(() => { const r = [...document.querySelectorAll('#log .turn.user')].find((e) => e.textContent.includes('said before remote'));
        const n = r && r.nextElementSibling; return !!r && r.getClientRects().length > 0 && !!n && n.classList.contains('model') && n.textContent.includes('Okay'); })()"""),
       "page: and what was said before :remote on, the reply with it (%r)" % pg.inner_text('#log')[:200])
    pg.click('#tab-files'); pg.wait_for_selector('#flist .row1', timeout=10000); pg.wait_for_timeout(800)
    ck(pg.locator('.modal').count() == 0 and pg.locator('#pg-files button:has-text("open this folder")').count() == 0 and pg.locator('#mode-code.on').count() == 1
       and pg.locator('#wordmark').get_attribute('aria-label') == 'code',
       "page: in code, files is a screen that stays inside the folder (no open another); the menu says code")
    # 12-10, the user: files showed the computer's whole path (/ Users ... Code proj) and a ../
    # out of it, "which I just feel isn't that safe". From the shared folder down, nothing above
    fs = pg.evaluate("""(() => { const m = $('pg-files'), rows = [...m.querySelectorAll('button')].map((b) => b.textContent.trim());
        return [rows.includes('../'), rows.includes('home'), rows.some((t) => t.includes('proj')) || m.innerText.includes('proj'), m.innerText.includes('/Users') || m.innerText.includes(HOME_HINT)]; })()""".replace("HOME_HINT", repr(os.path.basename(W))))
    pg.click('#flist .row1:has-text("beds.py")'); pg.wait_for_selector('.artv .codev', timeout=10000)
    ck(pg.inner_text('.codev').strip() == 'beds = 4  # raised' and pg.locator('.codev i').count() == 2, "page: a file on the computer opens here as code, through the relay (%r)" % pg.inner_text('.codev'))
    pg.click('#flist .row1:has-text("plan.html")'); pg.wait_for_selector('.artv .framev', timeout=10000); pg.wait_for_timeout(700)
    fr = [f for f in pg.frames if f.url.endswith('/frame.html')]
    ck(bool(fr) and fr[0].inner_text('#o') == 'at work', "page: and a web page there is at work here, in the frame this site brings")
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    ck(fs == [False, False, True, False], "page: in code, files starts at the shared folder: no path above it, no ../ out, no home %s" % fs)
    pg.click('#tab-code'); pg.wait_for_timeout(300)           # back to the session, not to this browser's chats
    try: pg.wait_for_function("$('project-list').innerText.includes('proj')", timeout=8000)
    except Exception: pass
    ck("proj" in pg.inner_text('#project-list'), "page: the menu lists the project (the shared folder)")
    pg.wait_for_timeout(1500)
    # an older chat in the folder (written now, so the desk's hako did not resume it), for "earlier in proj"
    _t = int(time.time()) - 3 * 86400
    open(HOME + "/.hako/projects/" + slug + "/sessions/%08x0001.jsonl" % _t, "w").write(
        '{"ts":%d,"role":"user","content":"an earlier chat in proj"}\n{"ts":%d,"role":"assistant","content":"an earlier answer"}\n' % (_t, _t + 5))
    pg.evaluate("loadSessions()"); pg.wait_for_timeout(2000)
    flat = pg.evaluate("""(() => {
        const b = document.querySelector('#project-list .sess.cur'), here = document.getElementById('here');
        const nm = b && b.querySelector('.nm'), sub = b && b.querySelector('.sub');
        const bg = b && getComputedStyle(b.closest('.sessrow') || b).backgroundColor;
        return [!!nm && !!sub && !!nm.textContent && (nm.textContent === 'proj' || sub.textContent.includes('proj')) && sub.textContent.length > 0,
            !document.querySelector('#project-list #here') && here.getClientRects().length === 0,
            !document.getElementById('recents').textContent.includes('an earlier chat in proj'),
            !!bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent',
            nm ? nm.textContent : '', sub ? sub.textContent : '', bg, document.body.className, here.hidden, (here.parentNode || {}).id,
            JSON.stringify({ shared: state.shared, remote: state.remote, rid: typeof REMOTE_ID === 'string' ? REMOTE_ID.slice(0, 6) : '' })];
    })()""")
    ck(flat[:4] == [True] * 4, "page: code lists sessions as Claude's app does: the open one by its chat, then folder and computer, highlighted; "
       "a folder's other chats are not listed, a phone cannot open them in a shared session (12-10) %s" % flat)
    # 12-10, the user: the terminal said "not from a remote device" for every tap on new; the
    # phone showed nothing. In a chat a terminal shares, new sends nothing and says why
    nw = pg.evaluate("""(async () => { const sent = [], keep = window.quietSlash;
        window.quietSlash = (c) => { sent.push(c); return Promise.resolve(); };
        document.getElementById('btn-new').click(); await new Promise((r) => setTimeout(r, 300));
        const rows = document.querySelectorAll('#log .turn.user').length; sendText(':clear'); await new Promise((r) => setTimeout(r, 300));     // :session new by another name since hako v0.4.11
        window.quietSlash = keep; window.__kept = rows > 0 && document.querySelectorAll('#log .turn.user').length === rows && !busy; setBusy(false);
        return [state.shared === true, sent, (document.getElementById('meta') || {}).textContent || '', document.getElementById('log').innerText.includes('a new chat starts there')]; })()""")
    ck(nw[0] and nw[1] == [] and nw[3], "page: in a chat its terminal shares, new sends nothing and says a new chat starts at the terminal %s" % nw)
    ck(pg.evaluate("__kept"), "page: nor does :clear there: what stood in the chat stays, and the page does not wait for an answer")
    # a device with no way to sign itself out can be cleared from another one
    dead = pg.evaluate("""(async () => { const out = [];
        for (let i = 0; i < 2; i++) { const pub = hex(hk.random(32)); out.push((await relay.req('POST', '/v1/bind', pub)).status); }
        return out; })()""")
    pg.evaluate("void window.hakoAccount.devices()")
    pg.wait_for_selector('.modal .dev', timeout=10000)
    sheet = pg.locator('.modal').inner_text()
    before = pg.locator('.modal .dev').count()
    ck(dead == [200, 200] and "this browser" in sheet and "proj on" in sheet and "unnamed" in sheet,
       "devices: lists this browser, the folder by name, and what has no name")
    if b"computer:%" in open(HAKO, "rb").read():      # hako v0.4.11 on: it names its own line, the page says what it is
        ck(re.search(r"(?m)^%s\ncomputer$" % re.escape(os.uname().nodename.split(".")[0]), sheet) is not None, "devices: this computer has a line with its name (%r)" % sheet)
    ck(pg.locator('.modal .dev:has-text("this browser") button').count() == 0, "devices: this browser has no remove (sign out does that)")
    gone = pg.locator('.modal .dev:has-text("unnamed") button').last
    gone.click(); ck(pg.locator('.modal .dev:has-text("unnamed") button:has-text("sure?")').count() == 1, "devices: a remove asks twice")
    pg.locator('.modal .dev:has-text("unnamed") button:has-text("sure?")').click(); pg.wait_for_timeout(800)
    ck(pg.locator('.modal .dev').count() == before - 1, "devices: the second tap removes it")
    # 12-28: a computer's own line said "unnamed", offline, with a remove beside it, and so a Mac was
    # taken off its account. It has its name (hako v0.4.11), says what goes with it, and the button for
    # all that is offline leaves it alone
    pg.evaluate(r"""(async () => { const K = await kvGet('k'), real = window.__req = relay.req;
        const seal = (t) => { const b = new TextEncoder().encode(t), n = hk.run('hkw_name_seal', cat(K, b), 32 + b.length); return b64u(hk.out(n)); };
        window.__gone = [];
        relay.req = async (m, p, b) => { if (p === '/v1/revoke') { __gone.push(b); return { status: 200, text: 'ok' }; }
            const r = await real.call(relay, m, p, b); if (p === '/v1/devices') r.text = r.text.trimEnd() + '\n' + ['pc computer:mybox', 'f1 code:mybox\t/a/garden'].map((x) => { const [i, ...t] = x.split(' '); return i + ' 00 0 ' + seal(t.join(' ')) + ' -\n'; }).join('') + 'nn 00 0 - -\n'; return r; };
        document.querySelectorAll('.scrim').forEach((e) => e.remove()); void hakoAccount.devices(); })()""")
    pg.wait_for_selector('.modal .dev:has-text("mybox")', timeout=10000)
    rows = pg.locator('.modal .dev').all_inner_texts()
    ck(any(re.match(r"mybox\s+computer\s+remove", t) for t in rows) and any(re.match(r"unnamed\s+may be a computer", t) for t in rows), "devices: a computer's own line has its name and says so, one without says what it may be %s" % rows)
    pg.locator('.modal .dev:has-text("mybox")').first.locator('button').click()
    ck("this is the computer itself: its folders go with it" in pg.inner_text('.modal') and pg.evaluate("__gone.length") == 0, "devices: before a computer goes, what goes with it")
    pg.locator('.modal .bulk').click(); pg.locator('.modal .bulk').click(); pg.wait_for_timeout(600)
    ck(pg.evaluate("__gone.includes('f1') && !__gone.includes('pc') && !__gone.includes('nn')"), "devices: remove offline takes folders and browsers, no computer (%s)" % pg.evaluate("__gone"))
    pg.evaluate("void (relay.req = window.__req)")
    pg.locator('.modal button:has-text("close")').last.click(); pg.wait_for_timeout(200)
    for mo in pg.locator('.modal').all(): print("modal open:", mo.inner_text().replace("\n", " | "))
    if os.environ.get("DEBUG"):
        print(open(W + "/relay.out").read()[-3000:]); print("\n".join(l for l in re.sub(rb"\x1b\[[0-9;?]*[A-Za-z]", b"", seen).decode(errors="replace").splitlines() if "remote" in l or "relay" in l)); print(errs)
    pg.fill('#input', 'hey from the relay'); pg.click('#send')
    t0 = time.time()
    if os.environ.get("DEBUG"): print("sent at %.3f" % (t0 % 1000))
    try:
        pg.wait_for_selector('.turn.model', timeout=20000)
        if os.environ.get("DEBUG"): print("turn took %.1fs, seen at %.3f" % (time.time() - t0, time.time() % 1000))
        ck(len(pg.inner_text('.turn.model')) > 0, "page: a turn on the computer, through the relay")
    except Exception as e:
        ck(False, "page: a turn on the computer, through the relay (%s)" % str(e)[:60])
        if os.environ.get("DEBUG"): print("LOG:", pg.inner_text('#log')[-1500:]); print("META:", pg.inner_text('#meta')); pump(3); print("LOG2:", pg.inner_text('#log')[-800:]); print("HTML:", pg.inner_html('#log')[-1500:])
    ck(until(rb"hey from the relay") is not None, "desktop: the prompt shows in the terminal session")
    # 12-22: a long prompt from the page, over the relay and into the terminal session, whole: hako
    # cut it at 4 KB. Before v0.4.9 it still does
    long = 'here is "this" \u2014\n' + "\n".join("%04d  a line of a log somebody pasted on a phone" % i for i in range(3000)) + "\nTHE-END"
    n0 = pg.locator('.turn.model').count()
    pg.wait_for_function("!document.querySelector('.thinking')", timeout=20000)
    pg.evaluate("(t) => { const i = document.querySelector('#input'); i.value = t; i.dispatchEvent(new Event('input', { bubbles: true })); }", long)   # as a paste: playwright types a long one for minutes
    t0 = time.time(); pg.click('#send')
    try: pg.wait_for_function("(n) => document.querySelectorAll('.turn.model').length > n && !document.querySelector('.thinking')", arg=n0, timeout=40000)
    except Exception: pass
    got = open(W + "/engine.log").read() if os.path.exists(W + "/engine.log") else ""
    ck("[user] " + long + "\n" in got, "page: a prompt of %d KB, over the relay and through the terminal, reaches the model whole (%.1f s)" % (len(long) // 1024, time.time() - t0))
    # 11-04 on the iPhone: remote turns finished on the computer and the page still said thinking
    pg.wait_for_timeout(1500)
    ck(not pg.locator('.thinking').count() and pg.inner_text('#send').strip() == 'send',
       "page: the turn ends here too, no thinking left after it (%d, %r)" % (pg.locator('.thinking').count(), pg.inner_text('#send').strip()))
    ck("?t=" not in pg.inner_text('#log') and "#link=" not in pg.inner_text('#log'),
       "page: the desktop's token and link lines never reach a device")
    # 12-01 on the iPhone: a reply still streaming said HAKO, then its hako's name (SHO) once done
    pg.wait_for_timeout(500)
    pg.fill('#input', 'DRIP please'); pg.click('#send')
    try:
        pg.wait_for_selector('.turn.model.live', timeout=20000)
        lw = pg.evaluate("(() => { const w = document.querySelector('.turn.model.live .who'); return w ? w.textContent.trim() : ''; })()")
        pg.wait_for_function("!document.querySelector('.turn.model.live') && !document.querySelector('.thinking')", timeout=30000)
        pg.wait_for_timeout(500)
        fw = pg.evaluate("(() => { const m = [...document.querySelectorAll('.turn.model .who')].pop(); return m ? m.textContent.trim() : ''; })()")
        ck(bool(lw) and lw == fw, "page: a reply streaming in wears the name it ends with (%r then %r)" % (lw, fw))
    except Exception as e:
        ck(False, "page: a reply streaming in wears the name it ends with (%s)" % str(e)[:60])
    pg.wait_for_timeout(800)
    pg.fill('#input', 'TOOL please'); pg.click('#send')
    try:
        pg.click('.ask:not(.settled) button.primary', timeout=20000)
        pg.wait_for_timeout(2500)
        log = open(max([os.path.join(dp, f) for dp, _, fs in os.walk(HOME + "/.hako/projects") for f in fs if f.endswith(".jsonl")], key=os.path.getmtime)).read()
        ck("approval answered on a remote device" in log and "worked for" in pg.inner_text('#log').split('TOOL please')[-1],
           "page: the tool asks here, is approved here, and the turn finishes")
        ck(not pg.locator('.thinking').count(), "page: and no thinking after that turn either")
    except Exception as e:
        ck(False, "page: the tool asks here, is approved here, and the turn finishes (%s)" % str(e)[:60])
    pg.fill('#input', 'ASK me'); pg.click('#send')
    try:
        pg.click('.ask:not(.settled) button:has-text("blue")', timeout=20000)
        pg.wait_for_timeout(2500)
        log = open(max([os.path.join(dp, f) for dp, _, fs in os.walk(HOME + "/.hako/projects") for f in fs if f.endswith(".jsonl")], key=os.path.getmtime)).read()
        ck("choice answered on a remote device" in log, "page: the computer's question is answered from here")
    except Exception as e:
        ck(False, "page: the computer's question is answered from here (%s)" % str(e)[:60])
        if os.environ.get("DEBUG"): print("LOG4:", pg.inner_text('#log')[-700:]); print("HTML4:", pg.inner_html('#log')[-1200:]); print("TTY4:", re.sub(rb"\x1b\[[0-9;?]*[A-Za-z]", b"", seen)[-2500:].decode(errors="replace"))
    # a slow turn (a cold local model): the text shows at once, stop ends it, a reload agrees
    pg.wait_for_timeout(1500)
    pg.fill('#input', 'SLOW turn please'); pg.click('#send')
    pg.wait_for_timeout(2500)
    ck("SLOW turn please" in pg.inner_text('#log'), "page: a slow turn shows what was sent at once")
    ck(pg.inner_text('#send').strip() == 'stop', "page: and offers stop while it runs")
    pg.click('#send'); pg.wait_for_timeout(3000)
    ck(pg.inner_text('#send').strip() == 'send', "page: stop ends the turn")
    ck(until(rb"interrupted", 5) is not None, "desktop: the turn was interrupted")
    # the folder list answers late (a phone on a slow line): chats must not show loose meanwhile
    pg.add_init_script("""(() => { if (!sessionStorage.getItem('slowdev')) return; sessionStorage.removeItem('slowdev');
        const f = window.fetch; window.fetch = (u, o) => String(u).includes('/v1/devices') ? new Promise((r) => setTimeout(r, 2000)).then(() => f(u, o)) : f(u, o); })()""")
    pg.evaluate("sessionStorage.setItem('slowdev', '1')")
    pg.reload()
    loose = pg.evaluate("""(async () => { let seen = 0, empty = 0;     /* a chat row loose beside the folders, or "no chats" over a folder that has some */
        for (let i = 0; i < 180; i++) { const h = document.getElementById('here');
            if (document.body.classList.contains('code') && h && document.getElementById('projects').hidden && h.getClientRects().length && h.querySelector('.sessrow')) seen++;
            const n = document.querySelector('#sessions .note'); if (n && n.getClientRects().length && /no chats/.test(n.textContent)) empty++;
            await new Promise((r) => setTimeout(r, 20)); }
        return [seen, empty]; })()""")
    pg.wait_for_timeout(1000)
    after = [pg.locator('#projects + #here').count(), pg.locator('#here .sess').count(), pg.locator('#here').is_visible(),
             pg.locator('#project-list .sess.cur .sub').count()]
    ck(loose == [0, 0] and after[0] == 1 and (after[2] or after[1] == 0) and after[3] == 1,
       "page: after a reload the earlier chats wait for the sessions above them, never loose or \"no chats\" while it loads (%s %s)" % (loose, after))
    ck(pg.inner_text('#send').strip() == 'send' and not pg.locator('.thinking').count(), "page: after a reload, not stuck thinking")
    ck(not pg.evaluate("performance.getEntriesByType('resource').some((e) => e.name.includes('/v1/auth/'))"),
       "page: a reload keeps this tab's sign-in, no trip to sign in again")
    pg.fill('#input', ':auto'); pg.click('#send')
    pg.wait_for_timeout(2000)
    said = pg.inner_text('#log')      # hako 0.4.10 names what works from here instead, :mode auto; before it, "not from a remote device"
    ck("only the desktop terminal can change its own auto-approve" in said or "not from a remote device" in said, "page: :auto is refused from a remote device")
    ck(not pg.locator('.thinking').count() and pg.inner_text('#send').strip() == 'send',
       "page: and the refusal is the whole answer, no thinking after it (%d)" % pg.locator('.thinking').count())
    pg.fill('#input', ':mode auto'); pg.click('#send')
    ck(until(rb"until remote turns off", 8) is not None, "desktop: auto set from a device says so, and for how long")
    pg.wait_for_timeout(1000)
    pills = "$('cmode').textContent"
    ck('auto' in pg.evaluate(pills), "page: the mode in the box says auto while it holds (%r)" % pg.evaluate(pills))
    pg.fill('#input', ':mode ask'); pg.click('#send')
    pg.wait_for_timeout(1000)
    ck('ask' in pg.evaluate(pills), "page: and ask again after")
    # two windows of one browser on one session: each keeps its stream, neither knocks the other off
    retries = "window.__retries = 0; window.addEventListener('hako-remote-retry', () => window.__retries++);"
    pg.evaluate(retries)
    pg2 = pg.context.new_page()
    pg2.add_init_script(retries)
    pg2.goto(pg.url); pg2.wait_for_timeout(9000)
    ck(pg.evaluate("window.__retries") == 0 and pg2.evaluate("window.__retries") == 0,
       "two windows: neither is reconnecting (%d, %d)" % (pg.evaluate("window.__retries"), pg2.evaluate("window.__retries")))
    ck('reconnecting' not in pg.inner_text('#meta') and 'reconnecting' not in pg2.inner_text('#meta'), "two windows: neither says reconnecting")
    pg2.fill('#input', 'hello from window two'); pg2.click('#send')
    pg2.wait_for_timeout(3000)
    ck('hello from window two' in pg2.inner_text('#log'), "two windows: the second can send")
    ck('hello from window two' in pg.inner_text('#log'), "two windows: the first sees it")
    ck(pg.evaluate("relay.tag") != pg2.evaluate("relay.tag") and pg.evaluate("relay.id") == pg2.evaluate("relay.id"),
       "two windows: one device key, each window its own stream")
    ck(pg.evaluate("(async () => (await kvGet('device-1')) ? 1 : 0)()") == 0, "two windows: no second device key minted")
    pg2.close(); pg.wait_for_timeout(500)
    # a second folder shared from the same computer: the page switches between the two,
    # and to chat, without a reload, and the session left stays connected
    PROJ2 = os.path.realpath(W) + "/proj2"; os.makedirs(PROJ2)
    s2 = HOME + "/.hako/projects/" + PROJ2.replace("/", "-"); os.makedirs(s2)
    open(s2 + "/trust", "w").write("granted=%d\n" % int(time.time()))
    pid2, fd2 = pty.fork()
    if pid2 == 0:
        os.chdir(PROJ2)
        os.execve(HAKO, [HAKO], dict(os.environ, HOME=HOME, HAKO_HAKM=FAKE, TERM="xterm-256color",
                  HAKO_RELAY_URL="http://127.0.0.1:%d" % RP, HAKO_STUDIO_URL=STUDIO, HAKO_NO_BROWSER="1"))
    fcntl.ioctl(fd2, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 400, 0, 0))
    atexit.register(lambda: os.kill(pid2, signal.SIGKILL))
    seen2 = [b""]
    def reader2():
        while True:
            r, _, _ = select.select([fd2], [], [], 0.2)
            if r:
                try: seen2[0] += os.read(fd2, 65536)
                except OSError: return
    threading.Thread(target=reader2, daemon=True).start()
    time.sleep(2.0); os.write(fd2, b":remote on 8798\r"); time.sleep(3.0)
    os.write(fd2, b"proj2 words at the desk\r"); time.sleep(4.0)
    CAR = "(typeof carriers === 'object' ? carriers : { size: 0, get: () => ({ ready: Symbol() }) })"   # an older page has none: its checks fail, not crash
    att = lambda sid: pg.evaluate("(document.querySelector('#project-list .sess[data-code=\"%s\"]') || { dataset: {} }).dataset.att || ''" % sid)
    def pick(name):      # the menu row by its folder name, as a tap on it
        pg.evaluate("""(n) => { const b = [...document.querySelectorAll('#project-list .sess[data-code]')]
            .find((x) => x.dataset.folder === n || (x.querySelector('.nm') || {}).textContent === n); if (b) b.click(); }""", name)
    def att_is(sid, want):
        for _ in range(75):
            if att(sid) == want: return True
            pg.wait_for_timeout(200)
        return False
    A = pg.evaluate("REMOTE_ID")
    pg.evaluate("window.__kept = 1; window.__readyA = " + CAR + ".get(REMOTE_ID).ready")
    pg.evaluate("window.hakoAccount.show(true)")
    try: pg.wait_for_function("document.querySelectorAll('#project-list .sess[data-code]').length === 2", timeout=10000)
    except Exception: pass
    ck(pg.locator('#project-list .sess[data-code]').count() == 2, "switch: both folders show under code")
    pick("proj2")
    try: pg.wait_for_function("REMOTE_ID && REMOTE_ID !== %r && location.hash === '#remote=' + REMOTE_ID" % A, timeout=8000)
    except Exception: pass
    pg.wait_for_timeout(2500); pg.wait_for_load_state()
    B = pg.evaluate("REMOTE_ID")
    ck(pg.evaluate("window.__kept") == 1 and B and B != A, "switch: another session opens without a reload")
    ck(pg.evaluate("(() => { const r = [...document.querySelectorAll('#log .turn.user')].find((e) => e.textContent.includes('proj2 words at the desk')); return !!r && r.getClientRects().length > 0 && !document.body.classList.contains('landing'); })()"),
       "switch: a session's first open from the menu shows what was said at its desk, nothing sent (%r)" % pg.inner_text('#log')[:200])
    ck(pg.evaluate("state.dir").endswith("/proj2") and "hey from the relay" not in pg.inner_text('#log'),
       "switch: the page shows the other folder, not the first one's chat (%r)" % pg.evaluate("state.dir"))
    ck(pg.evaluate(CAR + ".size") == 2 and pg.evaluate(CAR + ".get(%r).ready === window.__readyA" % A),
       "switch: the first session stays connected (no new handshake)")
    # not "folder": hako looks around for a word like that, which asks, and the desk's next line waited
    # behind the question (up to v0.4.9 it was taken for its answer)
    pg.fill('#input', 'hey from the second one'); pg.click('#send')
    try:
        pg.wait_for_selector('.turn.model', timeout=20000); pg.wait_for_timeout(1000)
        ck(b"hey from the second one" in seen2[0] and not until(rb"hey from the second one", 1),
           "switch: a turn goes to the folder shown, not the other one")
    except Exception as e:
        ck(False, "switch: a turn goes to the folder shown (%s)" % str(e)[:60])
    # the first one asks while out of sight: its row says so
    os.write(fd, b"TOOL please\r")
    ck(att_is(A, 'ask'), "switch: a session out of sight that asks something is marked in the menu")
    pick("proj"); pg.wait_for_load_state()
    try:
        pg.click('.ask:not(.settled) button.primary', timeout=10000)
        pg.wait_for_timeout(2500)
        ck("worked for" in pg.inner_text('#log').split('TOOL please')[-1], "switch: back on it, the ask is there and answered from here")
    except Exception as e:
        ck(False, "switch: back on it, the ask is there and answered from here (%s)" % str(e)[:60])
    ck(pg.evaluate("window.__kept") == 1 and pg.evaluate(CAR + ".get(REMOTE_ID).ready === window.__readyA"),
       "switch: and back again, still the same page and the same connection")
    # the second one finishes while out of sight
    os.write(fd2, b"hello there\r")
    ck(att_is(B, 'fresh'), "switch: a session out of sight that finished a turn is marked in the menu")
    pg.click('#tab-chat'); pg.wait_for_timeout(2500); pg.wait_for_load_state()
    ck(pg.evaluate("window.__kept") == 1 and pg.evaluate("REMOTE_ID") == "" and pg.evaluate("location.hash") == ""
       and pg.evaluate(CAR + ".size") == 2 and pg.evaluate("typeof localApi !== 'undefined' && !!localApi"),
       "switch: chat is this browser's own, no reload, both code sessions still open")
    ck(pg.locator('#projects').is_hidden(), "switch: chat lists this browser's chats, the code sessions only under code")
    pg.evaluate("window.hakoAccount.show(true)"); pg.wait_for_timeout(800)      # code, as a tap on it
    pick("proj"); pg.wait_for_timeout(2500); pg.wait_for_load_state()
    ck(pg.evaluate("REMOTE_ID") == A and "hey from the relay" in pg.inner_text('#log') and pg.evaluate(CAR + ".get(REMOTE_ID).ready === window.__readyA"),
       "switch: and from chat back to the first, its chat replayed, the same connection")
    n0 = pg.locator('.turn.model').count()
    pg.fill('#input', 'still there after all that'); pg.click('#send')
    try: pg.wait_for_function("document.querySelectorAll('.turn.model').length > %d" % n0, timeout=20000)
    except Exception: pass
    ck(pg.locator('.turn.model').count() > n0 and until(rb"still there after all that", 3) is not None,
       "switch: and a turn there still works, both ways")
    # 12-04, snappy: a page that opens on its own chat connects the code session shown
    # last before it is tapped (the stream, the handshake), so the tap waits for its chat only
    pg.goto(STUDIO + "/"); pg.wait_for_timeout(500)
    if pg.locator('.modal').count(): pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    warm = False
    for _ in range(40):
        warm = pg.evaluate("(async () => { const c = typeof carriers === 'object' && carriers.get(%r); if (!c) return false; try { await Promise.race([c.ready, new Promise((_, n) => setTimeout(n, 50))]); return true; } catch (e) { return false; } })()" % A)
        if warm: break
        pg.wait_for_timeout(200)
    ck(warm and pg.evaluate("REMOTE_ID") == "", "warm: opened on its own chat, the last code session is connected before a tap")
    # 12-04 (the app): a provider switch sends hako's state, its default theme with it, and
    # this browser's own chat took it over the page's theme
    th = pg.evaluate("""(() => { const was = settings.theme_picked; settings.theme_picked = false; state.theme = 'terminal';
        const t = effectiveTheme()[0]; settings.theme_picked = was; state.theme = ''; return [REMOTE_ID, t, settings.theme]; })()""")
    ck(th[0] == "" and th[1] == th[2] and th[1] != "terminal", "theme: this browser's own chat keeps the page's theme when hako's state names its own (%r)" % (th,))
    pg.evaluate("window.hakoAccount.show(true)"); pg.wait_for_timeout(800)      # code, as a tap on it
    pick("proj"); pg.wait_for_timeout(300)
    ck("still there after all that" in pg.inner_text('#log'), "warm: and a tap on it shows its chat at once")
    # 12-03, the hako app: its link opened while it was in the background, the relay said
    # "offline" on a stream the page never read, and the page said linked. Now it listens,
    # and while the far side is offline it sends the key again until it comes online
    lk = pg.evaluate("""(async () => {
        const back = location.href;      /* linkComputer clears the address bar; the steps after read it */
        const s = hk.random(32), pub = pubOf(s), secHex = hex(cat(hk.random(16), new Uint8Array(16)));
        let waited = false, err = '';
        try { await linkComputer(hex(pub), secHex, () => { waited = true; }, 3500); } catch (e) { err = e.message; }
        const first = [waited, err];
        const me = await relay.prove(s, pub), got = [];
        setTimeout(async () => {
            const r = await fetch(RELAY_URL + '/v1/down?s=zz', { headers: { Authorization: 'Bearer ' + me.tok } });
            const rd = r.body.getReader(), dec = new TextDecoder();
            for (;;) { const v = await rd.read(); if (v.done) break; got.push(dec.decode(v.value)); }
        }, 3000);
        waited = false; let err2 = '';
        try { await linkComputer(hex(pub), secHex, () => { waited = true; }, 20000); } catch (e) { err2 = e.message; }
        await new Promise((r) => setTimeout(r, 400));
        history.replaceState(null, '', back);
        return { first, waited, err2, heard: got.join('').split('\\n').filter((l) => l.includes(' ')).length };
    })()""")
    ck(lk["first"][0] and "never came online" in lk["first"][1], "link: nobody listening, the page says it waits, then that it never came online (%r)" % (lk["first"],))
    ck(lk["waited"] and not lk["err2"] and lk["heard"] >= 1, "link: and when the far side comes online meanwhile, the key reaches it (%r)" % (lk,))
    # 12-04, snappy: a phone back in front, its stream dead without an error (the OS closed
    # it in its sleep): one that heard nothing for longer than the relay's ping is opened
    # again right away, not 40 s on with a reply lost meanwhile
    sl = pg.evaluate("""(async () => {
        let n = 0; const d = mux.drop.bind(mux); mux.drop = () => { n++; d(); };
        const chk = mux.check; mux.check = () => {};      /* this stream is alive, only said to be silent: asking it would prove it (phone-test mutes one for real) */
        let hid = true; Object.defineProperty(document, 'hidden', { configurable: true, get: () => hid });
        document.dispatchEvent(new Event('visibilitychange'));
        hiddenAt = Date.now() - 10000; mux.heard = Date.now() - 30000;
        hid = false; document.dispatchEvent(new Event('visibilitychange'));
        await new Promise((r) => setTimeout(r, 1800));
        const dropped = n;
        await new Promise((r) => setTimeout(r, 3000));
        delete document.hidden; mux.drop = d; mux.check = chk;
        let ready = false;
        try { await Promise.race([carriers.get(REMOTE_ID).ready, new Promise((_, j) => setTimeout(j, 5000))]); ready = true; } catch (e) {}
        return [dropped, !!mux.reader, ready];
    })()""")
    ck(sl == [1, True, True], "sleep: back in front with a silent stream, it is opened again at once and the session reconnects (%r)" % (sl,))
    # a second hako joins the shared folder's chat: the page lists both, @ completes the
    # other, and a line for it is answered there and shows here
    pid3, fd3 = pty.fork()
    if pid3 == 0:
        os.chdir(PROJ)
        os.execve(HAKO, [HAKO], dict(os.environ, HOME=HOME, HAKO_HAKM=FAKE, TERM="xterm-256color",
                  HAKO_RELAY_URL="http://127.0.0.1:%d" % RP, HAKO_STUDIO_URL=STUDIO, HAKO_NO_BROWSER="1"))
    fcntl.ioctl(fd3, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 400, 0, 0))
    atexit.register(lambda: os.kill(pid3, signal.SIGKILL))
    seen3 = [b""]
    def reader3():
        while True:
            r, _, _ = select.select([fd3], [], [], 0.2)
            if r:
                try: seen3[0] += os.read(fd3, 65536)
                except OSError: return
    threading.Thread(target=reader3, daemon=True).start()
    time.sleep(2.0); os.write(fd3, b"\r"); time.sleep(1.5)        # its own chat at first; then join
    ck(b"starts its own" in seen3[0], "agents: a second hako in the shared folder starts its own chat")
    os.write(fd3, b":join\r"); time.sleep(1.5)
    pg.evaluate("typeof loadAgents === 'function' && loadAgents(true)"); pg.wait_for_timeout(1500)
    ck(pg.locator('#presence .av').count() == 2, "agents: once it joins, the header shows two hakos on the session (%d)" % pg.locator('#presence .av').count())
    pg.fill('#input', '@'); pg.dispatch_event('#input', 'input'); pg.wait_for_timeout(1200)
    ck(pg.locator('#cmdmenu .cmd .n').all_inner_texts() == ['@sho2'], "agents: @ completes the other hako, and only it (%r)" % pg.locator('#cmdmenu .cmd .n').all_inner_texts())
    ROWS = ("[...document.querySelectorAll('#log > *')].filter((e) => e.innerText.includes('Okay, here is'))"
            ".map((e) => (e.querySelector('.who') || {}).innerText || e.className)")
    rows0 = len(pg.evaluate(ROWS))
    pg.fill('#input', '@sho2 TELL from the page'); pg.click('#send')
    try: pg.wait_for_function("%s.length > %d" % (ROWS, rows0), timeout=25000)
    except Exception: pass
    pg.wait_for_timeout(1500)
    rows = pg.evaluate(ROWS)[rows0:]
    told = [l for l in re.sub(rb"\x1b\[[0-9;?]*[A-Za-z]", b"", seen3[0]).decode(errors="replace").splitlines() if "TELL" in l]
    ck(any("TELL from the page" in l for l in told) and any("sho2" in r.lower() for r in rows),
       "agents: @sho2 from the page runs on the other hako, and its answer shows here (%r, %r)" % (rows, told[-2:]))
    # 11-25: each line another hako wrote came twice, its row and a grey "sho2: ..." note
    ck(len(rows) == 1, "agents: and once, as its row, without the terminal's note of it (%r)" % rows)
    # 11-25 on the iPhone, two hakos on one chat: the page kept "thinking" with a stop
    # button after a turn ended. An @name line (above) was echoed to the page as a turn
    # and never got its "done", so the page stayed busy into this one
    n0 = pg.locator('.turn.model').count()
    pg.fill('#input', 'hello with two here'); pg.click('#send')
    try: pg.wait_for_function("document.querySelectorAll('.turn.model').length > %d" % n0, timeout=20000)
    except Exception: pass
    t0 = time.time()
    while time.time() - t0 < 20 and (pg.locator('.thinking').count() or pg.inner_text('#send').strip() != 'send'):
        pg.wait_for_timeout(100)
    lag = time.time() - t0
    ck(lag < 3, "agents: with two hakos on, the turn's end reaches the page at once (%.1fs after its answer)" % lag)
    os.write(fd3, b":q\r"); time.sleep(1.0)
    os.write(fd2, b":remote off\r"); time.sleep(2.0)
    pg.evaluate("window.hakoAccount.show(true)"); pg.wait_for_timeout(1500)
    ck(pg.evaluate(CAR + ".size") == 1 and pg.evaluate(CAR + ".has(%r)" % A),
       "switch: a session gone :remote off lets go of its place here (%d)" % pg.evaluate(CAR + ".size"))
    remote_url = pg.url
    # the same session from Safari's engine: Chromium (signed in) binds a WebKit
    # device to the account, which leaves it signed in without K (as an email or
    # SSO sign-in would); :remote pair's code hands it K
    K = pg.evaluate("(async () => hex(await kvGet('k')))()")
    # a profile on disk, as Safari's is: an in-memory one refuses the page its storage
    # (OPFS, UnknownError) on a box short of memory, which failed every check below (12-04)
    wb = p.webkit.launch_persistent_context(W + "/webkit", bypass_csp=True, viewport={'width': 390, 'height': 844}); wp = wb.new_page()
    werrs = []; wp.on('pageerror', lambda e: werrs.append(str(e)))
    wlog = []
    if os.environ.get("DEBUG"):
        wp.add_init_script("window.hakoDebug = 1")
        wp.on('console', lambda m: wlog.append("%.2f %s" % (time.time() % 100, m.text)))
    wp.goto(STUDIO + "/"); wp.wait_for_timeout(1500)
    wpub = wp.evaluate("(async () => { await relay.signIn(); return hex(relay.pub); })()")
    ck(pg.evaluate("(async (k) => { await relay.signIn(); return (await relay.req('POST', '/v1/bind', k)).status; })(%r)" % wpub) == 200,
       "webkit: a second device joins the account, signed in without the account key")
    mark = len(seen)
    os.write(fd, b":remote pair\r")
    pm = until(rb"(http://localhost:\d+/#pair=([\w-]{22})\.([\w-]{22}))(?![\w-])")
    time.sleep(0.5)
    ck(pm is not None and QRB not in seen[mark:] and b"shows it as a QR code" in seen[mark:],
       "desktop: :remote pair prints its link, no QR until asked")
    if pm:
        wp.goto(pm.group(1).decode())
        # asked from here, not with wait_for_function: it evals in the page, which the page's policy
        # refuses in WebKit even with bypass_csp, and the check then read the page at once (12-22)
        end = time.time() + 15
        while time.time() < end:
            try:
                if wp.evaluate("location.hash.startsWith('#remote=')"): break
            except Exception: pass          # between two pages
            time.sleep(0.2)
        wp.wait_for_load_state(); wp.wait_for_timeout(1500)
        ck(wp.evaluate("(async () => hex(await kvGet('k') || new Uint8Array(0)))()") == K and '#pair=' not in wp.url,
           "webkit: the code hands this browser the account key, and leaves the address bar")
        ck(('#remote=' + base64.urlsafe_b64decode(pm.group(2) + b'==').hex() + '/') in wp.url, "webkit: and opens that session, by its stream (%s)" % wp.url[-50:])
        ck(until(rb"remote: paired") is not None, "desktop: says a browser was paired")
        mark = len(seen)
        os.write(fd, b":remote\r"); time.sleep(4)
        txt = re.sub(rb"\x1b\[[0-9;?]*[A-Za-z]", b"", seen[mark:]).decode("utf-8", "replace")
        ck("under code" in txt and "here now" in txt and "Safari" in txt and "Chrome" in txt and "show a QR code" in txt and "turn off" in txt,
           "desktop: :remote lists the account's browsers (here now), with turn off and a code for a phone %r" % txt[-300:])
        os.write(fd, b"\x1b"); time.sleep(0.6)
        again = wp.evaluate("(async (a) => { try { await pairDevice(a[0], a[1]); return 'took it'; } catch (e) { return e.message; } })(%s)"
                            % [pm.group(2).decode(), pm.group(3).decode()])
        ck(again.startswith("no answer"), "webkit: a code works once (%s)" % again[:40])
        ck("#pair=" not in pg.inner_text('#log'), "page: the pair code never reaches the attached device")
    wp.goto("about:blank"); wp.goto(remote_url); wp.wait_for_timeout(3500)
    if os.environ.get("DEBUG"):
        print("WK dbg2:", wp.evaluate("(() => { hakoTrace('probe'); return window.hakoLog; })()"))
        print("WK dbg:", wp.evaluate("[window.hakoDebug, typeof hakoTrace, (window.hakoLog||[]).length, location.href, typeof REMOTE_ID !== 'undefined' && REMOTE_ID]"))
        print("\n".join(wp.evaluate("window.hakoLog || []")[-40:]))
        print("WK meta:", wp.inner_text('#meta'), "| modals:", [m.inner_text()[:120] for m in wp.locator('.modal').all()])
        print("WK log:", wp.inner_text('#log')[-400:].replace("\n", " / "))
        print("WK state:", wp.evaluate("(async () => { try { await carriers.get(REMOTE_ID).ready; return 'ready'; } catch (e) { return 'err ' + e.message; } })()"))
        print("WK fetch:", wp.evaluate("(async () => { try { const r = await Promise.race([fetch('/api/state'), new Promise((_, j) => setTimeout(() => j(new Error('timeout 6s')), 6000))]); return r.status + ' ' + (await r.text()).slice(0, 80); } catch (e) { return 'err ' + e.message + ' ' + (e.stack || '').slice(0, 300); } })()"))
    ck(wp.evaluate("(() => { const r = [...document.querySelectorAll('#log .turn.user')].find((e) => e.textContent.includes('words from the desk')); return !!r && r.getClientRects().length > 0 && !document.body.classList.contains('landing'); })()"),
       "webkit: the first look at a chat shows what was said before, nothing sent yet (%r)" % wp.inner_text('#log')[:160])
    wp.fill('#input', 'SLOW from safari'); wp.click('#send'); wp.wait_for_timeout(2500)
    ck("SLOW from safari" in wp.inner_text('#log') and wp.inner_text('#send').strip() == 'stop',
       "webkit: the text shows at once and stop is offered")
    said = seen.count(b"a device on your account connected")
    wp.reload(); wp.wait_for_timeout(4000)
    ck(wp.inner_text('#send').strip() == 'stop', "webkit: a reload mid-turn still offers stop")
    ck("SLOW from safari" in wp.inner_text('#log'), "webkit: a reload brings the transcript back")
    kids = ",".join(subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout.split())
    held = subprocess.run(["lsof", "-nP", "-a", "-p", kids, "-iTCP", "-sTCP:LISTEN"], capture_output=True, text=True).stdout if kids else ""
    ck(not held.strip(), "desktop: the curls hako starts do not inherit its listening socket")
    ck(said >= 1 and seen.count(b"a device on your account connected") == said
       and "device on your account" not in wp.inner_text('#log'),
       "desktop: a device that reconnects is announced once, at the desk only")
    wp.click('#send'); wp.wait_for_timeout(3000)
    ck(wp.inner_text('#send').strip() == 'send', "webkit: stop ends it")
    wp.fill('#input', 'hey from safari'); wp.click('#send')
    try:
        wp.wait_for_selector('.turn.model >> nth=-1', timeout=15000); wp.wait_for_timeout(1500)
        ck("hey from safari" in wp.inner_text('#log') and wp.inner_text('#send').strip() == 'send', "webkit: a normal turn streams back")
    except Exception as e:
        ck(False, "webkit: a normal turn streams back (%s)" % str(e)[:60])
    ck(not werrs, "webkit: no JS errors %s" % werrs[:2])
    wb.close()
    # sign-ins at once share one: the relay keeps one token per device, so the
    # page must not hold the one it replaced (the 401 after a GitHub/Google return)
    raced = pg.evaluate("""(async () => {
        const req = relay.req;
        let asked = 0;
        relay.req = (m, path, body) => { if (path === '/v1/auth/challenge') asked++; return req.call(relay, m, path, body); };
        relay.forget();
        try { await Promise.all([relay.signIn(), relay.signIn(), relay.signIn()]); }
        catch (e) { return [e.message]; } finally { relay.req = req; }
        const r = await relay.req('POST', '/v1/webauthn/challenge');
        return asked === 1 && r.status === 200 ? [] : ['challenges ' + asked, 'status ' + r.status];
    })()""")
    ck(raced == [], "page: sign-ins at once share one, and keep the token the relay holds %s" % raced[:3])
    ic = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}); ip = ic.new_page()
    ip.goto(STUDIO + "/#invite=abcde-fghij")
    try: ip.wait_for_selector('.modal', timeout=10000); ip.wait_for_timeout(1500)
    except Exception: pass
    heads = ip.locator('.modal h2').all_inner_texts()
    ck(len(heads) == 1 and "browser" not in heads[0], "page: an invite link opens the account sheet with no notice over it %s" % heads)
    ic.close()
    # GitHub, then Google: Chromium (signed in) adds that id to the account; a
    # fresh browser scans a pair code, signs in with it, comes back and is paired
    for sp, sname, scode in (("github", "GitHub", "good"), ("google", "Google", "4/good")):
        added = pg.evaluate("""(async ([p, code]) => {
            await relay.signIn();
            const s = await relay.req('POST', '/v1/' + p + '/start');
            const st = new URL(s.text).searchParams.get('state');
            return (await relay.req('POST', '/v1/' + p + '/verify', code + ' ' + st + ' -')).text;
        })""", [sp, scode])
        ck(added.split(" ")[0] == pg.evaluate("relay.acct") and added.endswith("old"), "%s: a signed-in browser adds %s to its account" % (sp, sname))
        gc = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}); gp = gc.new_page()
        gerrs = []; gp.on('pageerror', lambda e: gerrs.append(str(e)))
        os.write(fd, b":remote pair\r"); time.sleep(1.5)
        gm = re.findall(rb"http://localhost:\d+/#pair=[\w-]{22}\.[\w-]{22}(?![\w-])", seen)
        if gm:
            gp.goto(gm[-1].decode())
            try:
                gp.click('.modal button:has-text("sign in with %s")' % sname, timeout=10000)
                gp.wait_for_function("location.hash.startsWith('#remote=')", timeout=15000); gp.wait_for_load_state(); gp.wait_for_timeout(1500)
                gp.evaluate(ACCOUNT)
                gp.wait_for_selector('.modal .acctinfo', timeout=10000)
            except Exception: pass
            ck(gp.evaluate("(async () => hex(await kvGet('k') || new Uint8Array(0)))()") == K
               and gp.evaluate("relay.acct") == pg.evaluate("relay.acct"),
               "%s: a fresh browser signs in with %s mid-pairing and gets the account key" % (sp, sname))
            ck("code=" not in gp.url and "#pair=" not in gp.url, "%s: the code and the pair secret leave the address bar" % sp)
            ck(gp.locator('#acct svg').count() == 1 and ("signed in with " + sname) in gp.evaluate("$('acct').textContent")
               and ("signed in with " + sname) in gp.locator('.modal').inner_text(),
               "%s: the menu foot and the sheet say signed in with %s, with its mark" % (sp, sname))
            gdev = gp.evaluate("relay.id")
            gp.locator('.modal button:has-text("sign out")').click(); gp.wait_for_timeout(1500)
            ck(gp.evaluate("(async () => { await relay.signIn(); return relay.acct + '|' + (await kvGet('k') ? 'k' : '') + '|' + (relay.id !== %r); })()" % gdev) == "||true"
               and gp.evaluate("userFoot.account[0]") == "sign in"
               and gdev not in pg.evaluate("(async () => (await relay.req('GET', '/v1/devices')).text)()"),
               "%s: sign out drops the device from the account and forgets the key; the user menu offers sign in" % sp)
            gp.evaluate(ACCOUNT)
            gp.wait_for_selector('.modal h2:has-text("sign in")', timeout=10000)
            ck(gp.locator('.modal .signin button:has-text("sign in with %s") svg' % sname).count() == 1,
               "%s: signed out, the user menu opens sign in, the %s button carries its mark" % (sp, sname))
        else: ck(False, "%s: a second :remote pair code" % sp)
        ck(not gerrs, "%s: no JS errors %s" % (sp, gerrs[:2]))
        gc.close()

    # a new GitHub user: the invite finishes the sign-in (no second trip), the new
    # account's key is made here, and one browser pairs another with its own code
    kq = "(async () => hex(await kvGet('k') || new Uint8Array(0)))()"
    GH["code"] = "fresh"
    nerrs = []
    def fresh():
        c = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}); q = c.new_page()
        q.on('pageerror', lambda e: nerrs.append(str(e))); return c, q
    nc, np_ = fresh()
    np_.goto(STUDIO + "/#signin")
    np_.click('.modal button:has-text("sign in with GitHub")', timeout=10000)
    try: np_.wait_for_selector('.modal button:has-text("continue with GitHub")', timeout=15000)
    except Exception: pass
    hits = GH["hits"]
    ck("needs an invite code" in np_.locator('.modal').inner_text() and np_.locator('.modal input').first.is_visible(),
       "invite: a new GitHub user is asked for an invite, with continue")
    np_.fill('.modal input >> nth=0', invite2)
    np_.click('.modal button:has-text("continue with GitHub")')
    try: np_.wait_for_selector('.modal .acctinfo', timeout=15000)
    except Exception: pass
    nacct = np_.evaluate("relay.acct")
    ck(nacct and nacct != pg.evaluate("relay.acct") and GH["hits"] == hits and "signed in with GitHub" in np_.locator('.modal').inner_text(),
       "invite: continue finishes it, a new account, GitHub not asked again")
    nk = np_.evaluate(kq)
    named = np_.evaluate('''(async () => { const K = await kvGet('k'), r = await relay.req('GET', '/v1/devices');
        const l = r.text.split('\\n').find((x) => x.startsWith(relay.id + ' '));
        if (!l || l.split(' ')[3] === '-') return 'unnamed: ' + r.status + ' ' + r.text.slice(0, 300) + ' id ' + relay.id;
        const b = unb64u(l.split(' ')[3]);
        const n = hk.run('hkw_name_open', cat(K, b), 32 + b.length); return n > 0 ? new TextDecoder().decode(hk.out(n)) : ''; })()''')
    ck(len(nk) == 64 and named.startswith("browser:") and "does not hold" not in np_.locator('.modal').inner_text(),
       "key: a new account's key is made here, and the browser lists itself sealed (%s)" % named)
    np_.locator('.modal .opt:has-text("add a device")').click()
    np_.wait_for_selector('.modal svg.qr', timeout=10000)
    plink = np_.locator('.modal input.pairlink').input_value()
    ck(re.search(r"#pair=%s\.[\w-]{22}$" % re.escape(base64.urlsafe_b64encode(bytes.fromhex(np_.evaluate("relay.id"))).rstrip(b"=").decode()), plink) is not None,
       "pair: add a device on a browser shows a QR and a link to its own pair code")
    xc, xp = fresh()
    xp.goto(plink)
    try:
        xp.click('.modal button:has-text("sign in with GitHub")', timeout=10000)
        xp.wait_for_selector('.modal .note:has-text("added")', timeout=15000)
        np_.wait_for_selector('.modal .note:has-text("added. it holds")', timeout=5000)
    except Exception: pass
    ck(xp.evaluate(kq) == nk and xp.evaluate("relay.acct") == nacct and np_.locator('.modal svg.qr').count() == 0,
       "pair: another browser opens it, signs in, and gets the key from the first browser")
    np_.click('.modal > .x')              # a phone shuts a sheet at its corner
    # a holder is left (xp): a third browser waits for a pairing; once none is left, it makes the key
    np_.evaluate("hakoAccount.signOut()"); np_.wait_for_timeout(1000)
    yc, yp = fresh()
    yp.goto(STUDIO + "/#signin")
    yp.click('.modal button:has-text("sign in with GitHub")', timeout=10000)
    try: yp.wait_for_selector('.modal .acctinfo', timeout=15000)
    except Exception: pass
    ck(yp.evaluate("relay.acct") == nacct and yp.evaluate(kq) == "" and "does not hold" in yp.locator('.modal').inner_text(),
       "key: while another browser holds it, a new one waits for a pairing")
    yp.click('.modal > .x')
    xp.evaluate("hakoAccount.signOut()"); xp.wait_for_timeout(1000)
    yp.evaluate(ACCOUNT)
    try: yp.wait_for_selector('.modal .acctinfo', timeout=10000)
    except Exception: pass
    yk = yp.evaluate(kq)
    ck(len(yk) == 64 and yk != nk and "does not hold" not in yp.locator('.modal').inner_text(),
       "key: once no device or passkey holds it, the browser makes a new one")
    ck(not nerrs, "invite/pair: no JS errors %s" % nerrs[:2])
    for c in (nc, xc, yc): c.close()
    pg.click('#tab-chat'); pg.wait_for_timeout(2000)
    ck('#remote=' not in pg.url and pg.locator('#mode-chat.on').count() == 1, "page: chat goes back to this browser's own agent")
    # this browser's chats keep their pin beside the chat too (the worker's .mark), like hako does
    wm = pg.evaluate("""async () => {
        const d = '/hako/.hako/projects/-workspace/sessions', id = '6aea0000beef';
        await fetch('/api/upload?dir=' + encodeURIComponent(d) + '&name=' + id + '.jsonl', { method: 'POST', body: new Blob(['{"role":"user","content":"wasm pin"}\\n']) });
        const okp = async (b) => (await (await fetch('/api/session/mark', { method: 'POST', body: b })).json()).ok;
        const ok = await okp(id + '\\npinned'), bad = await okp('nope\\npinned'), odd = await okp(id + '\\nweird');
        const s = (await (await fetch('/api/sessions')).json()).sessions.find((x) => x.id === id);
        await fetch('/api/session/delete', { method: 'POST', body: id });
        const gone = !(await (await fetch('/api/sessions')).json()).sessions.some((x) => x.id === id);
        return [ok, bad, odd, s && s.mark, gone];
    }""")
    ck(wm[:5] == [True, False, False, "pinned", True], "chat: the browser's own chats take a pin (and refuse a missing chat or an odd mark) %s" % wm)
    pg.wait_for_timeout(1500)
    # 12-04 (the user): "leave the code chats in the code pane so it's just regular chats there"
    ck(pg.locator('#projects').is_hidden() and pg.locator('#here').is_visible()
       and pg.locator('#sessions .sess.k-code').count() == 0,
       "page: signed in, chat lists this browser's chats only, the code sessions are under code")
    pg.click('#tab-code'); pg.wait_for_timeout(3000)
    ck(pg.locator('#here').is_hidden() and pg.locator('#project-list .sess.k-code').count() == 1, "page: code lists code sessions only")
    ck('#remote=' not in pg.url and pg.locator('.modal').count() == 0 and "proj" in pg.inner_text('#project-list')
       and "add a device" not in pg.inner_text('#project-list') and pg.locator('#chooser').is_visible()
       and "proj" in pg.inner_text('#chooser') and "add a device" in pg.inner_text('#chooser')
       and pg.locator('#newsess').is_visible() and pg.locator('#form').is_hidden(),
       "page: code lists the sessions in recents; the code landing lists them, with a new session and add a device to tap, no box to type in, no popup")
    # 12-10, the user: every row read "new", and a tap on one did "literally nothing" (it moved a
    # check mark). Each row says its chat, learned from the session, and a tap opens it
    try: pg.wait_for_function("(() => { const n = document.querySelector('#chooser .pick[data-code] .nm'); return n && n.textContent !== 'proj'; })()", timeout=10000)
    except Exception: pass
    rowt = pg.evaluate("[...document.querySelectorAll('#chooser .pick[data-code]')].map((b) => [b.querySelector('.nm').textContent, b.querySelector('.sub').textContent])")
    ck(len(rowt) == 1 and rowt[0][0] not in ("proj", "") and rowt[0][1].startswith("proj \u00b7 "),
       "page: the code landing's row is the session's chat over its folder and computer %s" % rowt)
    pg.locator('#chooser button:has-text("add a device")').click()
    ck(":remote on" in pg.locator('.modal').inner_text(), "page: add a device says to run :remote on in the folder")
    pg.click('.modal > .x')
    lt = pg.evaluate("[codeLanding(), codeList.length, document.querySelectorAll('#chooser .pick[data-code]').length, document.getElementById('chooser').hidden, location.hash]")
    try:
        pg.locator('#chooser .pick[data-code]').first.click(timeout=8000); pg.wait_for_timeout(3000)
    except Exception as e: lt.append(str(e)[:80])
    ck('#remote=' in pg.url and not pg.evaluate("codeLanding()"), "page: a tap on a session on the code landing opens it %s" % lt)
    # the computer's upload dies while its download lives (the relay still lists it online):
    # hako must notice on the next keepalive and reconnect, or every reply vanishes.
    # The page holds a live session, mid-turn: hako's reconnect drops every session and the
    # page was not told, so it kept sealing for one hako no longer had (1 run in 3, when its
    # session predated the reconnect), or stayed "working" with the turn's "done" lost and
    # queued every new line. Now hako asks it to handshake again (HR_AGAIN) once linked.
    pg.locator('#project-list button:has-text("proj")').click(); pg.wait_for_timeout(3000)
    ck('#remote=' in pg.url, "page: a session in the list opens it")
    turns = pg.locator('.turn.model').count()
    pg.fill('#input', 'hey before the upload died'); pg.click('#send')
    try: pg.wait_for_function("document.querySelectorAll('.turn.model').length > %d" % turns, timeout=20000)
    except Exception: pass
    ups = subprocess.run(["pgrep", "-P", str(pid), "-f", "/v1/up"], capture_output=True, text=True).stdout.split()
    told = seen.count(b"a device on your account connected")
    for u in ups: os.kill(int(u), signal.SIGKILL)
    ups2 = []
    for _ in range(120):                       # the relay's keepalive comes every 25 s
        ups2 = subprocess.run(["pgrep", "-P", str(pid), "-f", "/v1/up"], capture_output=True, text=True).stdout.split()
        if ups2 and ups2 != ups: break
        pg.wait_for_timeout(500)
    pg.wait_for_timeout(1500)
    turns = pg.locator('.turn.model').count()
    pg.fill('#input', 'hey after the upload died'); pg.click('#send')
    try:
        pg.wait_for_function("document.querySelectorAll('.turn.model').length > %d" % turns, timeout=20000)
        ck(len(ups) == 1 and len(ups2) == 1 and ups2 != ups, "desktop: a dead upload reconnects, and the session answers again")
        ck(seen.count(b"a device on your account connected") == told,
           "desktop: a device it already announced reconnects quietly after its own relay link dropped")
    except Exception as e:
        ck(False, "desktop: a dead upload reconnects, and the session answers again (%s %s %s)" % (ups, ups2, str(e)[:50]))
    # the page's own stream dies (a network change, a phone waking up): another stream for the
    # same device takes its place at the relay, then goes away. The page must come back by itself
    pg.evaluate("""(() => { const c = new AbortController();
        fetch(RELAY_URL + '/v1/down', { headers: { Authorization: 'Bearer ' + relay.token }, signal: c.signal })
            .then(() => setTimeout(() => c.abort(), 300), () => {}); })()""")
    pg.wait_for_timeout(7000)
    ck(pg.locator('.modal').count() == 0 and "hey after the upload died" in pg.inner_text('#log'),
       "page: a dropped connection comes back by itself, transcript and all, no dialog")
    turns = pg.locator('.turn.model').count()
    try:
        pg.fill('#input', 'hey after the drop'); pg.click('#send', timeout=5000)
        pg.wait_for_function("document.querySelectorAll('.turn.model').length > %d" % turns, timeout=20000)
        ck(True, "page: after coming back, a turn answers")
    except Exception as e:
        ck(False, "page: after coming back, a turn answers (%s)" % str(e)[:60])
    # the page's token is gone (eight newer sign-ins of this device pushed it out): the stream
    # drops, the reconnect gets a 401, signs in again and comes back
    emark = len(errs)
    stale = pg.evaluate("""(async () => { const old = relay.token, at = relay.at;
        for (let i = 0; i < 8; i++) { relay.forget(); await relay.signIn(); }
        const fresh = relay.token;
        Object.assign(relay, { token: old, at }); relay.keep(Object.assign(relay.kept(), { token: old }));
        const c = new AbortController();
        fetch(RELAY_URL + '/v1/down?s=' + relay.tag, { headers: { Authorization: 'Bearer ' + fresh }, signal: c.signal })
            .then(() => setTimeout(() => c.abort(), 300), () => {});
        return old; })()""")
    pg.wait_for_timeout(8000)
    errs[emark:] = [e for e in errs[emark:] if "status of 401" not in e]   # the browser logs the 401 it was meant to get
    turns = pg.locator('.turn.model').count()
    try:
        pg.fill('#input', 'hey with a new token'); pg.click('#send', timeout=5000)
        pg.wait_for_function("document.querySelectorAll('.turn.model').length > %d" % turns, timeout=20000)
        ck(pg.evaluate("relay.token") != stale and pg.locator('.modal').count() == 0,
           "page: a token the relay replaced is dropped on the 401, signed in again, and the session answers")
    except Exception as e:
        ck(False, "page: a token the relay replaced is dropped on the 401, signed in again, and the session answers (%s)" % str(e)[:60])
    # an image pasted on the phone crosses the relay sealed and lands in the desk's images dir;
    # 600 KB of noise, so it spans many frames
    pg.evaluate("""(() => { const n = 600000, b = new Uint8Array(n); for (let i = 0; i < n; i++) b[i] = (i * 2654435761) >>> 24;
        b.set([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
        const dt = new DataTransfer(); dt.items.add(new File([b], 'image.png', { type: 'image/png' }));
        $('input').dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); })()""")
    turns = pg.locator('.turn.model').count()
    try: pg.wait_for_function("$('send').textContent.trim() === 'send'", timeout=15000)
    except Exception: pass
    pg.fill('#input', 'see this'); pg.click('#send')
    try: pg.wait_for_function("document.querySelectorAll('.turn.model').length > %d" % turns, timeout=30000)
    except Exception: pass
    imgs = glob.glob(HOME + "/.hako/projects/*/images/*.png")
    ck("see this [image #1]" in pg.inner_text('#log') and any(os.path.getsize(i) == 600000 for i in imgs),
       "page: a pasted image crosses the relay whole and the message names it (%s | tray %r | %r)"
       % ([os.path.getsize(i) for i in imgs], pg.inner_text('#tray'), pg.inner_text('#log')[-160:]))
    try: pg.wait_for_function("$('send').textContent.trim() === 'send'", timeout=15000)
    except Exception: pass
    pg.click('#tab-chat'); pg.wait_for_timeout(2500)
    pg.click('#tab-code')
    try: pg.wait_for_selector('#chooser .pick[data-code]', timeout=10000)
    except Exception:
        print("DEBUG", errs[:3], pg.evaluate("(() => { try { renderChooser(); } catch (e) { return 'throws: ' + e.message; } return [codeLanding(), codeList.length, document.getElementById('chooser').innerHTML.slice(0, 200)]; })()"))
        raise
    pg.locator('#chooser .pick[data-code]').first.click(); pg.wait_for_timeout(2500)
    ck('#remote=' in pg.url and 'see this [image #1]' in pg.inner_text('#log'), "page: from this browser's chats to code and back into its session, transcript and all")
    # 12-10, the user: in the app the menu has every chat at once, each session open on a
    # computer (remote on) and the phone's own, as Claude's app does; a browser keeps them apart
    ap = ctx.new_page(); ap.set_viewport_size({'width': 390, 'height': 844})
    aerrs = []; ap.on('pageerror', lambda e: aerrs.append(str(e)))
    ap.add_init_script("window.webkit = { messageHandlers: { say: { postMessage: () => {} } } };")
    ap.goto(STUDIO + "/"); ap.wait_for_timeout(4000)
    try: ap.wait_for_function("document.querySelectorAll('#project-list .sess[data-code]').length > 0", timeout=10000)
    except Exception: pass
    vis = lambda sel: ap.evaluate("(() => { const e = document.querySelector('%s'); return !!e && !e.hidden && getComputedStyle(e).display !== 'none'; })()" % sel)
    inchat = [ap.evaluate("ONE_LIST"), ap.evaluate("!REMOTE_ID"), vis('#projects'), vis('#here'), ap.locator('#project-list .sess[data-code]').count()]
    shots = os.environ.get('SHOTS')
    # 12-11, the user's second video: on code's landing each row's folder sat centered under
    # its name (the greeting's .sub rule), the list was squeezed to two rows under an empty
    # half below the composer, and a picture behind the chat went black with the menu out
    ap.evaluate("document.getElementById('mode-code').click()"); ap.wait_for_timeout(2500)
    ap.evaluate("settings.backdrop = 'dusk'; paintBackdrop()")
    land = ap.evaluate("""(() => { const c = document.getElementById('chooser'), b = c.querySelector('.pick[data-code]');
        const n = b.querySelector('.nm').getBoundingClientRect(), u = b.querySelector('.sub').getBoundingClientRect();
        const al = getComputedStyle(b.querySelector('.sub')).textAlign;
        return [Math.round(u.left - n.left) + (al === 'center' ? 999 : 0), Math.round(b.getBoundingClientRect().height), c.scrollHeight <= c.clientHeight + 1,
                Math.round(c.getBoundingClientRect().bottom), Math.round(document.getElementById('form').getBoundingClientRect().top),
                Math.round(c.getBoundingClientRect().height - [...c.children].reduce((h, x) => h + x.getBoundingClientRect().height, 0))]; })()""")
    if shots: ap.screenshot(path=shots + "/app-landing.png")
    ap.evaluate("document.body.classList.add('nav')"); ap.wait_for_timeout(400)
    navbg = ap.evaluate("getComputedStyle(document.querySelector('main')).backgroundColor")
    if shots: ap.screenshot(path=shots + "/app-drawer.png")
    ap.evaluate("document.body.classList.remove('nav'); settings.backdrop = 'none'; paintBackdrop()")
    ck(land[0] == 0 and land[1] <= 64 and land[2] and land[5] <= 20, "app: code's landing rows are a name over its folder, left-aligned, and every session shows without scrolling %s" % land)
    ck(navbg in ("rgba(0, 0, 0, 0)", "transparent"), "app: with a picture behind the chat, the page slid aside by the menu still shows it (%s)" % navbg)
    # 12-25, the user: on code "it should be a start a new session smaller bubble". The hako at the desk
    # begins one beside its own (POST /api/spawn): the same folder, a chat of its own, every tool
    # asking, ended from its own menu. A hako from before that says it cannot
    before = ap.evaluate("codeList.map((c) => c.id)")
    can = ap.evaluate("(async () => (await (await carrierFor(codeList[0].id).fetch('/api/state')).json()).caps.includes('spawn'))()")
    ap.click('#newsess')
    if can:
        began = lambda: subprocess.run(['pgrep', '-P', str(pid), '-f', '--', '--linked'], capture_output=True, text=True).stdout.split()
        try: ap.wait_for_function("REMOTE_ID && caps.has('end')", timeout=30000)
        except Exception: pass
        nid = ap.evaluate("REMOTE_ID")
        st = ap.evaluate("(async () => { const j = await (await fetch('/api/state')).json(); return [j.dir, !!j.shared, j.remote, j.yolo, j.caps.includes('spawn')]; })()")
        ap.fill('#input', 'begun from the phone'); ap.click('#send')
        try: ap.wait_for_function("/Okay/.test(log.innerText)", timeout=20000)
        except Exception: pass
        ck(nid and nid not in before and st == [PROJ, False, 1, 0, False] and "Okay" in ap.evaluate("log.innerText") and len(began()) == 1,
           "app: code's bubble begins a session in the shared folder, its own chat, every tool asking (%s, %s, %s)" % (nid, st, began()))
        ck(until(rb"a second session began in this folder", 5) is not None and b"begun from the phone" not in seen, "desktop: says one began, and its own chat stays as it was")
        ap.click('#more'); ap.click('.pop button:has-text("end this session")'); ap.click('.modal button:has-text("end it")')
        end = time.time() + 10
        while began() and time.time() < end: time.sleep(0.1)
        ap.wait_for_timeout(1500)
        ck(not began() and ap.evaluate("codeLanding() && codeList.map((c) => c.id)") == before, "app: ended from its menu, its hako is gone and so is its row (%s, %s)" % (began(), ap.evaluate("codeList.map((c) => c.id)")))
    else:
        try: ap.wait_for_selector('.modal h2:has-text("new session")', timeout=10000)
        except Exception: pass
        ck("too old" in ap.inner_text('.modal'), "app: with a hako from before it, code's bubble says so")
        ap.click('.modal > .x')
    ap.evaluate("document.getElementById('mode-chat').click()"); ap.wait_for_timeout(1500)
    ap.evaluate("document.querySelector('#project-list .sess[data-code]').click()"); ap.wait_for_timeout(3000)   # the drawer is shut at a phone's width
    # every folder's chats on the phone: the open folder's with its menu, another's opens there
    ap.evaluate("""phoneChats = [{ id: 'x1', title: 'a phone chat', mtime: Date.now() / 1000, dir: '/workspace', here: true },
        { id: 'x2', title: 'one in downloads', mtime: Date.now() / 1000 - 60, dir: '/Downloads', here: false }]; renderSessions()""")
    incode = [ap.evaluate("!!REMOTE_ID"), vis('#projects'), vis('#here'), ap.evaluate("[...document.querySelectorAll('#sessions .sess.k-chat .nm')].map((n) => n.textContent)")]
    if shots:
        ap.evaluate("document.body.classList.add('nav')"); ap.wait_for_timeout(400); ap.screenshot(path=shots + "/app-drawer-code.png"); ap.evaluate("document.body.classList.remove('nav')")
    ap.evaluate("window.__opened = null; window.hakoShell = { open: (d, i) => { window.__opened = [d, i, REMOTE_ID]; } }")
    ap.evaluate("(() => { const b = [...document.querySelectorAll('#sessions .sess.k-chat')].find((x) => x.textContent.includes('downloads')); if (b) b.click(); })()"); ap.wait_for_timeout(800)
    opened = ap.evaluate("window.__opened")
    pg.evaluate("listFor.set('', [{ id: 'x1', title: 'a phone chat', mtime: Date.now() / 1000 }]); renderSessions()")
    browser = pg.evaluate("[!!REMOTE_ID, ONE_LIST, [...document.querySelectorAll('#sessions .nm')].map((n) => n.textContent)]")
    ck(inchat[:4] == [True, True, True, True] and inchat[4] >= 1, "app: in chat, the menu lists the sessions on your computers above the phone's chats %s" % inchat)
    ck(incode[:3] == [True, True, True] and incode[3] == ['a phone chat', 'one in downloads'], "app: in a code session, the phone's own chats from every folder are still in the menu %s" % incode)
    ck(opened == ['/Downloads', 'x2', ''], "app: a phone chat in another folder opens there, on the phone (%s)" % opened)
    ck(not browser[1] and 'a phone chat' not in browser[2], "page: a browser keeps chat and code apart, as before %s" % browser)
    ck(not aerrs, "app: no JS errors %s" % aerrs[:2])
    ap.close()
    ck(not errs, "page: no JS errors %s" % errs[:2])
    b.close()

store = open(W + "/relay/store").read() if os.path.exists(W + "/relay/store") else ""
ck(store.count("\nb ") + store.startswith("b ") >= 2 and "hey from" not in store, "relay: stores keys and bindings, no content")
# whole ids only: a random hex hash in the store holds "4242" now and then (a flake, 12-01)
ck(store.count("\nl ") + store.startswith("l ") == 3 and not re.search(r"\b(4242|5151|110169)\b|octo|kat |ya29|GOCSPX", store), "relay: GitHub and Google are one keyed hash each, no id, name or token")
print("\n".join(res))
bad = [r for r in res if r.startswith("FAIL")]
if bad:
    print("logs in", W); sys.exit(1)
print("remote-test: all passed")
