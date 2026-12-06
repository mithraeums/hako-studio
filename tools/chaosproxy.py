#!/usr/bin/env python3
"""A TCP forwarder that drops every live connection at random moments, and now and
then refuses new ones for a second or three (a phone between networks), for
chaos-test.py: chaosproxy.py <listen port> <target port> <one-way ms> <min s> <max s> <seed>.
Drops only while the file in CHAOS_FLAG exists; each is logged to stdout with a time."""
import asyncio, os, random, sys, time
LP, TP, D, LO, HI, SEED = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) / 1000, float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
rng = random.Random(SEED)
live = set()
down_until = 0.0
async def pipe(r, w):
    try:
        while True:
            d = await r.read(65536)
            if not d: break
            if D: await asyncio.sleep(D)
            w.write(d)
            await w.drain()
    except Exception: pass
    try: w.close()
    except Exception: pass
async def handle(cr, cw):
    if time.time() < down_until:
        cw.transport.abort(); return
    try: tr, tw = await asyncio.open_connection('127.0.0.1', TP)
    except Exception: cw.close(); return
    pair = (cw, tw); live.add(pair)
    try: await asyncio.gather(pipe(cr, tw), pipe(tr, cw), return_exceptions=True)
    finally: live.discard(pair)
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
async def main():
    s = await asyncio.start_server(handle, '127.0.0.1', LP)
    asyncio.get_event_loop().create_task(chaos())
    async with s: await s.serve_forever()
asyncio.run(main())
