#!/usr/bin/env python3
"""A code session from a phone on a slow line. A real `hako` runs `:remote on` in a
pty against a local relay; the page's side goes through tools/chaosproxy.py with a
one-way delay (D ms, a cellular trip), and is cut or muted by hand: cut is the phone
closing its sockets while the app was away, muted is a network change that leaves
the stream open and silent. Headless Chromium, a virtual passkey, a fake engine.

12-09 (the user, on the phone all day: "feel the most caught up instantly"): back
after a network change, a reply sent while away took 21.6 s to show, and a line sent
on the dead stream waited for the 40 s stale mark; a reload in a chat showed the
greeting for a second before the chat. Needs playwright + chromium, a built
../hako-code/hako, relay/relay and a `make site RELAY_URL=http://127.0.0.1:18990`
dist (make phone-test does all). Env: D (150), AWAY (20)."""
import os, re, sys, time, pty, fcntl, termios, struct, select, signal, subprocess, tempfile, threading
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("pip install playwright && playwright install chromium")
R = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
HAKO = os.environ.get("HAKO_BIN") or R + "/hako-code/hako"; FAKE = R + "/hako-code/tools/tty/fakehakm.py"
RELAY = R + "/hako-studio/relay/relay"; DIST = os.environ.get("DIST") or R + "/hako-studio/dist-phone"
RP, PP, SP = 18993, 18990, 8994
D, AWAY = int(os.environ.get("D", "150")), int(os.environ.get("AWAY", "20"))
STUDIO = "http://localhost:%d" % SP
for f in (HAKO, RELAY, DIST + "/index.html"):
    if not os.path.exists(f): sys.exit("missing " + f)
W = tempfile.mkdtemp(prefix="phone-"); HOME = W + "/home"; PROJ = os.path.realpath(W) + "/proj"
os.makedirs(HOME + "/.hako/models/hako-sho"); os.makedirs(PROJ)
open(HOME + "/.hako/models/hako-sho/hako-sho.mlf2", "w").write("fake")
open(HOME + "/.hakorc", "w").write("ai_provider=mithraeum\nai_model=hako-sho\nshow_splash=0\nai_auto_approve=1\n")
slug = PROJ.replace("/", "-"); os.makedirs(HOME + "/.hako/projects/" + slug)
open(HOME + "/.hako/projects/" + slug + "/trust", "w").write("granted=%d\n" % int(time.time()))
procs = []
def bg(args, log, env=None):
    p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=open(W + "/" + log, "w"), stderr=subprocess.STDOUT, env=env)
    procs.append(p); return p
import atexit; atexit.register(lambda: [p.kill() for p in procs])
invite = subprocess.check_output([RELAY, "invite", "1", "-d", W + "/relay"]).decode().split()[0]
bg([RELAY, "-p", str(RP), "-d", W + "/relay", "-o", STUDIO, "-l", "300", "--dev"], "relay.log")
CTL = W + "/ctl"          # no random cuts: the flag file never exists
bg(["python3", HERE + "/chaosproxy.py", str(PP), str(RP), str(D), "1e6", "1e6", "1"], "proxy.log",
   dict(os.environ, CHAOS_FLAG=W + "/never", CHAOS_CTL=CTL))
bg(["python3", R + "/hako-studio/tools/serve-static.py", DIST, str(SP)], "static.log")
time.sleep(0.8)
pid, fd = pty.fork()
if pid == 0:
    os.chdir(PROJ)
    os.execve(HAKO, [HAKO], dict(os.environ, HOME=HOME, HAKO_HAKM=FAKE, TERM="xterm-256color",
              HAKO_RELAY_URL="http://127.0.0.1:%d" % RP, HAKO_STUDIO_URL=STUDIO, HAKO_NO_BROWSER="1"))
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 400, 0, 0))
atexit.register(lambda: os.kill(pid, signal.SIGKILL))
seen = b""
def reader():
    global seen
    while True:
        r, _, _ = select.select([fd], [], [], 0.2)
        if r:
            try: seen += os.read(fd, 65536)
            except OSError: return
threading.Thread(target=reader, daemon=True).start()
def until(pat, secs=15):
    end = time.time() + secs
    while time.time() < end:
        time.sleep(0.1)
        m = re.search(pat, re.sub(rb"\x1b\[[0-9;?]*[A-Za-z]", b"", seen))
        if m: return m
    return None
time.sleep(2.0)
for i in range(8):                        # a chat long enough to scroll on a phone
    os.write(fd, ("desk line %d\r" % i).encode()); until(rb"desk line %d[\s\S]*worked for" % i, 20)
os.write(fd, b":remote on 8997\r")
m = until(rb"(http://localhost:\d+/#link=[\w-]{43}\.[\w-]{22})(?![\w-])")
if not m: sys.exit("FAIL no link from :remote on")
res = []
def ck(c, what): res.append(("ok  " if c else "FAIL") + " " + what)
# what the screen shows, every frame: the greeting, and how many rows
TL = r"""(() => { const tl = window.__tl = []; let last = {};
    const frame = () => { const log = document.getElementById('log'), b = document.body;
        if (b && log) { const s = { land: b.classList.contains('landing'), rows: log.querySelectorAll('.turn').length };
            for (const k in s) if (s[k] !== last[k]) tl.push([performance.now(), k, s[k]]); last = s; }
        requestAnimationFrame(frame); };
    requestAnimationFrame(frame); })()"""
