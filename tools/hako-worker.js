// hako studio — the worker that runs the agent.
//
// Why a worker at all: hako.c works through a turn in one go, and on the main
// thread the page would stand still for it. It pauses only where it waits, for a
// provider or a sleep (hako-glue.js, pause), and there this worker hears the page.
//
// Why one instance per turn: the alternative is keeping the module alive and
// blocking its stdin between turns, which needs SharedArrayBuffer + Atomics.wait
// and therefore COOP/COEP headers — headers a static host like GitHub Pages
// cannot set. Instantiating per turn costs ~50 ms and needs no headers at all.
// State survives because it lives in OPFS, exactly as it survives on disk
// natively: same code, same files, same sessions.

import { hakoImports, HakoExit, opfsStorage, dirStorage, nativeStorage, nativeRoot, mountedStorage } from './hako-glue.js';

let wasmBytes = null;
let wasmModule = null;          /* compiled once; recompiling per turn is what a phone runs out of memory on */
let device = null;               /* the agent's own state: key, sessions */
let storage = null;              /* what the agent sees: device + the real folder */
let folder = null;               /* the folder the user picked, if any */
let nativeBase = null;           /* set when a native shell is serving the folder */

let bootUrl = 'hako.wasm';

/* A worker can be terminated under memory pressure and silently replaced. The
   page has no way to know, so every message that needs state checks for it
   rather than failing on a null module. */
async function ensureBooted() {
	if (!wasmModule || !storage) await boot(bootUrl);
}

async function boot(wasmUrl) {
	bootUrl = wasmUrl || bootUrl;
	// Handles must be resolved before the module runs: everything after this
	// point is synchronous, by design.
	try {
		globalThis.__hakoRoot = await navigator.storage.getDirectory();
		device = await opfsStorage();
	} catch (e) {
		/* Safari gives a private window no on-device storage, and says so as an
		   "unknown transient" failure that tells nobody what to do. */
		throw new Error('this browser gave the page no on-device storage (' + (e && e.name || e) +
			'). A private window does that. Open hako studio in a normal window.');
	}
	device.mkdirp(WORKSPACE);
	storage = mountedStorage(device, null, null);
	await device.flush();
	nativeBase = (await nativeRoot('')) === null ? null : '';
	if (nativeBase !== null) await mountFolder(null);
	wasmBytes = await (await fetch(wasmUrl)).arrayBuffer();
	wasmModule = await WebAssembly.compile(wasmBytes);
	wasmBytes = null;           /* the module holds what is needed from here */
	/* The page has no other way to learn where the agent is working, and a page
	   pointed at the wrong directory shows an empty file list beside a file the
	   agent just wrote. */
	/* a hako that asks whether it was stopped can be: before v0.4.11 it would run on */
	const stops = WebAssembly.Module.imports(wasmModule).some((i) => i.name === 'hkjs_http_stopped');
	return { ok: true, dir: workDir, folder: folder ? workDir : '', stops };
}

/* Where work goes when the platform offers no directory API. On this device
   only; the picker lists it and can save files out to Files. */
const WORKSPACE = '/workspace';
/* images on their way into a prompt; the agent copies them into the session */
const INBOX = '/hako/.hako/inbox';

let workDir = WORKSPACE;

