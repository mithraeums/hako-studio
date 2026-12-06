#!/usr/bin/env python3
"""Code sessions over the relay while both sides keep losing their connections.
A real `hako` runs `:remote on` in a pty against a local relay; a proxy on each
side (tools/chaosproxy.py) cuts every live connection every LO-HI seconds (the
computer's side half as often) and now and then refuses new ones for a second or
three. Headless Chromium makes an account with a virtual passkey, opens the code
session and sends N lines, one turn at a time. Every line must reach hako once,
be shown once and be answered; the page must never stay busy. Fake engine.

12-05: under these cuts 2 to 3 of 10 lines were lost (an upload that failed was
dropped, a request in flight was failed and its line went at the redraw). Needs
playwright + chromium, a built ../hako-code/hako, relay/relay and a
`make site RELAY_URL=http://127.0.0.1:18890` dist (make chaos-test does all).
Env: N (10), LO (1), HI (4), SEED (1)."""
import json, os, re, sys, time, pty, fcntl, termios, struct, select, signal, subprocess, tempfile, threading
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("pip install playwright && playwright install chromium")
R = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
HAKO = os.environ.get("HAKO_BIN") or R + "/hako-code/hako"; FAKE = R + "/hako-code/tools/tty/fakehakm.py"
RELAY = R + "/hako-studio/relay/relay"; DIST = R + "/hako-studio/dist-chaos"
RP, PP, DP, SP = 18893, 18890, 18891, 8894
N, LO, HI, SEED = int(os.environ.get("N", "10")), float(os.environ.get("LO", "1")), float(os.environ.get("HI", "4")), int(os.environ.get("SEED", "1"))
STUDIO = "http://localhost:%d" % SP
for f in (HAKO, RELAY, DIST + "/index.html"):
    if not os.path.exists(f): sys.exit("missing " + f)
W = tempfile.mkdtemp(prefix="chaos-"); HOME = W + "/home"; PROJ = os.path.realpath(W) + "/proj"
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
FLAG = W + "/chaos.on"
cenv = dict(os.environ, CHAOS_FLAG=FLAG)
bg(["python3", HERE + "/chaosproxy.py", str(PP), str(RP), "60", str(LO), str(HI), str(SEED)], "cuts-page.log", cenv)
bg(["python3", HERE + "/chaosproxy.py", str(DP), str(RP), "25", str(LO * 1.5), str(HI * 1.5), str(SEED + 1)], "cuts-desk.log", cenv)
bg(["python3", R + "/hako-studio/tools/serve-static.py", DIST, str(SP)], "static.log")
time.sleep(0.8)
pid, fd = pty.fork()
if pid == 0:
    os.chdir(PROJ)
    os.execve(HAKO, [HAKO], dict(os.environ, HOME=HOME, HAKO_HAKM=FAKE, TERM="xterm-256color",
              HAKO_RELAY_URL="http://127.0.0.1:%d" % DP, HAKO_STUDIO_URL=STUDIO, HAKO_NO_BROWSER="1"))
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
for i in range(3):                       # a chat with some history before the page looks
    os.write(fd, ("desk line %d\r" % i).encode()); until(rb"desk line %d[\s\S]*worked for" % i, 20)
