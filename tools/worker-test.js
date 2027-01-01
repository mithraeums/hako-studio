// The browser build's chats, and the app's, through the worker itself.
//
// A new chat must be a new chat. The worker only forgot the open chat's id, and
// hako, started fresh for the next line, picked its folder's last chat back up
// from its own state: the line went on in the old chat, the model was sent the old
// conversation with it, and the list never grew a second chat (12-05, the app: "it
// won't start a second chat in the chosen directory"). Also: a reload comes back to
// the chat that was open, a chat opened from the list is the one a reload finds,
// each folder keeps its own chats and the one open there, the list of every
// folder's chats has them all, and a folder named hako never takes in the agent's
// own home (its key, its chats). And a model on the phone is written to in its own
// words: the app says how its engine's model calls a tool.
//
//   node tools/worker-test.js [hako-worker.js] [hako.wasm]

import { readFileSync, existsSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const workerPath = resolve(process.argv[2] || 'tools/hako-worker.js');
const wasmPath = process.argv[3] || (existsSync('hako.wasm') ? 'hako.wasm' : 'dist/hako.wasm');
const wasm = readFileSync(wasmPath);
let failed = 0;
const check = (ok, what) => { console.log((ok ? 'ok   ' : 'FAIL ') + what); if (!ok) failed = 1; };

/* OPFS in memory, kept across reloads (a fresh worker over the same store) */
const mkDir = () => ({ kind: 'directory', kids: new Map() });
let root = mkDir();
const fileHandle = (k) => ({
	kind: 'file',
	async getFile() { const b = new Blob([k.data]); return { size: b.size, lastModified: k.at, arrayBuffer: () => b.arrayBuffer(), text: () => b.text() }; },
	async createWritable() {
		const parts = [];
		return { async write(d) { parts.push(d); }, async close() { k.data = new Uint8Array(await new Blob(parts).arrayBuffer()); k.at = Date.now(); } };
	},
});
const dirHandle = (node) => ({
	kind: 'directory',
	async *entries() { for (const [n, k] of node.kids) yield [n, k.kind === 'directory' ? dirHandle(k) : fileHandle(k)]; },
	async getDirectoryHandle(name, opt) {
		let k = node.kids.get(name);
		if (!k) { if (!(opt && opt.create)) throw new Error('NotFoundError'); k = mkDir(); node.kids.set(name, k); }
		return dirHandle(k);
	},
	async getFileHandle(name, opt) {
		let k = node.kids.get(name);
		if (!k) { if (!(opt && opt.create)) throw new Error('NotFoundError'); k = { kind: 'file', data: new Uint8Array(0), at: Date.now() }; node.kids.set(name, k); }
		return fileHandle(k);
	},
	async removeEntry(name) { node.kids.delete(name); },
});
const inStore = (path) => {
	let n = root;
	for (const seg of path.split('/').filter(Boolean)) { n = n.kids && n.kids.get(seg); if (!n) return null; }
	return n.kind === 'file' ? new TextDecoder().decode(n.data) : null;
};
Object.defineProperty(globalThis, 'navigator', { configurable: true, value: { storage: { getDirectory: async () => dirHandle(root) } } });

/* the app's shell, when there is one: a folder served over loopback (fs/...) */
let shellRoot = null;               /* the folder's name as the shell gives it, "/hako" */
const shellFiles = new Map();
globalThis.fetch = async (url, init) => {
	if (String(url).endsWith('.wasm')) return { ok: true, arrayBuffer: async () => wasm.buffer.slice(wasm.byteOffset, wasm.byteOffset + wasm.byteLength) };
	if (String(url).startsWith('fs/root')) return shellRoot ? { ok: true, json: async () => ({ path: shellRoot }) } : { ok: false, status: 404, json: async () => ({}) };
	return provider(String(url), init);
};

/* the provider, and the app's engine under hakm://. `drips`: what it sends of its reply before
   it goes silent for good, as a provider that hangs does; only the page can end that */
let drips = null;
function provider(url, init) {
	const body = String(init.body || ''), signal = init.signal, enc = new TextEncoder();
	const gone = () => Object.assign(new Error('The operation was aborted.'), { name: 'AbortError' });
	let text = 'data: {"choices":[{"delta":{"content":"noted"}}]}\n\ndata: [DONE]\n\n';
	if (url.startsWith('hakm://')) {
		hostAsked.push(url);
		if (url.startsWith('hakm://serve/')) { asked.push(body); const r = hostModel ? hostModel(body) : 'noted'; text = 'R' + r.length + '\n' + r; } else text = hostSays;
	} else asked.push(body);
	if (drips !== null && url.startsWith('http')) {
		if (!drips) return new Promise((yes, no) => signal.addEventListener('abort', () => no(gone())));
		return new Response(new ReadableStream({ start(c) { c.enqueue(enc.encode(drips)); signal.addEventListener('abort', () => c.error(gone())); } }));
	}
	return new Response(text, { headers: { 'content-type': 'text/event-stream' } });
}

/* the shell's folder calls, over sync XHR as the worker makes them */
const asked = [];
let hostSays = null;                /* what the app answers about its engine's model */
const hostAsked = [];
let hostModel = null;               /* what its model answers, by what it was sent; null: a word */
let diskFull = false;
let refuses = false, oldApp = false; /* the phone says no to a change; an app from before fs/dir and fs/move */
const shellAsked = [];
globalThis.XMLHttpRequest = class {
	open(method, url) { this.url = String(url); }
	setRequestHeader() {}
	getAllResponseHeaders() { return 'content-type: text/event-stream\r\n'; }
	getResponseHeader() { return null; }
	send(body) {
		this.status = 200;
		if (this.url.startsWith('fs/')) {
			const [op, qs] = this.url.slice(3).split('?');
			const q = new URLSearchParams(qs || '');
			const p = q.get('path') || q.get('prefix') || '/';
			const ok = (o) => { this.responseText = JSON.stringify(o); }, no = (st, why) => { this.status = st; this.responseText = why || ''; };
			shellAsked.push(op + ' ' + p);
			if (refuses && ['write', 'mkdirp', 'remove', 'move', 'copy'].includes(op)) return no(403, 'not allowed');
			if (op === 'root') return ok({ path: shellRoot });
			/* bytes when it is asked for bytes, as a browser gives them */
			if (op === 'read') {
				const f = shellFiles.get(p);
				if (f === undefined) return no(404);
				if (this.responseType === 'arraybuffer') this.response = (typeof f === 'string' ? new TextEncoder().encode(f) : f.slice()).buffer; else this.responseText = String(f);
				return;
			}
			if (op === 'write' && diskFull) return no(507, 'no space left');
			if (op === 'dir') {
				if (oldApp) return no(404);
				const under = p === '/' ? '/' : p + '/', files = [], dirs = new Set();
				for (const [f, t] of shellFiles) if (f.startsWith(under)) { const r = f.slice(under.length); if (r.includes('/')) dirs.add(r.split('/')[0]); else files.push({ name: r, bytes: t.length, mtime: 1766700000 }); }
				return ok({ files, dirs: [...dirs] });
			}
			if (op === 'move' || op === 'copy') {
				const to = q.get('to');
				if (oldApp || !shellFiles.has(p)) return no(404);
				if (shellFiles.has(to)) return no(409, 'already there');
				shellFiles.set(to, shellFiles.get(p)); if (op === 'move') shellFiles.delete(p);
				return ok({ ok: true });
			}
			if (op === 'write') { shellFiles.set(p, (q.get('append') === '1' && shellFiles.get(p) || '') + String(body || '')); return ok({ ok: true }); }
			if (op === 'stat') { if (shellFiles.has(p)) ok({ size: shellFiles.get(p).length, mtime: 0, isDir: false }); else if (p === '/' || [...shellFiles.keys()].some((f) => f.startsWith(p + '/'))) ok({ size: 0, mtime: 0, isDir: true }); else this.status = 404; return; }
			if (op === 'list') return ok({ files: [...shellFiles.keys()].filter((f) => p === '/' || f.startsWith(p + '/')).slice(0, 5001) });   /* the app stops there */
			if (op === 'listdirs') {
				const dirs = new Set();
				for (const f of shellFiles.keys()) for (let i = f.indexOf('/', 1); i > 0; i = f.indexOf('/', i + 1)) dirs.add(f.slice(0, i));
				return ok({ dirs: [...dirs].filter((d) => p === '/' || d.startsWith(p + '/')) });
			}
			if (op === 'remove') { shellFiles.delete(p); return ok({ ok: true }); }
			return ok({ ok: true });                 /* mkdirp */
		}
		throw new Error('a request that blocks the worker: ' + this.url);
	}
};

/* the worker: each load is a fresh module (a page load), its messages kept here */
let inbox = [], cur = '';
globalThis.self = { postMessage: (m) => { inbox.push(m); if (m.type === 'session') cur = m.id; } };
let n = 0;
async function load() {
	await import(pathToFileURL(workerPath).href + '?load=' + (++n));
	const on = self.onmessage;
	cur = '';
	const got = await send(on, { type: 'boot', wasmUrl: wasmPath });
	if (!got.some((m) => m.type === 'ready')) { console.log(got); throw new Error('FAIL: the worker did not boot'); }
	return on;
}
async function send(on, msg) {
	const from = inbox.length;
	await on({ data: msg });
	return inbox.slice(from);
}
let id = 0;
const ask = async (on, type, extra) => {
	const want = ++id;
	return (await send(on, { type, id: want, ...extra })).find((m) => m.id === want) || null;
};
const say = (on, text) => send(on, { type: 'run', lines: [JSON.stringify({ type: 'prompt', text })] });
const slash = (on, cmd) => send(on, { type: 'run', lines: [JSON.stringify({ type: 'slash', cmd })] });
const lines = async (on, sid) => ((await ask(on, 'history', { session: sid })) || {}).messages
	.filter((m) => m.role === 'user').map((m) => m.content);

let on = await load();
await send(on, { type: 'config', patch: { ai_provider: 'openai', ai_api_key: 'sk-FAKE-worker-test', ai_model: 'gpt-4o' } });

await say(on, 'the first chat');
const a = cur;
check(!!a, 'the first line opens a chat');

/* the page's "new chat" */
const fresh = await ask(on, 'session-use', { session: null });
check(!!(fresh && fresh.session) && fresh.session !== a, 'a new chat has an id of its own');
await say(on, 'the second chat');
const b = cur;
check(b && b !== a, 'the line after a new chat goes into the new chat, not the old one');
check(!asked[asked.length - 1].includes('the first chat'), 'the model is not sent the old chat with the new one');
const list = ((await ask(on, 'sessions')) || {}).sessions || [];
check(list.length === 2, 'the folder lists both chats (' + list.length + ')');
check(JSON.stringify(await lines(on, a)) === '["the first chat"]', 'the first chat holds its own line alone');
check(JSON.stringify(await lines(on, b)) === '["the second chat"]', 'the second chat holds its own line alone');

/* a reload comes back to the chat that was open */
on = await load();
await slash(on, ':session');
check(cur === b, 'a reload comes back to the chat that was open');

/* a chat opened from the list is the one a reload finds */
await ask(on, 'session-use', { session: a });
on = await load();
await slash(on, ':session');
check(cur === a, 'a chat opened from the list is the one a reload comes back to');
await say(on, 'more in the first');
check(JSON.stringify(await lines(on, a)) === '["the first chat","more in the first"]', 'a chat opened again goes on where it was');

/* another folder: its own chats, and the first folder keeps the one open there */
await ask(on, 'open', { path: '/workspace/other-place' });
await say(on, 'a chat elsewhere');
const there = cur;
const elsewhere = ((await ask(on, 'sessions')) || {}).sessions || [];
check(elsewhere.length === 1 && elsewhere[0].title === 'a chat elsewhere', 'another folder keeps its own chats');
const all = (await ask(on, 'sessions-all')) || {};
const folders = all.folders || [];
check(folders.length === 2, 'the list of every folder has both folders (' + folders.length + ')');
check(folders[0] && folders[0].here && folders[0].dir === '/workspace/other-place' && folders[0].name === 'other-place',
	'this folder first, by its own path (a - in a name stays a -)');
check(folders[1] && folders[1].dir === '/workspace' && folders[1].chats.length === 2 && folders[1].chats[0].id === a,
	'the other folder with both its chats, the one last written first');
await ask(on, 'open', { path: '/workspace' });
await slash(on, ':session');
check(cur === a, 'going back to a folder finds the chat that was open there');
await ask(on, 'open', { path: '/workspace/other-place' });
await slash(on, ':session');
check(cur === there, 'and the other folder still has its own open');

/* a stop (12-28): all of a reply had to come before anything reached the worker, so the page had
   no button for it, and a provider that said nothing held the page for as long as the network did */
if (wasm.includes('hkjs_http_stopped')) {
	const wait = (ms) => new Promise((r) => setTimeout(r, ms));
	const cut = async (sent, extra) => {
		drips = sent;
		const from = inbox.length, had = asked.length, turn = say(on, 'a line to stop');
		await wait(60);
		const during = await Promise.race([ask(on, 'dirs'), wait(500)]), at = Date.now();
		if (extra) await extra();
		on({ data: { type: 'stop' } });
		const ended = await Promise.race([turn.then(() => true), wait(2000)]);
		drips = null;
		const out = inbox.slice(from).filter((m) => m.type === 'out').map((m) => JSON.parse(m.line));
		return { ended, ms: Date.now() - at, during: !!during, asks: asked.length - had, done: out.some((m) => m.type === 'done'),
			said: out.filter((m) => m.type === 'message' && m.role !== 'user').map((m) => m.text).join(' | '), errors: inbox.slice(from).filter((m) => m.type === 'error') };
	};
	const delta = (d) => 'data: ' + JSON.stringify({ choices: [{ delta: d }] }) + '\n\n';
	const CALL = { tool_calls: [{ index: 0, id: 'c1', type: 'function', function: { name: 'write_file', arguments: '{"path":"after-stop.md","content":"no"}' } }] };
	await ask(on, 'open', { path: '/workspace' });
	await slash(on, ':auto on');
	let r = await cut(delta({ content: 'The first half' }) + delta({ content: ' of it' }) + 'data: {"choices":[{"delta":{"content":" and a torn');
	check(r.ended && r.done && r.ms < 2000 && !r.errors.length, 'a stop ends a reply halfway (' + r.ms + ' ms)');
	check(r.said.includes('The first half of it') && !r.said.includes('torn'), 'what had come stays, whole lines of it (' + r.said + ')');
	check(r.during, 'a folder can be looked at while a reply is on its way');
	r = await cut('');
	check(r.ended && r.done && /interrupted/.test(r.said) && !/rror|network|key/.test(r.said), 'a stop before the first word is told as one (' + r.said + ')');
	r = await cut(delta({ content: 'I write it.' }) + delta(CALL));
	check(r.ended && r.asks === 1 && !(await ask(on, 'dirs')).files.some((f) => f.name === 'after-stop.md'), 'nothing is run after a stop, no matter what had come (' + r.asks + ' ask)');
	await say(on, 'and after it');
	check(asked[asked.length - 1].includes('and after it') && asked[asked.length - 1].includes('The first half of it') && inbox.slice(-9).some((m) => m.type === 'out' && m.line.includes('noted')),
		'the next message works, and the model is sent what it had said');
	/* stopped while it still waits its turn behind another */
	drips = '';
	const had = asked.length, one = say(on, 'one'), two = say(on, 'two');
	await wait(60);
	on({ data: { type: 'stop' } });
	check(await Promise.race([Promise.all([one, two]).then(() => true), wait(2000)]) && asked.length === had + 1, 'a stop takes what waits behind the reply too (' + (asked.length - had) + ' ask)');
	drips = null;
	await ask(on, 'open', { path: '/workspace/other-place' });
} else console.log('(a stop: skipped, this hako-code does not ask whether it was stopped yet)');

/* the app: a folder named hako never takes in the agent's own home */
root = mkDir();
shellRoot = '/hako';
on = await load();
await send(on, { type: 'config', patch: { ai_provider: 'openai', ai_api_key: 'sk-FAKE-worker-test', ai_model: 'gpt-4o' } });
await say(on, 'in a folder named hako');
check(![...shellFiles.keys()].some((f) => f === '/.hakorc' || f.startsWith('/.hako/')), 'the key and the chats stay out of a folder named hako');

/* the page's list of a folder: one question, sizes and times with it, and nobody's bytes (the
   app read every file in full to learn its size, bringing each down from iCloud, 12-26) */
{
	const png = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0, 0, 0, 0xff]), at = (await ask(on, 'dirs')).path;
	shellFiles.set('/bed.png', png); shellFiles.set('/notes.md', 'milk\n'); shellFiles.set('/old/a.md', 'x');
	const list = async () => { shellAsked.length = 0; const r = await ask(on, 'dirs', { path: at }); return [r, shellAsked.filter((x) => x.startsWith('read ')).length, r.files.find((f) => f.name === 'notes.md') || {}]; };
	let [r, reads, f] = await list();
	check(reads === 0 && shellAsked.length === 1 && f.bytes === 5 && f.mtime > 0 && r.dirs.includes('old'), 'a folder in the app is listed in one question, no file read (' + JSON.stringify(shellAsked) + ')');
	oldApp = true;
	[r, reads, f] = await list();
	oldApp = false;
	check(reads === 0 && f.bytes === 5 && r.dirs.includes('old'), 'and an app from before is asked for sizes, not for the files');
	r = await ask(on, 'file-read', { path: at + '/bed.png' });
	check(r.text === null && r.bytes && r.bytes.length === 12 && r.bytes[0] === 0x89 && r.bytes[11] === 0xff, 'a picture in it comes as its own bytes');
	const yes = [await ask(on, 'file-write', { path: at + '/w.md', text: 'w' }), await ask(on, 'mkdir', { path: at + '/new' }), await ask(on, 'file-delete', { path: at + '/w.md' })].map((x) => x.ok);
	refuses = true;
	const no = [await ask(on, 'file-write', { path: at + '/w.md', text: 'w' }), await ask(on, 'mkdir', { path: at + '/new2' }), await ask(on, 'file-delete', { path: at + '/notes.md' })].map((x) => x.ok);
	refuses = false;
	check(String(yes) === 'true,true,true' && String(no) === 'false,false,false' && shellFiles.has('/notes.md'), 'a change the phone refused is told as one (' + yes + ' / ' + no + ')');
	for (const k of ['/bed.png', '/notes.md', '/old/a.md', '/w.md']) shellFiles.delete(k);
}
check((inStore('/hako/.hakorc') || '').includes('sk-FAKE-worker-test'), 'the key stays in the app\'s own store');