/* hako's name for a folder: its state directory, ~/.hako/projects/<this> */
const projectKey = (dir) => dir.replace(/\//g, '-');
const PROJECTS = '/hako/.hako/projects';

function projectDir() {
	return PROJECTS + '/' + projectKey(workDir);
}

/* Where each folder is, by hako's name for it, for the list of every folder's chats:
   the name turns each / into -, so a path cannot be read back from it (/a/b-c and
   /a-b/c look alike). Studio's own note, beside hako's state. */
const FOLDERS = '/hako/.hako/studio-folders';
function folderPaths() {
	const out = new Map(), had = storage.read(FOLDERS);
	for (const l of (typeof had === 'string' ? had : '').split('\n')) {
		const t = l.indexOf('\t');
		if (t > 0) out.set(l.slice(0, t), l.slice(t + 1));
	}
	return out;
}
function noteFolder() {
	const key = projectKey(workDir);
	if (folderPaths().has(key)) return;
	const had = storage.read(FOLDERS);
	storage.mkdirp('/hako/.hako');
	storage.write(FOLDERS, (typeof had === 'string' ? had : '') + key + '\t' + workDir + '\n', false);
}

async function mountFolder(handle) {
	if (nativeBase !== null) {
		folder = nativeStorage(nativeBase);
		workDir = folder.root();
	} else {
		folder = handle ? await dirStorage(handle) : null;
		workDir = handle ? '/' + handle.name : WORKSPACE;
		if (!handle) device.mkdirp(WORKSPACE);
	}
	/* The agent's own home is /hako (its key, its chats): a folder named hako mounted
	   there would have taken them in, and a shell that names no folder ("/") would
	   have taken everything. The first goes beside it; the second is no folder. */
	if (workDir === '/hako') workDir = '/hako-folder';
	if (!workDir || workDir === '/') { folder = null; workDir = WORKSPACE; device.mkdirp(WORKSPACE); }
	storage = mountedStorage(device, folder, folder ? workDir : null);
	sessionId = null;
	return workDir;
}

let sessionId = null;
let agentVersion = '';

// Run the agent once with a scripted stdin, streaming its stdout back as it goes.
// silent: a run the page asked for as bookkeeping (a chat opened or begun), its
// output kept from the page entirely. of: the message that asked for it, for a stop.
async function runTurn(lines, onLine, silent, of) {
	noteFolder();
	let quiet = false;      /* the resume is bookkeeping, not conversation */
	if (sessionId) {
		lines = [JSON.stringify({ type: 'slash', cmd: ':resume ' + sessionId }), ...lines];
		quiet = true;
	}
	const filter = silent ? () => {} : (fd, line) => {
		if (!quiet) return onLine(fd, line);
		if (fd === 1 && line.indexOf('"type":"done"') >= 0) quiet = false;
		if (fd !== 1) onLine(fd, line);
	};
	const enc = new TextEncoder();
	/* bytes, not characters: hako reads its stdin a byte at a time, and a letter that is
	   two of them (é, the ’ an iPhone types, an emoji) overran the read. The line was never
	   whole, so nothing was asked and the page went on thinking (12-22, since v0.4.3) */
	const script = enc.encode(lines.map((l) => l + '\n').join(''));
	let pos = 0;

	const memory = { buffer: new ArrayBuffer(0) };
	const imports = hakoImports({
		memory,
		storage,
		stopped: !!(of && of.stopped),          /* before it began */
		log: (fd, line) => {
			if (fd === 1 && line.indexOf('"type":"init"') >= 0) {
				/* The agent's own state is the truth about provider and model;
				   ~/.hakorc only holds what was last written to it. */
				const p = line.match(/"provider":"([^"]*)"/);
				const md = line.match(/"model":"([^"]*)"/);
				if (p || md) self.postMessage({ type: 'live', provider: p ? p[1] : '', model: md ? md[1] : '' });
				const v = line.match(/"version":"([^"]*)"/);
				if (v && v[1] && v[1] !== agentVersion) {
					agentVersion = v[1];
					self.postMessage({ type: 'version', version: agentVersion });
				}
				const m = line.match(/"session":"([^"]*)"/);
				if (!sessionId && m && m[1]) { sessionId = m[1]; self.postMessage({ type: 'session', id: sessionId }); }
			}
			if (fd === 1 && line.indexOf('"type":"done"') >= 0) {
				/* the chat a run ends in is the one the next run resumes: :session new moves it */
				const d = line.match(/"session":"([^"]*)"/);
				if (d && d[1] && d[1] !== sessionId) { sessionId = d[1]; self.postMessage({ type: 'session', id: sessionId }); }
			}
			filter(fd, line);
		},
	});

	// argv: the module comes up in JSONL mode, the same protocol the editor and
	// `hako --serve` already speak. One protocol, three carriers.
	const argv = ['hako', '--pipe', '--dir', workDir];
	imports.wasi_snapshot_preview1.args_sizes_get = (countPtr, sizePtr) => {
		const dv = new DataView(instance.exports.memory.buffer);
		dv.setUint32(countPtr, argv.length, true);
		dv.setUint32(sizePtr, argv.reduce((n, a) => n + enc.encode(a).length + 1, 0), true);
		return 0;
	};
	imports.wasi_snapshot_preview1.args_get = (ptrsPtr, bufPtr) => {
		const dv = new DataView(instance.exports.memory.buffer);
		const b = new Uint8Array(instance.exports.memory.buffer);
		let p = bufPtr;
		argv.forEach((a, i) => {
			dv.setUint32(ptrsPtr + i * 4, p, true);
			const bytes = enc.encode(a + '\0');
			b.set(bytes, p);
			p += bytes.length;
		});
		return 0;
	};
	// stdin is the scripted turn; EOF ends the run, which is what we want.
	imports.wasi_snapshot_preview1.fd_read = (fd, iovs, iovsLen, nread) => {
		const dv = new DataView(instance.exports.memory.buffer);
		const b = new Uint8Array(instance.exports.memory.buffer);
		let wrote = 0;
		for (let i = 0; i < iovsLen && pos < script.length; i++) {
			const p = dv.getUint32(iovs + i * 8, true);
			const l = dv.getUint32(iovs + i * 8 + 4, true);
			const part = script.subarray(pos, pos + l);
			b.set(part, p);
			pos += part.length;
			wrote += part.length;
		}
		dv.setUint32(nread, wrote, true);
		return 0;
	};

	const instance = new WebAssembly.Instance(wasmModule, {
		wasi_snapshot_preview1: imports.wasi_snapshot_preview1,
		env: imports.env,
	});
	Object.defineProperty(memory, 'buffer', { get: () => instance.exports.memory.buffer });
	imports.setMalloc(instance.exports.malloc);

	if (of) of.stop = imports.stop;
	try {
		await imports.run(instance.exports);
	} catch (e) {
		if (!(e instanceof HakoExit)) throw e;
	}
}

