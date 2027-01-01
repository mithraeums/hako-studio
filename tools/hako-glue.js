// hako studio — the browser half of the platform seam in hako.c.
//
// hako.c never learns what a fetch or an OPFS handle is: it calls hkjs_*, and
// these answer. The native build swaps the same six functions for curl and
// POSIX. No agent logic lives here, and none ever should — a JS reimplementation
// of the loop is the one change that would end this project's reason to exist.
//
// The module is built by wasi-sdk clang, so it also imports wasi_snapshot_preview1.
// Everything it needs from that is supplied below: stdout/stderr, a clock, and
// randomness. Files do NOT go through WASI — they go through hkjs_fs_*, which is
// what lets the same C run against OPFS in a tab and a real filesystem natively.

/* What a store holds per file: a string for text, which every caller reads as
   one, or the bytes themselves for a file that is not UTF-8 and holds a NUL (an
   image). Decoding an image as text turned its bytes into U+FFFD, so a picture
   handed to the agent never got past its PNG/JPEG magic check. */
const utf8 = new TextDecoder('utf-8', { fatal: true }), lossy = new TextDecoder(), utf8enc = new TextEncoder();
export function asStored(u8) {
	try { return utf8.decode(u8); } catch (e) { /* not text */ }
	return u8.indexOf(0) >= 0 ? u8 : lossy.decode(u8);   /* callers hand over a copy */
}
export function catStored(a, b) {
	if (typeof a === 'string' && typeof b === 'string') return a + b;
	const x = typeof a === 'string' ? utf8enc.encode(a) : a, y = typeof b === 'string' ? utf8enc.encode(b) : b;
	const o = new Uint8Array(x.length + y.length);
	o.set(x); o.set(y, x.length);
	return o;
}

/* What a store answers to a change: true, or why not, as a number WASI has for it. C puts it in
   errno, so hako says "Permission denied" and not whatever went wrong last (a phone that refused
   a file read "Function not implemented", 12-25). */
const NOT = { access: 2, exists: 20, invalid: 28, io: 29, missing: 44, room: 51, other: 75 };
const answer = (r) => r === true ? 0 : -(typeof r === 'number' && r > 1 ? r : NOT.io);

/* A file, or a folder with all in it, moved or copied inside a store that is held in memory.
   As it is, whatever is in it; nothing already there is ever replaced. */
function shift({ files, times, dirs, dirty, gone, key }, from, to, copy) {
	const a = key(from), b = key(to), under = (k) => k === a || k.startsWith(a + '/');
	if (under(b) || a === '/') return NOT.invalid;
	if (files.has(b) || dirs.has(b) || [...files.keys()].some((k) => k.startsWith(b + '/'))) return NOT.exists;
	const fs = [...files.keys()].filter(under), ds = [...dirs].filter(under);
	if (!fs.length && !ds.length) return NOT.missing;
	for (const k of fs) {
		const t = b + k.slice(a.length);
		files.set(t, files.get(k)); times.set(t, copy ? Math.floor(Date.now() / 1000) : times.get(k) || 0);
		dirty.add(t); gone.delete(t);
		if (!copy) { files.delete(k); times.delete(k); dirty.delete(k); gone.add(k); }
	}
	for (const d of ds) {
		dirs.add(b + d.slice(a.length)); gone.delete(b + d.slice(a.length));
		if (!copy) { dirs.delete(d); gone.add(d); }
	}
	return true;
}

