#!/usr/bin/env python3
"""A TCP forwarder that drops every live connection at random moments, and now and
then refuses new ones for a second or three (a phone between networks), for
chaos-test.py: chaosproxy.py <listen port> <target port> <one-way ms> <min s> <max s> <seed>.
Drops only while the file in CHAOS_FLAG exists; each is logged to stdout with a time.
With CHAOS_CTL set, by hand too: <ctl>.cut drops every live connection, <ctl>.mute
leaves them open with nothing passing (a phone that changed networks), and while
<ctl>.hold is there everything waits, new connections too; phone-test.py."""
import asyncio, os, random, sys, time
LP, TP, D, LO, HI, SEED = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) / 1000, float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
rng = random.Random(SEED)
live = set()
held = set()          # muted: open, silent
down_until = 0.0
async def pipe(r, w, pair=None):
    # each chunk goes on D after it came in, as a line delays it: a burst pays the trip
    # once. It slept D per chunk in turn, so a reply in two chunks paid two trips and
    # every timing over this proxy read a trip slow (12-21)
    q = asyncio.Queue()
    async def deliver():
        try:
            while True:
                at, d = await q.get()
                if d is None: break
                if at > time.monotonic(): await asyncio.sleep(at - time.monotonic())
                while CTL and os.path.exists(CTL + ".hold"): await asyncio.sleep(0.05)
                if pair in held: continue
                w.write(d)
                await w.drain()
        except Exception: pass
        try: w.close()
        except Exception: pass
    out = asyncio.ensure_future(deliver())
    try:
        while True:
            d = await r.read(65536)
            if not d: break
            q.put_nowait((time.monotonic() + D, d))
    except Exception: pass
    q.put_nowait((0, None))
    await out
async def handle(cr, cw):
    if time.time() < down_until:
        cw.transport.abort(); return
    try: tr, tw = await asyncio.open_connection('127.0.0.1', TP)
    except Exception: cw.close(); return
    pair = (cw, tw); live.add(pair)
    try: await asyncio.gather(pipe(cr, tw, pair), pipe(tr, cw, pair), return_exceptions=True)
    finally: live.discard(pair); held.discard(pair)
FLAG = os.environ.get("CHAOS_FLAG", "")
async def chaos():
    global down_until
    while True:
        await asyncio.sleep(rng.uniform(LO, HI))
        if FLAG and not os.path.exists(FLAG): continue
        n = len(live)
        for cw, tw in list(live):
            for w in (cw, tw):
                try: w.transport.abort()
                except Exception: pass
        off = rng.uniform(1, 3) if rng.random() < 0.4 else 0
        down_until = time.time() + off
        print("%.1f cut %d%s" % (time.time(), n, " and down %.1fs" % off if off else ""), flush=True)
CTL = os.environ.get("CHAOS_CTL", "")
async def by_hand():
    while CTL:
        await asyncio.sleep(0.05)
        if os.path.exists(CTL + ".cut"):
            os.remove(CTL + ".cut")
            for cw, tw in list(live):
                for w in (cw, tw):
                    try: w.transport.abort()
                    except Exception: pass
            print("%.1f cut by hand" % time.time(), flush=True)
        if os.path.exists(CTL + ".mute"):
            os.remove(CTL + ".mute"); held.update(live)
            print("%.1f muted %d" % (time.time(), len(live)), flush=True)
async def main():
    s = await asyncio.start_server(handle, '127.0.0.1', LP)
    asyncio.get_event_loop().create_task(chaos())
    asyncio.get_event_loop().create_task(by_hand())
    async with s: await s.serve_forever()
asyncio.run(main())