/* One chat as a list shows it: its name (the one given, else its first line), when it
   began, how many rows. null for one with nothing said in it: every page load used to
   open one, and the open one has none until its first line. */
function chatOf(p) {
	const id = p.split('/').pop().replace(/\.jsonl$/, '');
	const body = storage.read(p) || '';
	const sidecar = storage.read(p.replace(/\.jsonl$/, '.title'));
	let title = sidecar ? sidecar.trim() : '', turns = 0;
	for (const line of (typeof body === 'string' ? body : '').split('\n')) {
		if (!line.trim()) continue;
		turns++;
		if (!title) {
			try {
				const m = JSON.parse(line);
				if (m.role === 'user' && m.content) title = m.content.slice(0, 80);
			} catch (e) { /* skip */ }
		}
	}
	if (!title) return null;
	/* last written, as hako on a computer lists them (the mirror keeps it); else when
	   it began, which the id starts with in hex */
	const born = parseInt(id.slice(0, 8), 16);
	const mark = (storage.read(p.replace(/\.jsonl$/, '.mark')) || '').trim();
	return { id, title, mtime: (storage.mtime && storage.mtime(p)) || (born > 1e9 ? born : 0), turns, path: p,
	         ...(mark === 'pinned' || mark === 'archived' ? { mark } : {}) };
}

/* Credentials in the browser build live where the agent already looks for them:
   ~/.hakorc, which here is an OPFS file. No new format, no second code path —
   the same parser reads it natively. */
const RC_PATH = '/hako/.hakorc';

function parseKV(text) {
	const out = {};
	for (const line of (text || '').split('\n')) {
		const eq = line.indexOf('=');
		if (eq > 0 && line[0] !== '#') out[line.slice(0, eq).trim()] = line.slice(eq + 1).trim();
	}
	return out;
}