/* the app's engine: a Qwen3.5 file got the Qwen3 tool instructions, since hako never asked
   there what it asks `hakm MODEL --info` on a desk (12-23) */
const XML = 'example_function_name', JSON3 = '"name": <function-name>';
const local = async (says, model) => {
	hostSays = says;
	await slash(on, ':provider mithraeum');
	await slash(on, ':model ' + model);
	hostAsked.length = 0;
	await say(on, 'a line for ' + model);
	return asked[asked.length - 1];
};
if (wasm.includes('hakm://info/')) {
	let sent = await local('arch=qwen35 tools=qwen-xml\n', 'qwen3.5-2b');
	check(sent.includes(XML) && !sent.includes(JSON3), 'a Qwen3.5 file in the app is given its own tool instructions, not Qwen3\'s');
	check(hostAsked.filter((u) => u === 'hakm://info/qwen3.5-2b').length === 1 && hostAsked[hostAsked.length - 1] === 'hakm://serve/qwen3.5-2b',
		'the app is asked once a turn, about the model by its name (' + hostAsked.join(' ') + ')');
	sent = await local('arch=qwen3 tools=unset\n', 'hako-sho');
	check(sent.includes(JSON3) && !sent.includes(XML), 'a file that does not say keeps the Qwen3 instructions');
	sent = await local('{"models":[{"name":"qwen3.5-2b"}]}', 'qwen3.5-2b');
	check(sent.includes(JSON3) && !sent.includes(XML), 'so does an app from before, which answers with its list of models');
} else console.log('(the app\'s engine: skipped, this hako-code does not ask the app about its model yet)');