export function hakoImports({ memory, storage, log, stopped = false }) {
	const dec = new TextDecoder();
	const enc = new TextEncoder();
	const view = () => new DataView(memory.buffer);
	const bytes = () => new Uint8Array(memory.buffer);

	const readStr = (ptr, len) => {
		if (len !== undefined) return dec.decode(bytes().subarray(ptr, ptr + len));
		const b = bytes();
		let end = ptr;
		while (b[end]) end++;
		return dec.decode(b.subarray(ptr, end));
	};

	// C owns the memory it is handed back, so allocate through the module.
	let malloc = null;
	const setMalloc = (fn) => { malloc = fn; };
	const writeBytes = (buf) => {
		const ptr = malloc(buf.length + 1);
		bytes().set(buf, ptr);
		bytes()[ptr + buf.length] = 0;
		return ptr;
	};
	const writeStr = (s) => writeBytes(enc.encode(s));

	/* ---- waiting ----
	   C asks for a reply, or sleeps, and wants the answer on its next line. The build is made
	   to pause at those two calls (wasm-opt --asyncify, see the Makefile): the call starts the
	   work and C's stack is folded away, the worker goes on hearing messages, a stop among
	   them, and run() unfolds the stack again with the answer. It blocked in a synchronous
	   request before, and nothing could reach it until all of a reply had come (12-28). */
	const FOLD = 65536;                  /* room for the folded stack; more would trap, not spill */
	let mod = null, fold = 0, waiting = null, came, halt = null;
	const pause = (start, give) => {
		if (mod.asyncify_get_state() === 2) { mod.asyncify_stop_rewind(); return give(came); }
		fold = fold || malloc(FOLD);
		halt = new AbortController();
		waiting = start(halt.signal);
		const dv = view();
		dv.setUint32(fold, fold + 8, true);
		dv.setUint32(fold + 4, fold + FOLD, true);
		mod.asyncify_start_unwind(fold);
		return 0;
	};
	const run = async (exports) => {
		mod = exports;
		for (mod._start(); waiting; mod._start()) {
			mod.asyncify_stop_unwind();
			came = await waiting;
			waiting = halt = null;
			mod.asyncify_start_rewind(fold);
		}
	};
	const stop = () => { stopped = true; if (halt) halt.abort(); };

	// ---- WASI: only what a browser can honestly provide ---------------------
	const ERRNO_OK = 0, ERRNO_BADF = 8, ERRNO_NOSYS = 52;
	let stdoutLine = '', stderrLine = '';

	const emit = (fd, text) => {
		let buf = fd === 1 ? stdoutLine : stderrLine;
		buf += text;
		let nl;
		while ((nl = buf.indexOf('\n')) >= 0) {
			log(fd, buf.slice(0, nl));
			buf = buf.slice(nl + 1);
		}
		if (fd === 1) stdoutLine = buf; else stderrLine = buf;
	};

	const wasi = {
		fd_write(fd, iovs, iovsLen, nwritten) {
			const dv = view();
			let total = 0, text = '';
			for (let i = 0; i < iovsLen; i++) {
				const p = dv.getUint32(iovs + i * 8, true);
				const l = dv.getUint32(iovs + i * 8 + 4, true);
				text += dec.decode(bytes().subarray(p, p + l));
				total += l;
			}
			if (fd === 1 || fd === 2) emit(fd, text);
			dv.setUint32(nwritten, total, true);
			return ERRNO_OK;
		},
		// stdin does not exist here: every prompt the agent would have read from a
		// terminal is answered by the front end instead.
		fd_read: (fd, iovs, iovsLen, nread) => { view().setUint32(nread, 0, true); return ERRNO_OK; },
		fd_close: () => ERRNO_OK,
		fd_seek: (fd, off, whence, out) => { view().setBigUint64(out, 0n, true); return ERRNO_OK; },
		fd_fdstat_get(fd, out) {
			const dv = view();
			// Regular file, never a character device: isatty() must be false here,
			// or the agent renders its interactive terminal UI (boxes, pickers,
			// ANSI) instead of the JSONL a front end can parse.
			dv.setUint8(out, 4);
			dv.setUint16(out + 2, 0, true);
			dv.setBigUint64(out + 8, 0n, true);
			dv.setBigUint64(out + 16, 0n, true);
			return ERRNO_OK;
		},
		fd_prestat_get: () => ERRNO_BADF,               // no preopened directories
		fd_prestat_dir_name: () => ERRNO_BADF,
		path_open: () => ERRNO_NOSYS,                   // files go through hkjs_fs_*
		path_filestat_get: () => ERRNO_NOSYS,
		path_unlink_file: () => ERRNO_NOSYS,
		path_create_directory: () => ERRNO_NOSYS,
		fd_filestat_get: () => ERRNO_NOSYS,
		fd_readdir: () => ERRNO_NOSYS,
		clock_time_get(id, precision, out) {
			view().setBigUint64(out, BigInt(Date.now()) * 1000000n, true);
			return ERRNO_OK;
		},
		random_get(ptr, len) {
			crypto.getRandomValues(bytes().subarray(ptr, ptr + len));
			return ERRNO_OK;
		},
		environ_sizes_get(count, size) {
			const dv = view();
			dv.setUint32(count, 1, true);
			dv.setUint32(size, enc.encode('HOME=/hako\0').length, true);
			return ERRNO_OK;
		},
		environ_get(ptrs, buf) {
			// One variable, because paths in this build are OPFS keys and every
			// one of them is rooted at HOME.
			const dv = view();
			const s = enc.encode('HOME=/hako\0');
			bytes().set(s, buf);
			dv.setUint32(ptrs, buf, true);
			return ERRNO_OK;
		},
		args_sizes_get(count, size) {
			const dv = view();
			dv.setUint32(count, 0, true);
			dv.setUint32(size, 0, true);
			return ERRNO_OK;
		},
		args_get: () => ERRNO_OK,
		proc_exit: (code) => { throw new HakoExit(code); },
		sched_yield: () => ERRNO_OK,
		/* sleep(). Device-code logins poll on it, and answering ENOSYS turns that
		   poll into a hot loop hammering the token endpoint. A stop ends it. */
		poll_oneoff: (inPtr, outPtr, n, nevents) => pause((signal) => {
			const dv = view(), ids = [];
			let ms = 0;
			for (let i = 0; i < n; i++) {
				const sub = inPtr + i * 48;
				ids.push(dv.getBigUint64(sub, true));
				if (dv.getUint8(sub + 8) !== 0) continue;      /* clock subscriptions only */
				ms = Math.max(ms, Math.min(Number(dv.getBigUint64(sub + 24, true)) / 1e6, 30000));
			}
			/* asked again to answer, C passes whatever is at hand: what it said the first time counts */
			return new Promise((done) => {
				const over = () => done({ outPtr, nevents, ids });
				if (stopped) return over();
				setTimeout(over, ms);
				signal.addEventListener('abort', over);
			});
		}, (said) => {
			const dv = view();
			said.ids.forEach((id, i) => {
				const ev = said.outPtr + i * 32;
				dv.setBigUint64(ev, id, true);
				dv.setUint16(ev + 8, 0, true);
				dv.setUint8(ev + 10, 0);
			});
			dv.setUint32(said.nevents, said.ids.length, true);
			return ERRNO_OK;
		}),
		// The rest of what wasi-libc references. Answering ENOSYS is honest: this
		// build's files go through hkjs_fs_*, so nothing should reach these.
		fd_fdstat_set_flags: () => ERRNO_OK,
		path_readlink: () => ERRNO_NOSYS,
		path_rename: () => ERRNO_NOSYS,
		path_symlink: () => ERRNO_NOSYS,
	};

	/* Paths arrive as the agent built them, which includes forms like
	   "/work/." from a tool called with ".". The store is keyed by exact
	   string, so an unnormalised path matches nothing and reads as an empty
	   directory rather than an error. */
	const norm = (p) => {
		const abs = String(p || '');
		const out = [];
		for (const seg of abs.split('/')) {
			if (!seg || seg === '.') continue;
			if (seg === '..') { out.pop(); continue; }
			out.push(seg);
		}
		return '/' + out.join('/');
	};

	// ---- the seam -----------------------------------------------------------
	// C wants values, not promises. Files are in memory or a loopback call away,
	// so they answer at once; a request to a provider pauses C (above).
	let replyHeaders = '';   /* the last reply's, for the plan limits they carry */
	const env = {
		hkjs_http_fetch: (methodPtr, urlPtr, headersPtr, bodyPtr, stream, timeout) => pause(async (signal) => {
			// The key is the user's and goes straight to the provider: no server
			// of ours is in the path, by design.
			const req = {
				method: readStr(methodPtr),
				url: readStr(urlPtr),
				headers: parseHeaders(readStr(headersPtr)),
				body: readStr(bodyPtr),
				stream, timeout, signal,          /* a hako before v0.4.11 names no timeout: none */
			};
			const text = stopped ? '' : await storage.http(req);
			replyHeaders = req.replyHeaders || '';
			return text;
		}, (text) => text === null ? 0 : writeStr(text)),
		/* the user stopped this run: hako keeps what came and calls nothing more */
		hkjs_http_stopped: () => stopped ? 1 : 0,
		/* only what the provider's CORS exposes: often nothing, and then no ring */
		hkjs_http_headers: () => writeStr(replyHeaders),
		hkjs_fs_read(pathPtr, outPtrPtr, outLenPtr) {
			const got = storage.read(norm(readStr(pathPtr)));
			if (got === null || got === undefined) return -1;
			const buf = typeof got === 'string' ? enc.encode(got) : got;
			/* writeBytes allocates, and an allocation can grow memory — which detaches
			   every view made before it. Take the view after. */
			const ptr = writeBytes(buf);
			const dv = view();
			dv.setUint32(outPtrPtr, ptr, true);
			dv.setUint32(outLenPtr, buf.length, true);
			return 0;
		},
		/* an append is a log line: text, as it always was */
		hkjs_fs_write: (pathPtr, dataPtr, len, append) =>
			answer(storage.write(norm(readStr(pathPtr)),
			                     append ? readStr(dataPtr, len) : asStored(bytes().slice(dataPtr, dataPtr + len)), !!append)),
		hkjs_fs_stat(pathPtr, sizePtr, mtimePtr, isDirPtr) {
			const st = storage.stat(norm(readStr(pathPtr)));
			if (!st) return 0;
			const dv = view();
			if (sizePtr)  dv.setUint32(sizePtr, st.size | 0, true);
			if (mtimePtr) dv.setUint32(mtimePtr, st.mtime | 0, true);
			if (isDirPtr) dv.setUint32(isDirPtr, st.isDir ? 1 : 0, true);
			return 1;
		},
		hkjs_fs_mkdirp: (pathPtr) => answer(storage.mkdirp(norm(readStr(pathPtr)))),
		/* hako's unlink and its rmdir: a folder with something in it stays, as on a computer */
		hkjs_fs_remove: (pathPtr) => answer(storage.remove(norm(readStr(pathPtr)), true)),
		hkjs_fs_move: (fromPtr, toPtr, copy) => answer(storage.move(norm(readStr(fromPtr)), norm(readStr(toPtr)), !!copy)),
		/* One level of a directory: "name" per line, directories with a trailing
		   slash, the shape hkListDir has always produced. The app's shell can say one level.
		   It was asked for all there is under a folder, and stops at five thousand files: one
		   beside a large folder could be missing here, and from a search, as the disk had it
		   (12-26). */
		hkjs_fs_list(pathPtr) {
			const base = norm(readStr(pathPtr));
			const pre = base === '/' ? '/' : base + '/';
			const names = new Set();
			const there = storage.stat(base), one = there && storage.dir ? storage.dir(base, true) : null;
			const files = one ? one.files.map((f) => pre + f.name) : there ? storage.list(base) : [];
			const dirs = one ? one.dirs.map((d) => pre + d) : there && storage.listDirs ? storage.listDirs(base) : [];
			for (const f of files) {
				if (!f.startsWith(pre)) continue;
				const rest = f.slice(pre.length);
				const cut = rest.indexOf('/');
				names.add(cut === -1 ? rest : rest.slice(0, cut) + '/');
			}
			for (const d of dirs) {
				if (!d.startsWith(pre)) continue;
				const rest = d.slice(pre.length);
				if (rest && rest.indexOf('/') === -1) names.add(rest + '/');
			}
			return writeStr([...names].sort().join('\n') + (names.size ? '\n' : ''));
		},
	};

	return { wasi_snapshot_preview1: wasi, env, setMalloc, run, stop };
}