function readConfig() {
	return parseKV(storage.read(RC_PATH));
}

function writeConfig(patch) {
	const cfg = { ...readConfig(), ...patch };
	const body = Object.entries(cfg)
		.filter(([, v]) => v !== null && v !== undefined && v !== '')
		.map(([k, v]) => `${k}=${v}`)
		.join('\n') + '\n';
	storage.mkdirp('/hako');
	return storage.write(RC_PATH, body, false);
}

// Never hand the key back to the page — it has no use for it, and a UI that
// cannot leak what it never receives is easier to trust.
function safeConfig() {
	const c = readConfig();
	/* ~/.hakorc only holds what was written to it. The agent keeps the live
	   provider and model in its own state, which is what a reload must show. */
	const st = parseKV(storage.read('/hako/.hako/state'));
	return {
		provider: st.ai_provider || c.ai_provider || '',
		model: st.ai_model || c.ai_model || '',
		has_key: !!((c.ai_api_key && c.ai_api_key.length) ||
		            storage.read('/hako/.hako/credentials')),
	};
}

/* One thing at a time, in the order the page asked, as when a turn blocked all of this: two
   agents over one store would write over each other. A stop goes ahead, to every run it was
   said to, and so does a look at files or chats while a run waits for its model. */
const LOOKS = ['dirs', 'file-read', 'sessions', 'sessions-all', 'history'], runs = new Set();
let last = Promise.resolve();
self.onmessage = (ev) => {
	const msg = ev.data || {};
	if (msg.type === 'stop') {
		for (const r of runs) { r.stopped = true; if (r.stop) r.stop(); }
		return;
	}
	if (LOOKS.includes(msg.type) && [...runs].some((r) => r.stop)) return handle(msg);
	if (msg.type === 'run') runs.add(msg);
	return last = last.then(() => handle(msg)).finally(() => runs.delete(msg));
};