/* a phone's model at work on the folder (12-25): what it writes is there, a write the phone
   refused is not called written, the same file again ends the turn, and the shell it has is
   hako's own few file commands */
const work = async (reply) => {
	const from = inbox.length;
	const first = asked.length;
	hostModel = reply;
	hostSays = 'arch=qwen3 tools=unset ctx=8192\n';
	await say(on, 'work on the folder');
	hostModel = null;
	return { turns: asked.length - first, sent: asked.slice(first).join('\n'), said: JSON.stringify(inbox.slice(from)) };
};
const call = (name, args) => '<tool_call>' + JSON.stringify({ name, arguments: args }) + '</tool_call>';
if (wasm.includes('ctx=') && wasm.includes('.hako/trash')) {
	await slash(on, ':trust');
	await slash(on, ':provider mithraeum');
	await slash(on, ':model hako-sho');
	await slash(on, ':auto on');
	const file = '<write_file path="n.md">\nmilk\n</write_file>';
	let w = await work(() => file);
	check((shellFiles.get('/n.md') || '').trim() === 'milk', 'a file the model writes is in the folder (' + JSON.stringify([...shellFiles]) + ')');
	check(w.turns === 2, 'the same file sent again ends the turn (' + w.turns + ' asks)');
	diskFull = true;
	w = await work((b) => b.includes('error:') ? 'It could not be saved.' : '<write_file path="full.md">\nmilk\n</write_file>');
	diskFull = false;
	check(!shellFiles.has('/full.md') && !w.said.includes('wrote 5 bytes') && w.sent.includes('error:'), 'a write the phone refused is told to the model as one');
	let step = 0;
	w = await work(() => ++step === 1 ? call('run_shell', { cmd: 'mkdir -p old && mv n.md old/m.md && echo eggs >> old/m.md; rm old/m.md; ls; python3 x.py' }) : 'All done here.');
	check(!shellFiles.has('/n.md') && !shellFiles.has('/old/m.md'), 'a phone moves and removes a file by hako\'s own commands');
	check([...shellFiles].some(([f, t]) => f.startsWith('/.hako/trash/') && t.trim() === 'milk\neggs'), 'and keeps what it removed (' + JSON.stringify([...shellFiles]) + ')');
	check(w.sent.includes('python3 cannot run here'), 'a program is refused by name, with what does work');
	step = 0;
	shellFiles.set('/a b.md', 'x\n');
	w = await work(() => ++step === 1 ? call('rename', { old: 'a b.md', new: "it's.md" }) : 'All done here.');
	check(shellFiles.get("/it's.md") === 'x\n' && !shellFiles.has('/a b.md'), 'a rename asked for as a tool of its own is one');
	step = 0;
	w = await work(() => ++step === 1 ? call('delete_file', { path: "it's.md" }) : 'All done here.');
	check(!shellFiles.has("/it's.md") && w.sent.includes('kept in .hako/trash'), 'and so is a delete');

	/* a file beside a folder with more in it than the app's walk takes: hako was not told of
	   it, and a search did not find it (12-26) */
	for (let i = 0; i < 5100; i++) shellFiles.set('/archive/' + (i % 40) + '/' + i + '.txt', 'x');
	shellFiles.set('/zebra.md', 'stripes\n');
	const big = async (name, args) => {
		step = 0; shellAsked.length = 0;
		const r = await work(() => ++step === 1 ? call(name, args) : 'All done here.');
		return [r.sent.includes('zebra.md'), shellAsked.filter((x) => /^list(dirs)? /.test(x)).length];
	};
	const [seen, walks] = await big('list_dir', { path: '.' }), [found, again] = await big('glob', { pattern: '*.md' });
	check(seen && found, 'a file beside a folder of five thousand is listed, and found by a search (' + seen + ', ' + found + ')');
	check(!walks && !again, 'one level at a time, not all that is under it (' + walks + ', ' + again + ')');
	for (const k of [...shellFiles.keys()]) if (k.startsWith('/archive/')) shellFiles.delete(k);
	oldApp = true;
	const [old] = await big('list_dir', { path: '.' });
	oldApp = false;
	check(old, 'an app from before is asked its own way');
} else console.log('(a phone\'s own file commands: skipped, this hako-code does not have them yet)');

if (failed) { console.log('worker-test: FAIL'); process.exit(1); }
console.log('worker-test: ok');