/* One call to a provider, and what came of it: to its end, to hako's own limit for it
   (req.timeout, in seconds) or to a stop (req.signal). The headers a reply came with go to
   req.replyHeaders. `url` and `init` are the request as it leaves here. */
export async function askOut(req, url, init) {
	const end = new AbortController(), cut = () => end.abort();
	if (req.signal) req.signal.addEventListener('abort', cut);
	let text = '', late = false;
	const timer = req.timeout > 0 ? setTimeout(() => { late = true; cut(); }, req.timeout * 1000) : 0;
	try {
		const r = await fetch(url, { ...init, signal: end.signal });
		req.replyHeaders = [...r.headers].map(([k, v]) => k + ': ' + v).join('\r\n');
		const from = r.body.getReader(), dec = new TextDecoder();
		for (let p; !(p = await from.read()).done;) text += dec.decode(p.value, { stream: true });
		return text + dec.decode();
	} catch (e) {
		if (req.signal && req.signal.aborted) return req.stream ? text.slice(0, text.lastIndexOf('\n') + 1) : '';      /* whole lines: half of one is half a JSON */
		// A network error must not read as an empty response — that
		// ambiguity cost real debugging time on the native side.
		const no = JSON.stringify({ error: { message: late ? 'no answer within ' + req.timeout + (req.timeout === 1 ? ' second' : ' seconds') : String(e?.message || e) } });
		return req.stream && /^data:/m.test(text) ? text + '\n\ndata: ' + no + '\n\n' : no;      /* cut off on the way: hako keeps the part */
	} finally { clearTimeout(timer); }
}