async function handle(msg) {
	try {
		if (msg.type === 'boot') {
			const info = await boot(msg.wasmUrl || 'hako.wasm');
			self.postMessage({ type: 'ready', ...info });
			return;
		}
		await ensureBooted();
		if (msg.type === 'config') {
			// The key never leaves this device: it goes into OPFS and from there
			// straight to the provider on each request.
			writeConfig(msg.patch || {});
			await storage.flush();          /* a key must survive a reload */
			self.postMessage({ type: 'config', config: safeConfig() });
			return;
		}
		if (msg.type === 'state') {
			self.postMessage({ type: 'config', config: safeConfig() });
			return;
		}
		if (msg.type === 'dirs') {
			/* Synthesised from the mirror: OPFS has no readdir the C side can call,
			   but the whole tree is already in memory here. */
			const base = msg.path || workDir, whole = storage.dir && storage.dir(base);
			if (whole) { self.postMessage({ type: 'dirs', id: msg.id, path: base, dirs: whole.dirs || [], files: whole.files || [] }); return; }
			const dirs = new Set(), files = [];
			const under = (p) => p.startsWith(base === '/' ? '/' : base + '/');
			for (const p of storage.list(base)) {
				if (!under(p) || p.startsWith('/hako/')) continue;
				const rest = p.slice(base === '/' ? 1 : base.length + 1);
				const cut = rest.indexOf('/');
				if (cut === -1) { const st = storage.stat(p) || {}; files.push({ name: rest, bytes: st.size || 0, mtime: st.mtime || (storage.mtime ? storage.mtime(p) : 0) }); }
				else dirs.add(rest.slice(0, cut));
			}
			for (const d of storage.listDirs(base)) {
				if (!under(d) || d.startsWith('/hako/')) continue;
				const rest = d.slice(base === '/' ? 1 : base.length + 1);
				if (rest && rest.indexOf('/') === -1) dirs.add(rest);
			}
			self.postMessage({ type: 'dirs', id: msg.id, path: base, dirs: [...dirs], files });
			return;
		}
		if (msg.type === 'mount') {
			const path = await mountFolder(msg.handle || null);
			self.postMessage({ type: 'open', id: msg.id, path, files: msg.handle ? storage.list(path).length : 0 });
			return;
		}
		if (msg.type === 'open') {
			if (msg.path) {
				storage.mkdirp(msg.path);
				workDir = msg.path;
			}
			sessionId = null;
			self.postMessage({ type: 'open', id: msg.id, path: workDir });
			return;
		}
		if (msg.type === 'mkdir') {
			const ok = storage.mkdirp(msg.path) === true;
			await storage.flush();
			self.postMessage({ type: 'open', id: msg.id, path: workDir, ok });
			return;
		}
		if (msg.type === 'image') {
			/* A picked or pasted image waits here, and the prompt names its path: the
			   agent attaches an image path in a prompt the way it does for hake, so
			   the [image #N] it keeps comes from the same C as everywhere else. */
			const ext = { 'image/png': 'png', 'image/gif': 'gif', 'image/webp': 'webp' }[msg.mime] || 'jpg';
			const path = INBOX + '/' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8) + '.' + ext;
			storage.mkdirp(INBOX);
			const ok = storage.write(path, new Uint8Array(msg.bytes), false) === true;
			self.postMessage({ type: 'ok', id: msg.id, path: ok ? path : null });
			return;
		}
		if (msg.type === 'file-read') {
			const got = storage.read(msg.path), text = typeof got === 'string';
			self.postMessage({ type: 'ok', id: msg.id, text: text ? got : null, bytes: !text && got ? got : null });
			return;
		}
		if (msg.type === 'file-delete') {
			/* A folder is a prefix here, so removing one means removing what is
			   under it — there is no directory object to unlink. A store answers true, or
			   a number that says why not. */
			const p = msg.path;
			let n = 0, ok = true;
			for (const f of storage.list(p)) { if (storage.remove(f) === true) n++; else ok = false; }
			if (storage.remove(p) !== true) ok = false;
			if (n === 0) n = 1;
			await storage.flush();
			self.postMessage({ type: 'ok', id: msg.id, ok, removed: ok ? n : 0 });
			return;
		}
		if (msg.type === 'file-write') {
			storage.mkdirp(msg.path.replace(/\/[^/]*$/, '') || '/');
			const ok = storage.write(msg.path, msg.text, false) === true;
			await storage.flush();
			self.postMessage({ type: 'ok', id: msg.id, ok });
			return;
		}
		if (msg.type === 'session-use') {
			/* hako's own :resume or :session new, run now with nothing shown: its state
			   then names this chat, and every later run (a reload too) starts in it.
			   Forgetting the id here alone left the state on the old chat, which each
			   fresh instance resumed: a new chat went on in the old one (12-05, the app) */
			if (msg.session) { sessionId = msg.session; await runTurn([], null, true); }
			else await runTurn([JSON.stringify({ type: 'slash', cmd: ':session new' })], null, true);
			await storage.flush();
			self.postMessage({ type: 'sessions', id: msg.id, sessions: [], session: sessionId || '' });
			return;
		}
		if (msg.type === 'session-delete') {
			for (const p of storage.list(projectDir())) {
				if (['.jsonl', '.title', '.mark'].some((x) => p.endsWith('/' + msg.session + x)))
					storage.remove(p);
			}
			if (sessionId === msg.session) sessionId = null;
			await storage.flush();
			self.postMessage({ type: 'sessions', id: msg.id, sessions: [] });
			return;
		}
		if (msg.type === 'session-rename') {
			for (const p of storage.list(projectDir())) {
				if (p.endsWith('/' + msg.session + '.jsonl')) {
					const side = p.replace(/\.jsonl$/, '.title');
					if (msg.title && msg.title.trim()) storage.write(side, msg.title.trim() + '\n', false);
					else storage.remove(side);
				}
			}
			await storage.flush();
			self.postMessage({ type: 'sessions', id: msg.id, sessions: [] });
			return;
		}
		if (msg.type === 'session-mark') {
			/* pinned or archived, beside the chat the way hako keeps it; "" clears */
			const mark = msg.mark || '';
			const p = storage.list(projectDir()).find((x) => x.endsWith('/' + msg.session + '.jsonl'));
			const ok = !!p && ['', 'pinned', 'archived'].includes(mark);
			if (ok) {
				const side = p.replace(/\.jsonl$/, '.mark');
				if (mark) storage.write(side, mark + '\n', false); else storage.remove(side);
				await storage.flush();
			}
			self.postMessage({ type: 'ok', id: msg.id, ok });
			return;
		}
		if (msg.type === 'sessions') {
			/* ~/.hako/projects/<enc>/sessions/<id>.jsonl, scoped to this folder. */
			const out = [];
			for (const p of storage.list(projectDir())) {
				const c = p.endsWith('.jsonl') && chatOf(p);
				if (c) out.push(c);
			}
			self.postMessage({ type: 'sessions', id: msg.id, sessions: out });
			return;
		}
		if (msg.type === 'sessions-all') {
			/* Every folder's chats, newest folder first (this one first of all), for the
			   page's list of them all: the app works in many folders, each with its own */
			const paths = folderPaths(), here = projectKey(workDir), by = new Map();
			for (const p of storage.list(PROJECTS)) {
				const m = p.slice(PROJECTS.length + 1).match(/^([^/]+)\/sessions\/[^/]+\.jsonl$/);
				const c = m && chatOf(p);
				if (!c) continue;
				if (!by.has(m[1])) by.set(m[1], []);
				by.get(m[1]).push(c);
			}
			const folders = [...by].map(([key, chats]) => {
				const dir = paths.get(key) || '/' + key.slice(1);
				chats.sort((a, b) => b.mtime - a.mtime);
				return { dir, name: dir.split('/').filter(Boolean).pop() || dir, here: key === here, chats };
			}).sort((a, b) => (b.here - a.here) || (b.chats[0].mtime - a.chats[0].mtime));
			self.postMessage({ type: 'sessions', id: msg.id, dir: workDir, folders });
			return;
		}
		if (msg.type === 'history') {
			const paths = storage.list(projectDir()).filter((p) => p.endsWith(msg.session + '.jsonl'));
			const messages = [];
			if (paths.length) {
				for (const line of (storage.read(paths[0]) || '').split('\n')) {
					if (!line.trim()) continue;
					try { messages.push(JSON.parse(line)); } catch (e) { /* skip */ }
				}
			}
			self.postMessage({ type: 'history', id: msg.id, messages });
			return;
		}
		if (msg.type === 'run') {
			// Whatever the core prints on stdout is the JSONL protocol; stderr is
			// diagnostics. Pass both up and let the page decide.
			let over = !msg.lines.some((l) => l.startsWith('{"type":"prompt"'));
			await runTurn(msg.lines, (fd, line) => {
				if (fd === 1 && /^\{"type":"(done|error)"/.test(line)) over = true;
				if (fd === 1) self.postMessage({ type: 'out', line, n: msg.n });
				else self.postMessage({ type: 'log', line });
			}, false, msg);
			/* the prompt that named an image kept its own copy; another run (a key
			   still being pasted, a header refresh) leaves it waiting */
			const said = msg.lines.join('\n');
			for (const p of storage.list(INBOX)) if (said.includes(p)) storage.remove(p);
			await storage.flush();          /* persist what the turn wrote */
			/* it ended without a word (a hako before v0.4.9 reads no line over 4 KB): said, or
			   the page goes on thinking for good */
			if (!over) self.postMessage({ type: 'error', error: said.length > 4000
				? 'that message was too long for the hako in this page: up to 4,000 characters at a time, or put it in a file'
				: 'hako ended without an answer. try once more' });
			self.postMessage({ type: 'done', n: msg.n });
			return;
		}
	} catch (e) {
		/* Name the operation: "unknown transient reason" alone is unactionable. */
		console.error(e && e.stack || e);
		self.postMessage({ type: 'error', n: msg.n,
			error: (msg.type || 'worker') + ': ' + String(e && e.message || e) });
	}
}