HIDE = """(h) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h });
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => h ? 'hidden' : 'visible' });
    document.dispatchEvent(new Event('visibilitychange')); }"""
TOPROW = """(() => { const r = log.getBoundingClientRect(); const e = [...log.querySelectorAll('.turn')].find((x) => x.getBoundingClientRect().bottom > r.top + 2);
    return e ? e.textContent.slice(0, 40) : ''; })()"""
def shows(pg, text, secs):
    t0 = time.time()
    try: pg.wait_for_function("(t) => [...document.querySelectorAll('#log .turn')].some((e) => e.textContent.includes(t))", arg=text, timeout=secs * 1000)
    except Exception: return None
    return time.time() - t0
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 700}, has_touch=True, is_mobile=True)
    ctx.add_init_script(TL)
    pg = ctx.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    cdp = ctx.new_cdp_session(pg); cdp.send('WebAuthn.enable')
    cdp.send('WebAuthn.addVirtualAuthenticator', {'options': {'protocol': 'ctap2', 'transport': 'internal',
             'hasResidentKey': True, 'hasUserVerification': True, 'isUserVerified': True, 'hasPrf': True,
             'automaticPresenceSimulation': True}})
    pg.goto(m.group(1).decode()); pg.wait_for_selector('.modal', timeout=10000); pg.wait_for_timeout(1500)
    pg.fill('.modal input >> nth=0', invite); pg.click('.modal button:has-text("new account")')
    pg.wait_for_selector('.modal .note:has-text("linked")', timeout=30000)
    if not until(rb"remote: linked", 20): sys.exit("FAIL the computer never linked")
    pg.goto(STUDIO + "/"); pg.wait_for_timeout(2500)
    pg.evaluate("settings.browser_notice = true; saveSettings(); document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    pg.evaluate("document.getElementById('mode-code').click()")
    pg.wait_for_function("[...document.querySelectorAll('#project-list .sess[data-code]')].some(x => x.dataset.folder === 'proj')", timeout=30000)
    pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    pg.evaluate("[...document.querySelectorAll('#project-list .sess[data-code]')].find((x) => x.dataset.folder === 'proj').click()")
    ck(shows(pg, "desk line 7", 60) is not None, "the chat opens over a slow line (%d ms each way)" % D)
    pg.wait_for_timeout(3000)

    # a reload in the chat (iOS ended the page): the chat, never the greeting first
    pg.reload()
    took = shows(pg, "desk line 7", 60)
    pg.wait_for_timeout(2000)
    tl = pg.evaluate("__tl")
    greet = [round(e[0]) for e in tl if e[1] == 'land' and e[2] is True]
    ck(took is not None and not greet, "a reload in a chat draws the chat, no greeting flashed before it (greeting at %s ms, chat in %.1f s)" % (greet, took or -1))

    def away(how, k):
        pg.evaluate("(() => { log.scrollTop = Math.round(log.scrollHeight / 3); log.dispatchEvent(new Event('scroll')); })()")
        pg.wait_for_timeout(600)
        top0 = pg.evaluate(TOPROW)
        pg.evaluate(HIDE, True)
        open(CTL + "." + how, "w").write("1"); time.sleep(0.5)
        os.write(fd, ("said while away %d\r" % k).encode()); until(rb"said while away %d[\s\S]*worked for" % k, 20)
        time.sleep(max(0, AWAY - 2))
        pg.evaluate(HIDE, False)
        took = shows(pg, "said while away %d" % k, 60)
        pg.wait_for_timeout(2500)
        return took, top0 == pg.evaluate(TOPROW)
    took, kept = away("cut", 1)
    ck(took is not None and took < 5 and kept, "back after %d s (the phone closed the sockets): what was said shows in %.1f s, on the same line (%s)" % (AWAY, took or -1, kept))
    took, kept = away("mute", 2)
    ck(took is not None and took < 9 and kept, "back after %d s (a network change left the stream silent): what was said shows in %.1f s, on the same line (%s)" % (AWAY, took or -1, kept))

    # a line sent on a stream that went silent while the app was in front (walking out of Wi-Fi)
    pg.wait_for_timeout(1500)
    open(CTL + ".mute", "w").write("1"); time.sleep(0.5)
    m0 = pg.evaluate("document.querySelectorAll('#log .turn.model').length")
    t0 = time.time()
    pg.fill('#input', 'sent on a dead line'); pg.press('#input', 'Enter')
    try:
        pg.wait_for_function("(m0) => document.querySelectorAll('#log .turn.model').length > m0 && [...document.querySelectorAll('#log .turn.user')].some((e) => e.textContent.includes('sent on a dead line'))", arg=m0, timeout=60000)
        took = time.time() - t0
    except Exception: took = None
    ck(took is not None and took < 12, "a line sent on a stream that went silent is answered in %.1f s, not at the 40 s mark" % (took or -1))
    n = pg.evaluate("[...document.querySelectorAll('#log .turn.user')].filter((e) => e.textContent.includes('sent on a dead line')).length")
    ck(n == 1 and len(re.findall(rb"sent on a dead line", re.sub(rb"\x1b\[[0-9;?]*[A-Za-z]", b"", seen))) >= 1, "and it is shown once (%d)" % n)
    ck(not errs, "no page errors %s" % errs[:2])
    b.close()
for r in res: print(r)
bad = [r for r in res if r.startswith("FAIL")]
print("RESULT: %s" % ("FAIL" if bad else "PASS"))
sys.exit(1 if bad else 0)