export class HakoExit extends Error {
	constructor(code) { super('exit ' + code); this.code = code; }
}

// Headers arrive in curl's `-H 'K: V'` form because that is what the native
// backend needed. Parse them back rather than fork the C signature.
export function parseHeaders(raw) {
	const out = {};
	const re = /-H\s+'([^:]+):\s*([^']*)'/g;
	let m;
	while ((m = re.exec(raw || '')) !== null) out[m[1].trim()] = m[2].trim();
	return out;
}

// ---- a real folder on the real disk ----------------------------------------
// showDirectoryPicker() gives a live handle to a directory the user chose.
// Chromium only. The API is async and C blocks, so the folder is mirrored into
// memory once, served synchronously, and changed files written back per turn.
export async function dirStorage(handle) {
	const files = new Map();          // "/Notes/todo.md" -> contents
	const times = new Map();          // same key -> last modified, seconds (for "recent files")
	const dirs = new Set(['/']);
	const dirty = new Set();
	const gone = new Set();
	const SKIP = new Set(['.git', 'node_modules', '.DS_Store', '.hako']);
	const MAX_FILE = 2 * 1024 * 1024;

	const key = (p) => ('/' + String(p).split('/').filter(Boolean).join('/'));
	const parts = (p) => key(p).split('/').filter(Boolean);

	async function load(dir, prefix, depth) {
		if (depth > 8) return;
		for await (const [name, h] of dir.entries()) {
			if (SKIP.has(name)) continue;
			const p = prefix + '/' + name;
			if (h.kind === 'directory') { dirs.add(p); await load(h, p, depth + 1); }
			else {
				try {
					const f = await h.getFile();
					if (f.size > MAX_FILE) continue;
					const text = await f.text();
					if (text.indexOf('\u0000') >= 0) continue;   /* binary */
					files.set(p, text);
					times.set(p, Math.floor(f.lastModified / 1000));
				} catch { /* unreadable: treat as absent */ }
			}
		}
	}
	await load(handle, '', 0);

	async function dirHandle(p, create) {
		let dir = handle;
		for (const seg of parts(p).slice(0, -1))
			dir = await dir.getDirectoryHandle(seg, { create });
		return dir;
	}

	return {
		read: (p) => (files.has(key(p)) ? files.get(key(p)) : null),
		write(p, data, append) {
			const k = key(p);
			files.set(k, append && files.has(k) ? catStored(files.get(k), data) : data);
			times.set(k, Math.floor(Date.now() / 1000));
			dirty.add(k);
			gone.delete(k);
			return true;
		},
		stat(p) {
			const k = key(p);
			if (files.has(k)) return { size: files.get(k).length, mtime: 0, isDir: false };
			if (dirs.has(k) || k === '/') return { size: 0, mtime: 0, isDir: true };
			for (const f of files.keys()) if (f.startsWith(k + '/')) return { size: 0, mtime: 0, isDir: true };
			return null;
		},
		mkdirp(p) { dirs.add(key(p)); return true; },
		list(prefix) {
			const k = key(prefix);
			return [...files.keys()].filter((f) => k === '/' ? true : f.startsWith(k + '/'));
		},
		listDirs(prefix) {
			const k = key(prefix) === '/' ? '' : key(prefix);
			return [...dirs].filter((d) => d.startsWith(k + '/'));
		},
		remove(p) { const k = key(p); files.delete(k); times.delete(k); dirty.delete(k); dirs.delete(k); gone.add(k); return true; },
		move: (from, to, copy) => shift({ files, times, dirs, dirty, gone, key }, from, to, copy),
		mtime: (p) => times.get(key(p)) || 0,

		async flush() {
			for (const d of dirs) {
				if (d === '/') continue;
				try {
					let cur = handle;
					for (const seg of parts(d)) cur = await cur.getDirectoryHandle(seg, { create: true });
				} catch { /* denied: the write below will report it */ }
			}
			for (const k of dirty) {
				try {
					const dir = await dirHandle(k, true);
					const fh = await dir.getFileHandle(parts(k).pop(), { create: true });
					const w = await fh.createWritable();
					await w.write(files.get(k));
					await w.close();
				} catch { /* permission revoked or locked: mirror still holds it */ }
			}
			dirty.clear();
			for (const k of [...gone].sort((a, b) => b.length - a.length)) {      /* what is in a folder before the folder */
				try { await (await dirHandle(k, false)).removeEntry(parts(k).pop()); } catch {}
			}
			gone.clear();
		},
	};
}