os.write(fd, b":remote on 8897\r")
m = until(rb"(http://localhost:\d+/#link=[\w-]{43}\.[\w-]{22})(?![\w-])")
if not m: sys.exit("FAIL no link from :remote on")
fails = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    cdp = ctx.new_cdp_session(pg); cdp.send('WebAuthn.enable')
    cdp.send('WebAuthn.addVirtualAuthenticator', {'options': {'protocol': 'ctap2', 'transport': 'internal',
             'hasResidentKey': True, 'hasUserVerification': True, 'isUserVerified': True, 'hasPrf': True,
             'automaticPresenceSimulation': True}})
    pg.goto(m.group(1).decode()); pg.wait_for_selector('.modal', timeout=10000); pg.wait_for_timeout(1500)
    pg.fill('.modal input >> nth=0', invite); pg.click('.modal button:has-text("new account")')
    pg.wait_for_selector('.modal .note:has-text("linked")', timeout=20000)
    if not until(rb"remote: linked", 20): sys.exit("FAIL the computer never linked")
    pg.goto(STUDIO + "/"); pg.wait_for_timeout(1500)
    pg.evaluate("settings.browser_notice = true; saveSettings(); document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    pg.evaluate("document.getElementById('mode-code').click()")
    pg.wait_for_function("[...document.querySelectorAll('#project-list > .sess')].some(x => (x.querySelector('.nm') || {}).textContent === 'proj')", timeout=30000)
    pg.evaluate("document.querySelectorAll('.modal, .scrim').forEach(m => m.remove())")
    pg.evaluate("[...document.querySelectorAll('#project-list > .sess')].find((x) => (x.querySelector('.nm') || {}).textContent === 'proj').click()")
    pg.wait_for_function("[...document.querySelectorAll('#log .turn.user')].some(e => e.textContent.includes('desk line 2'))", timeout=30000)
    pg.wait_for_timeout(1000)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    open(FLAG, "w").write("1")
    print("chaos: the page's connections cut every %g-%g s, the computer's every %g-%g s" % (LO, HI, LO * 1.5, HI * 1.5), flush=True)
    for k in range(1, N + 1):
        t0, line = time.time(), "phone line %d" % k
        try:
            pg.wait_for_function("document.querySelector('#send').textContent.trim() === 'send'", timeout=120000)
            m0 = pg.evaluate("document.querySelectorAll('#log .turn.model').length")
            pg.fill('#input', line); pg.press('#input', 'Enter')
            pg.wait_for_function("""([line, m0]) => [...document.querySelectorAll('#log .turn.user')].some(e => e.textContent.includes(line))
                && document.querySelectorAll('#log .turn.model').length > m0 && document.querySelector('#send').textContent.trim() === 'send'""",
                arg=[line, m0], timeout=120000)
            print("  ok   %-14s answered in %5.1f s" % (line, time.time() - t0), flush=True)
        except Exception as e:
            fails.append("%s: no answer in %.0f s" % (line, time.time() - t0))
            print("  FAIL %-14s no answer in %5.1f s" % (line, time.time() - t0), flush=True)
    os.remove(FLAG)
    pg.wait_for_timeout(6000)                      # calm: the page settles on what hako has
    shown = pg.evaluate("[...document.querySelectorAll('#log .turn.user')].map(e => e.textContent)")
    busy = pg.evaluate("document.querySelector('#send').textContent.trim() !== 'send'")
    cuts = [open(W + f).read().count(" cut ") for f in ("/cuts-page.log", "/cuts-desk.log")]
rows = []
for dp, _, fs in os.walk(HOME + "/.hako/projects"):
    for f in fs:
        if f.endswith(".jsonl"):
            for l in open(os.path.join(dp, f), errors="replace"):
                try: rows.append(json.loads(l))
                except ValueError: pass
for k in range(1, N + 1):
    line = "phone line %d" % k
    on_page = sum(1 for t in shown if re.search(r"%s(?![0-9])" % re.escape(line), t))   # "you" runs into it
    at = [i for i, r in enumerate(rows) if r.get("role") == "user" and str(r.get("content", "")).strip() == line]
    answered = bool(at) and all(any(r.get("role") == "assistant" for r in rows[i + 1:i + 6]) for i in at)
    if on_page != 1 or len(at) != 1 or not answered:
        fails.append("%s: shown %d times, in hako's chat %d times, answered %s" % (line, on_page, len(at), answered))
if busy: fails.append("the page stayed busy after the last turn")
for e in errs: fails.append("page error: " + e[:160])
print("connections cut: %d on the page's side, %d on the computer's" % tuple(cuts))
for f in fails: print("  FAIL " + f)
print("RESULT: %s (%d lines)" % ("FAIL" if fails else "PASS", N))
sys.exit(1 if fails else 0)
