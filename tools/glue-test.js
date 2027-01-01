// The seam hands C a buffer it allocated with the module's malloc, and malloc
// can grow memory — which detaches every view made before it. A view taken too
// early worked on small files and failed on a long session ("Underlying
// ArrayBuffer has been detached"). Here malloc grows memory on every call, so a
// view held across an allocation fails at once.
//
//   node tools/glue-test.js

import { hakoImports, askOut } from './hako-glue.js';

const memory = new WebAssembly.Memory({ initial: 1 });
const text = 'é'.repeat(70000) + ' end';
const storage = { read: (p) => (p === '/big.jsonl' ? text : null) };
const { env, setMalloc } = hakoImports({ memory, storage, log: () => {} });
setMalloc((n) => {
	const at = memory.buffer.byteLength;
	memory.grow(Math.ceil((n + 1) / 65536));
	return at;
});

const enc = new TextEncoder(), dec = new TextDecoder();
new Uint8Array(memory.buffer).set(enc.encode('/big.jsonl\0'), 16);
let ok = true;
try {
	if (env.hkjs_fs_read(16, 64, 68) !== 0) throw new Error('read failed');
	const dv = new DataView(memory.buffer);
	const ptr = dv.getUint32(64, true), len = dv.getUint32(68, true);
	const got = dec.decode(new Uint8Array(memory.buffer, ptr, len));
	if (got !== text) throw new Error('wrong bytes back (' + got.length + ' chars)');
	if (env.hkjs_fs_read(16, 64, 68) !== 0) throw new Error('second read failed');
} catch (e) {
	ok = false;
	console.log('FAIL hkjs_fs_read across a memory grow: ' + e.message);
}
if (ok) console.log('ok   hkjs_fs_read survives memory growing under it');

/* A call has an end: hako's own limit, six seconds for usage, never reached the page, so a
   provider that said nothing held it for as long as the network did (12-28). And a reply cut
   off on the way keeps what came, with the reason after it, where all of it was lost. */
const check = (good, what) => { console.log((good ? 'ok   ' : 'FAIL ') + what); ok = ok && good; };
const SOME = 'data: {"choices":[{"delta":{"content":"half"}}]}\n\n';
let then = () => {};
globalThis.fetch = async (url, { signal }) => new Response(new ReadableStream({ start(c) {
	if (url === 'some') c.enqueue(enc.encode(SOME));
	signal.addEventListener('abort', () => c.error(new Error('aborted')));
	then(c);
} }), { headers: { 'x-left': '7' } });
let t = Date.now(), req = { timeout: 1 }, said = await askOut(req, 'silent', {});
check(JSON.parse(said).error.message === 'no answer within 1 second' && Date.now() - t < 1500 && /x-left: 7/.test(req.replyHeaders), 'a call ends at its limit, and says so');
then = (c) => setTimeout(() => c.error(new Error('the network went')), 20);
said = await askOut({ stream: 1, timeout: 0 }, 'some', {});
check(said.startsWith(SOME) && JSON.parse(said.trim().split('\n').pop().slice(6)).error.message === 'the network went', 'a reply cut off on the way keeps what came, and why it ended');
check(JSON.parse(await askOut({ timeout: 0 }, 'some', {})).error.message === 'the network went', 'a plain answer cut off is an error alone');
process.exit(ok ? 0 : 1);