// ---- a real folder, by way of a native shell -------------------------------
// A WebView shell holds the folder grant and serves it over loopback. Its
// JS-to-native channel is async and the agent blocks, so this uses sync XHR.
export function nativeStorage(base) {
	const ask = (method, path, query, body, raw) => {
		const x = new XMLHttpRequest();
		const qs = Object.entries(query).map(([k, v]) => k + '=' + encodeURIComponent(v)).join('&');
		/* Relative: the shell serves under a per-launch path prefix. */
		x.open(method, base + path + '?' + qs, false);
		if (raw) x.responseType = 'arraybuffer';     /* a worker may, a page may not */
		try { x.send(body === undefined ? null : body); } catch (e) { return null; }
		return x;
	};
	const well = (x) => !!x && x.status >= 200 && x.status < 300;
	const call = (...a) => { const x = ask(...a); return well(x) ? x.responseText : null; };
	const json = (r) => { try { return r === null ? null : JSON.parse(r); } catch (e) { return null; } };
	/* a change: done, or the kind of no the shell gave */
	const SAID = { 403: NOT.access, 404: NOT.missing, 409: NOT.exists, 507: NOT.room };
	const did = (...a) => { const x = ask(...a); return well(x) || (x && SAID[x.status]) || NOT.io; };
	return {
		root: () => (json(call('GET', 'fs/root', {})) || {}).path || '/',
		/* as bytes: read as text, a picture came out broken */
		read: (path) => { const x = ask('GET', 'fs/read', { path }, undefined, true); return well(x) ? asStored(new Uint8Array(x.response)) : null; },
		write: (path, data, append) => did('POST', 'fs/write', { path, append: append ? 1 : 0 }, data),
		stat: (path) => json(call('GET', 'fs/stat', { path })),
		mkdirp: (path) => did('POST', 'fs/mkdirp', { path }),
		remove: (path, empty) => did('POST', 'fs/remove', empty ? { path, empty: 1 } : { path }),
		move: (path, to, copy) => did('POST', copy ? 'fs/copy' : 'fs/move', { path, to }),
		/* one level, sizes and times with it, or its names alone, which is quicker; an app from
		   before it says 404, and the worker asks file by file */
		dir: (path, names) => json(call('GET', 'fs/dir', names ? { path, names: 1 } : { path })),
		list: (prefix) => (json(call('GET', 'fs/list', { prefix })) || {}).files || [],
		listDirs: (prefix) => (json(call('GET', 'fs/listdirs', { prefix })) || {}).dirs || [],
		flush: async () => {},          /* the shell writes through */
	};
}

