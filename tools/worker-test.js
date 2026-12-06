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
// own home (its key, its chats).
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
globalThis.fetch = async (url) => {
	if (String(url).endsWith('.wasm')) return { ok: true, arrayBuffer: async () => wasm.buffer.slice(wasm.byteOffset, wasm.byteOffset + wasm.byteLength) };
	if (String(url).startsWith('fs/root') && shellRoot) return { ok: true, json: async () => ({ path: shellRoot }) };
	return { ok: false, status: 404, json: async () => ({}) };
};

/* the provider, and the shell's folder calls, over sync XHR as the worker makes them */
const asked = [];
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
			const ok = (o) => { this.responseText = JSON.stringify(o); };
			if (op === 'root') return ok({ path: shellRoot });
			if (op === 'read') { if (shellFiles.has(p)) this.responseText = shellFiles.get(p); else this.status = 404; return; }
			if (op === 'write') { shellFiles.set(p, (q.get('append') === '1' && shellFiles.get(p) || '') + String(body || '')); return ok({ ok: true }); }
			if (op === 'stat') { if (shellFiles.has(p)) ok({ size: shellFiles.get(p).length, mtime: 0, isDir: false }); else this.status = 404; return; }
			if (op === 'list') return ok({ files: [...shellFiles.keys()].filter((f) => p === '/' || f.startsWith(p + '/')) });
			if (op === 'listdirs') return ok({ dirs: [] });
			if (op === 'remove') { shellFiles.delete(p); return ok({ ok: true }); }
			return ok({ ok: true });                 /* mkdirp */
		}
		asked.push(String(body || ''));
		this.responseText = 'data: {"choices":[{"delta":{"content":"noted"}}]}\n\ndata: [DONE]\n\n';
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

/* the app: a folder named hako never takes in the agent's own home */
root = mkDir();
shellRoot = '/hako';
on = await load();
await send(on, { type: 'config', patch: { ai_provider: 'openai', ai_api_key: 'sk-FAKE-worker-test', ai_model: 'gpt-4o' } });
await say(on, 'in a folder named hako');
check(![...shellFiles.keys()].some((f) => f === '/.hakorc' || f.startsWith('/.hako/')), 'the key and the chats stay out of a folder named hako');
check((inStore('/hako/.hakorc') || '').includes('sk-FAKE-worker-test'), 'the key stays in the app\'s own store');

if (failed) { console.log('worker-test: FAIL'); process.exit(1); }
console.log('worker-test: ok');