/* Is a shell hosting us? */
export async function nativeRoot(base) {
	try {
		const r = await fetch(base + 'fs/root');
		if (!r.ok) return null;
		return (await r.json()).path || null;
	} catch (e) { return null; }
}

// ---- routing ---------------------------------------------------------------
// Agent state (the API key above all) stays on the device; the work goes in the
// chosen folder. One path prefix decides which, so hako.c sees a single store.
export function mountedStorage(device, mount, mountAt) {
	const pick = (p) => (mount && mountAt && (p === mountAt || p.startsWith(mountAt + '/')))
		? { s: mount, rel: p.slice(mountAt.length) || '/' }
		: { s: device, rel: p };
	return {
		http: (req) => device.http(req),
		read: (p) => { const { s, rel } = pick(p); return s.read(rel); },
		write: (p, d, a) => { const { s, rel } = pick(p); return s.write(rel, d, a); },
		stat: (p) => { const { s, rel } = pick(p); return s.stat(rel); },
		dir: (p, names) => { const { s, rel } = pick(p); return s.dir ? s.dir(rel, names) : null; },
		mkdirp: (p) => { const { s, rel } = pick(p); return s.mkdirp(rel); },
		remove: (p, empty) => { const { s, rel } = pick(p); return s.remove(rel, empty); },
		move: (from, to, copy) => { const a = pick(from), b = pick(to); return a.s === b.s ? a.s.move(a.rel, b.rel, copy) : NOT.other; },
		mtime: (p) => { const { s, rel } = pick(p); return s.mtime ? s.mtime(rel) : 0; },
		list(prefix) {
			const { s, rel } = pick(prefix);
			const out = s.list(rel);
			return s === mount ? out.map((f) => mountAt + (f === '/' ? '' : f)) : out;
		},
		listDirs(prefix) {
			const { s, rel } = pick(prefix);
			const out = s.listDirs ? s.listDirs(rel) : [];
			return s === mount ? out.map((d) => mountAt + d) : out;
		},
		async flush() { await device.flush(); if (mount) await mount.flush(); },
	};
}

// ---- OPFS storage: where the agent's own state lives ------------------------
// OPFS only offers *one* synchronous call — createSyncAccessHandle — and even
// that requires an async getFileHandle first. There is no sync way to resolve a
// path. So the tree is mirrored into memory at boot, the seam works against the
// mirror (synchronously, as C requires), and dirty files are flushed back after
// each turn. Origin-private throughout: invisible to the user and to every other
// site, and never sent anywhere.
export async function opfsStorage() {
	const root = await navigator.storage.getDirectory();
	const files = new Map();          // "/hako/.hakorc" -> contents
	const times = new Map();          // same key -> last modified, seconds (for "recent files")
	const dirs = new Set(['/']);
	const dirty = new Set();
	const gone = new Set();

	const key = (p) => ('/' + String(p).split('/').filter(Boolean).join('/'));
	const parts = (p) => key(p).split('/').filter(Boolean);

	/* The whole tree is held in memory so the blocked C side can read it
	   synchronously, so what goes in has to stay bounded. */
	const MAX_MIRROR = 4 * 1024 * 1024;
	async function load(dir, prefix) {
		for await (const [name, handle] of dir.entries()) {
			const p = prefix + '/' + name;
			if (handle.kind === 'directory') { dirs.add(p); await load(handle, p); }
			else {
				try {
					const f = await handle.getFile();
					if (f.size > MAX_MIRROR) continue;
					files.set(p, asStored(new Uint8Array(await f.arrayBuffer())));
					times.set(p, Math.floor(f.lastModified / 1000));
				} catch { /* locked or unreadable: treat as absent */ }
			}
		}
	}
	await load(root, '');

	async function dirHandle(p, create) {
		let dir = root;
		for (const seg of parts(p).slice(0, -1))
			dir = await dir.getDirectoryHandle(seg, { create });
		return dir;
	}

	return {
		http: (req) => askOut(req, req.url, { method: req.method || 'GET', headers: req.headers,
			body: req.body && req.method !== 'GET' ? req.body : undefined }),
		read: (p) => (files.has(key(p)) ? files.get(key(p)) : null),
		write(p, data, append) {
			const k = key(p);
			files.set(k, append && files.has(k) ? catStored(files.get(k), data) : data);
			times.set(k, Math.floor(Date.now() / 1000));
			dirty.add(k);
			gone.delete(k);
			return true;
		},
		stat(p) {
			const k = key(p);
			if (files.has(k)) return { size: files.get(k).length, mtime: 0, isDir: false };
			if (dirs.has(k)) return { size: 0, mtime: 0, isDir: true };
			for (const f of files.keys()) if (f.startsWith(k + '/')) return { size: 0, mtime: 0, isDir: true };
			return null;
		},
		mkdirp(p) { dirs.add(key(p)); return true; },
		list(prefix) {
			const k = key(prefix);
			return [...files.keys()].filter((f) => f.startsWith(k + '/'));
		},
		listDirs(prefix) {
			const k = key(prefix) === '/' ? '' : key(prefix);
			return [...dirs].filter((d) => d !== '/' && d.startsWith(k + '/'));
		},
		remove(p) { const k = key(p); files.delete(k); times.delete(k); dirty.delete(k); dirs.delete(k); gone.add(k); return true; },
		move: (from, to, copy) => shift({ files, times, dirs, dirty, gone, key }, from, to, copy),
		mtime: (p) => times.get(key(p)) || 0,

		async flush() {
			for (const k of dirty) {
				try {
					const dir = await dirHandle(k, true);
					const fh = await dir.getFileHandle(parts(k).pop(), { create: true });
					const w = await fh.createWritable();
					await w.write(files.get(k));
					await w.close();
				} catch (e) { /* quota or lock: the mirror still holds it this session */ }
			}
			dirty.clear();
			for (const k of [...gone].sort((a, b) => b.length - a.length)) {      /* what is in a folder before the folder */
				try { await (await dirHandle(k, false)).removeEntry(parts(k).pop()); } catch {}
			}
			gone.clear();
		},
	};
}
