<p align="center">
  <a href="https://mithraeums.github.io">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://mithraeums.github.io/assets/banner-hako-studio-night.png"/>
      <img src="https://mithraeums.github.io/assets/banner-hako-studio.png" alt="hako studio: the agent in a browser, for every device you own" width="100%"/>
    </picture>
  </a>
</p>

<p align="center">
  <em>The hako agent in a browser tab. One binary, your files, your models, any device on your network.</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v0.2.9-ece7da?style=flat-square&labelColor=14130f" alt="v0.2.9"/>
  <img src="https://img.shields.io/badge/license-GPL--3.0-ece7da?style=flat-square&labelColor=14130f" alt="GPL-3.0"/>
  <img src="https://img.shields.io/badge/UI-single%20file-ece7da?style=flat-square&labelColor=14130f" alt="single file UI"/>
  <img src="https://img.shields.io/badge/deps-none-ece7da?style=flat-square&labelColor=14130f" alt="no dependencies"/>
</p>

<p align="center">
  <sub><a href="https://mithraeums.github.io">site</a> &nbsp;·&nbsp; <a href="https://github.com/mithraeums/hako-code">hako-code</a> &nbsp;·&nbsp; <a href="https://github.com/mithraeums/hako">hako (engine)</a> &nbsp;·&nbsp; <a href="https://github.com/mithraeums/hako-edit">hako-edit</a> &nbsp;·&nbsp; <a href="CHANGELOG.md">changelog</a> &nbsp;·&nbsp; <a href="https://github.com/mithraeums">org</a></sub>
</p>

<br>

<!-- studio media: the real page served by hako --serve, answering with hako-sho (Code/mithraeums/.claude/web/look/studio.py).
     paper (washi) by day, night (mithraeum) in dark mode; width only, never a height, so GitHub never stretches them -->
<p align="center">
  <img src="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/turn.gif?raw=true" alt="hako studio in a code session (hako --serve): a question about main.c, the read_file tool asking first, then the answer" width="100%"/>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/landing-night.png?raw=true"/>
    <img src="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/landing.png?raw=true" alt="the chat landing in the browser: the HAKO wordmark, a greeting for the time of day and the composer" width="100%"/>
  </picture><br/>
  <sub><b>chat</b>, the agent in your browser (HAKO): an empty chat is a landing, a greeting and the composer</sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/chat-night.png?raw=true"/>
    <img src="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/chat.png?raw=true" alt="a finished turn: its tool calls folded into one worked row, and the answer in markdown" width="100%"/>
  </picture><br/>
  <sub><b>code</b>, a session on your computer (CODE): a turn's tool calls fold into one row, replies in markdown</sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/queue-night.png?raw=true"/>
    <img src="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/queue.png?raw=true" alt="a line typed while the turn runs waits over the composer, with send now and a cross to drop it" width="100%"/>
  </picture><br/>
  <sub>type while it works: the line waits for the turn to end, or <b>send now</b> puts it into the turn</sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/look-night.png?raw=true"/>
    <img src="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/look.png?raw=true" alt="the same chat over a background: rays on paper, stars at night" width="100%"/>
  </picture><br/>
  <sub>backgrounds, set in the page: rays, stars, dusk or a picture of your own, over a paper grain</sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/settings-night.png?raw=true"/>
    <img src="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/settings.png?raw=true" alt="settings, on its first tab: every theme as a small preview, and light or dark" width="100%"/>
  </picture><br/>
  <sub>settings: how it looks, how hako behaves, and a plain answer on where your data lives</sub>
</p>

<p align="center">
  <img src="https://github.com/mithraeums/mithraeums.github.io/blob/main/assets/readme-screenshots/hako-studio/phone.png?raw=true" alt="hako studio on a phone, in washi and in mithraeum" width="100%"/><br/>
  <sub>on a phone: washi and mithraeum</sub>
</p>

<table>
  <tr>
    <td width="33%" valign="top"><b>No backend.</b><br/><sub>Static files and your own device. No database, no account, no telemetry, nothing proxied. What you write, your key and the files the model opens go from your device to the provider you picked, never to a server of ours.</sub></td>
    <td width="33%" valign="top"><b>One agent, three shapes.</b><br/><sub>The same <code>hako.c</code> compiled natively and to WebAssembly. Hosted page, container, or <code>hako --serve</code>: same loop, same tools, same session format. Nothing reimplemented in JavaScript.</sub></td>
    <td width="33%" valign="top"><b>Every device you own.</b><br/><sub>Run it from the machine with your files and drive it from the couch, or open the page on a phone and let the agent run there. <code>--token</code> when it leaves the loopback.</sub></td>
  </tr>
</table>

<p align="center"><sub><b>—— I ——</b></sub></p>

## Overview

- **Three ways to run it, one piece of software.** `hako.c` is compiled twice:
  natively for the binary, and to WebAssembly for the browser. What differs is
  only what sits underneath, which is what decides whether there is a shell and
  a real filesystem.

  | | how | files | shell · local models |
  |---|---|---|---|
  | **hosted** | a static page, e.g. `hako.mithraeum.studio` | browser storage, or a folder you grant (Chromium desktop) | no |
  | **container** | `docker run -p 8080:80 hako-studio` | same as hosted: the agent runs in *your* browser, not in the container | no |
  | **binary** | `hako --serve` | real folders on that machine | yes |

- **What the browser build cannot do**, because a browser sandbox does not permit
  it: run a shell, run local hako models (a subprocess), or complete an OAuth
  sign-in (provider token endpoints refuse cross-origin requests). It takes API
  keys, and those go from the page straight to the provider. Work is kept in
  browser storage unless a real folder is granted; **clearing site data erases
  it**, so save what matters out of the files list.
- **It *is* the agent.** `hako --serve` is a mode of the agent binary, not a wrapper around it:
  the same loop, providers, tools and session format that run in the terminal, carried to the
  browser over HTTP + Server-Sent Events. Nothing is reimplemented in JavaScript, and there is
  no child process to keep alive. Update `hako`, and studio updates with it. In the browser the
  same code runs as WebAssembly against a platform seam. A JS reimplementation of the agent
  loop is the one change this project will not take.
- **Shared state with the CLI** *(binary)*. Sessions, `~/.hako/credentials`, skills, `~/.hakorc`
  and per-project trust are the same files the terminal uses. `:resume` in either surface picks
  up the other's conversation. In the browser the same layout exists, in that origin's storage.
- **Tool calls ask first** *(binary)*. Every `write_file`, `edit_file`, `run_shell` and read
  pauses for **allow once · deny · always**, mirroring the CLI's `y`/`n`/`a` scoping:
  project-wide for reads and writes, exact-command for shell. A wasm turn cannot pause to ask,
  so the browser build does not gate: there the boundary is the sandbox itself.
- **Any folder, per-folder sessions.** Browse, open a project, and the sidebar lists that
  project's conversations. Resume renders the full stored transcript; delete removes the jsonl.
  A session belongs to a directory, never to a provider or a model.
- **Local models first** *(binary)*. Installed weights, loose `.mlf2` files found in `~/Downloads`
  or any folder you add (symlinked into place, never copied, never moved), and `:pull` for the
  rest. Cloud catalogs come from the provider. The browser build lists only what a page can
  reach, so local models and OAuth providers are hidden there rather than offered and broken.
- **Themes from the one rc.** `terminal` by default (a plain palette that follows your system's
  light or dark), plus the suite's 19 and any custom theme in `~/.hakorc`. With `hako --serve`
  the page reads the rc; `studio.theme=` gives the page its own. Over any theme, a background
  set in the page (rays, stars, dusk, or a picture of yours, kept in that browser) and a paper
  grain you can turn off.
- **Talk while it works.** A line typed mid-turn waits over the composer and goes when the
  turn ends; **send now** puts it into the running turn, read after the step it is on, the way
  a person would cut in. `:mode auto` mid-turn takes at once and answers the tool that is
  waiting, so switching never means clicking through the approvals first.
- **Turns that read at a glance.** A turn's tool calls fold into one row (`worked · 3 steps`,
  and what failed), open on a tap; an edit shows the lines it changes, before you allow it or
  under its result; code blocks carry a copy button. Motion is light and goes quiet when the
  system asks for reduced motion.
- **What a turn costs.** The thinking line counts calls, tokens up and down and the price as they
  come in, and the total stays under the reply until the next turn.
- **Files open as what they are.** Code in color with its lines numbered, a table as a table, notes
  as a page, a sound with a play button, a PDF, a drawing. On a computer the file stands beside the
  chat, on a phone it takes the screen. What a turn made stands under its reply, to open or to save,
  and a name in a reply opens its file, `src/frost.py:12` at that line. A web page runs in a frame
  of its own that sees neither your chats nor your keys and reaches no network.
- **Pictures, sound and video.** `![a chart](chart.png)` in a reply shows the file from the
  project: tap a picture to see it whole, save it or share it; audio and video get a player. A
  picture on the web says which site it is from and loads when you tap it, never by itself, since
  an address can carry part of a chat away.
- **More than one of you.** When several hakos share a chat, the header shows who is on it
  and who is working, each reply carries its author's mark, rows between them show who spoke
  to whom, and `:say` lines from people read as chat.
- **What is left of your plan.** A ring in the header with the fullest limit your provider
  reports: the week when it is nearly gone, the 5 hours otherwise. Tap it for every window and
  when each resets; a prepaid key shows its balance.
- **Who said it.** Each reply wears its provider's logo (Anthropic, OpenAI, Nous, OpenRouter,
  Copilot and more, hako's own for a local model), drawn in the theme's color.
- **Read aloud.** The speaker under a reply reads from there to the end of the chat, and `:voice on`
  reads each new one. Only the device's own voices are used, so the text never leaves it.
- **Your code sessions, from anywhere** *(invite beta)*. Run `:remote on` in a terminal hako
  and sign in at hako.mithraeum.studio on any device: the code view lists the sessions running on
  your computers, and opening one turns the page into that session. From a phone, "new session"
  begins another beside the one in your terminal, in the same folder; `:remote off` ends both.
  Every byte is sealed in the tab (Noise, by `hako.wasm`) and opened only by your computer; the
  relay in between routes ciphertext and keeps no chats. Details below.
- **One look, from a phone to a desk.** No bars: a box to write in, which holds +, the model, the
  mode and send, with chat, code and files as icons under it, and every menu a page of its own. From
  1024px wide the menu stands beside the chat with chat, code and files at its top. Touch targets,
  keyboard-aware layout, add-to-home-screen.
  Serve it from the machine you are sitting at and drive it from the couch, or open the hosted
  page and let the agent run on the phone itself. On a home screen it keeps the chats of your last
  eight code sessions, so one opens at once on the line you were reading, and is there to read
  with no network.
- **Nothing to install.** libc and pthread. No framework, no CDN, no build step for the page.
  The UI is one HTML file, compiled into the binary, so a single executable is the whole
  product, and the same file is what the hosted page and the container serve.

<p align="center"><sub><b>—— II ——</b></sub></p>

## Build & Run

### The page and the container

```sh
make            # build hako.wasm and assemble dist/
make serve      # dist/ on http://localhost:8080, nothing cached
make serve-tls  # the same over self-signed HTTPS, for a phone (OPFS needs a secure context)
make docker     # container image serving dist/
make test       # bundle sanity, the wasm behavior tests, theme sync, and the browser test
```

`make test` runs `make check` (one file, nothing external, plus node tests of the wasm) and,
when playwright and a built `../hako-code/hako` are present, `make ui-test`: a headless
browser drives the page against `hako --serve` and a fake engine: a turn, an approval, a
picker, uploads, desktop and phone widths, no JS errors.

The hosted page at hako.mithraeum.studio is this repo's `main`, built with the hako-code release
`agent.pin` names and checked by its sum, so a push to hako-code never changes it.
Each release on GitHub carries the built site, `hako-studio-site.tar.gz`: unpack it on any HTTPS
static host (the browser keeps files only in a secure context) and it runs with nothing else.

The toolchain is clang. `make toolchain` fetches wasi-sdk (~175 MB) into
`~/.hako/toolchains`; remove it with `rm -rf`. No emscripten, no npm, no
framework, and no build step for the page itself.

The wasm is built from [`hako-code`](https://github.com/mithraeums/hako-code):
a checkout beside this one wins, otherwise the release `agent.pin` names is fetched.
**That source must carry the platform seam** (`hk_http` / `hk_fs` / `hk_shell` /
`hk_time`): hako-code v0.2.3 or newer. Against anything older the wasm build
fails on a missing POSIX header.

### From the binary

The fullest of the three: real folders, a shell, local models. The UI is served
by [`hako`](https://github.com/mithraeums/hako-code) itself:

```sh
hako --serve --dir ~/code/my-project
# open http://127.0.0.1:8787
```

```
--serve        start hako studio
--port N       listen port (default 8787)
--bind ADDR    bind address (default 127.0.0.1; anything else exposes the agent)
--dir PATH     project to open
--web DIR      serve DIR/index.html instead of the built-in bundle (UI work)
--yolo         auto-approve every tool call
```

**On a phone or tablet on the same network:** run `hako --serve --lan --dir ~/code/my-project`,
open the `phone` URL it prints, and add it to your home screen.

**Add `--token`.** `--serve` has no password; anyone who can reach the port can
run tools as you. `--token` requires a secret on every request and prints a URL
carrying it once, which the browser exchanges for a cookie:

```sh
hako --serve --lan --token --dir ~/code/my-project
```

Off your own network, use `:remote on` (below). Avoid hosted tunnels and open ports: a
tunnel's servers end the TLS and can read everything, and an open port puts the agent on the
public internet.

### From anywhere: `:remote on`

Inside a terminal hako, in the folder you want to share:

```
:remote on
```

The first time, hako links this computer to your account: scan the QR code it shows with a
phone signed in to hako, or sign in on the page it opens (accounts are invite-only for now, ask
at contact@mithraeum.studio). Sign in with a passkey, GitHub, Google or an emailed code; a
device that signed in without a passkey gets your account key from one that has it (`:remote
pair` on a computer, ☰ → account → add a device in a browser). After that, sign in at
**hako.mithraeum.studio** on a phone or another computer and ☰ → **code** lists what is
running: one session per shared folder, named by folder and machine. Open one and you are in
the same chat as the terminal. Tools still ask, answered from whichever side is first;
`:auto`, `:trust` and the rest stay at the desk. `:remote off` ends it.

How it holds together:

- **The account key never leaves your devices in the clear.** It is made in the browser, wrapped
  by the passkey's PRF output, and handed to the computer once, sealed, over the link page.
- **Sessions are end to end.** `Noise_XXpsk3_25519_ChaChaPoly_BLAKE2b`, with a pre-shared key
  derived from the account key, so only a device on your account can complete the handshake.
- **The relay routes ciphertext.** It holds an account id, how you sign in (a passkey's public
  key, or a keyed hash of your email or GitHub / Google account id, never the address, name or
  a token), the wrapped account key, and your
  devices' public keys and sealed names. No chats, no content, no request logs.

The relay is in [`relay/`](relay): one C file and libcrypto, GPL-3.0 like the rest.
`make test` there runs its tests and hako's against it; `make remote-test` here runs the whole
path in Chromium and WebKit. To use your own, point hako at it with `HAKO_RELAY_URL` (and
`HAKO_STUDIO_URL` for the page) and build the page with `make site RELAY_URL=…`.

### Serving to a phone on macOS

macOS blocks inbound connections to an **unsigned** binary while leaving loopback alone, and it
does it silently: the TCP handshake completes, then the socket is dead by the first read. The
phone spins forever, nothing is logged, and every layer above looks broken. Under `--debug` the
tell is `read=-1 errno=57` (ENOTCONN), or no request at all.

`make` therefore signs the binary on macOS, and prefers a stable identity over an ad-hoc one:

```sh
# once: a self-signed code-signing identity called "hako-dev"
D=~/.hako/codesign && mkdir -p $D && chmod 700 $D && cd $D
openssl req -new -newkey rsa:2048 -nodes -keyout hako-dev.key -x509 -days 3650 \
  -out hako-dev.crt -subj "/CN=hako-dev/O=mithraeum" \
  -addext "extendedKeyUsage=codeSigning" -addext "basicConstraints=critical,CA:false"
openssl pkcs12 -export -inkey hako-dev.key -in hako-dev.crt -out hako-dev.p12 \
  -passout pass:hakodev -name hako-dev -certpbe PBE-SHA1-3DES -keypbe PBE-SHA1-3DES -macalg sha1
security import hako-dev.p12 -k ~/Library/Keychains/login.keychain-db -P hakodev -T /usr/bin/codesign
```

Then allow it through the firewall **once** (the firewall stays on; this is one entry):

```sh
H=/full/path/to/hako
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add "$H"
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --unblockapp "$H"
```

The first `make` after that raises a keychain prompt: answer **Always Allow**, not "Allow".

Why the certificate rather than the ad-hoc signature `codesign -s -` gives you: the firewall
matches a *designated requirement*. With a certificate that is `identifier + certificate leaf`,
which is stable, so the allow entry survives every rebuild. Ad-hoc signing is a bare code hash,
so every single rebuild invalidates the entry and the phone hangs again. Two flags apart, and
the difference between "set it up once" and "sudo before every test".

macOS notes:
- Signing and the Rez icon are mutually exclusive (a resource fork makes `codesign` refuse the
  binary), so the signed build carries no icon. `make SIGN=0` restores the old behavior.
- Loopback (`hako --serve` with no `--lan`) never needs any of this.

Working on the UI itself:

```sh
make dev        # run the agent with the UI served off disk: edit, reload, no rebuild
```

Or from hako-code: `./hako --serve --web ../hako-studio` serves this checkout. The binary
carries one named release of this page, which hako-code takes on its own with
`make studio TAG=v...`, so an edit here never changes that repo. `make WEB=1` there builds
it in; a plain `make` builds the agent without the UI, and `hako --serve` then answers `503`
and says what to do.

<p align="center"><sub><b>—— III ——</b></sub></p>

## Interface

| Area | What it does |
|---|---|
| **menu** | HAKO or CODE at the top with the chat/code switch; new, search, files, settings; your recent sessions; the account row at the foot. Fold it away with the button or cmd/ctrl+b; it remembers |
| **landing** | a greeting for the time of day, and the box to write in at the foot, where it stays. Code shows your code sessions to pick from |
| **composer** | type `:` or `/` for the command menu (↑↓, tab, enter; esc closes only the menu). It holds the model and the mode; lines typed mid-turn wait over it with `send now` and `×` |
| **work row** | one per turn's tool calls: `worked · N steps`, failures counted, folded until you open it |
| **session row** | open it with its whole transcript; `✎` renames it (a code session's name reaches the terminal too); `×` deletes it |
| **approval box** | what the tool is given, and for an edit the lines it changes; `allow once` · `deny` · `always`; answered boxes stay settled across a reload |
| **find** | the magnifier in the header, or ctrl/cmd+f: counts the matches in this chat, starts at the newest and steps back; copy under each reply takes it whole |
| **files** | browse folders and files; tap one to open it, **add to chat** puts it in your message; **add from device** uploads from the phone's Files/Photos into the open project |
| **settings** | theme · background · paper grain · read aloud · thinking indicator · extra folders to search for model weights · forget local settings |

Uploads land in the open project under a sanitized basename, never overwrite (collisions become
`-1`, `-2`), cap at 128 MB, stream to disk, and announce themselves in the transcript so the agent
knows the file arrived. Add the page to your home screen and it runs chromeless with its own icon.

`:login` and friends need a terminal; over `--serve` they answer "run this in the shell" rather
than parking the agent on a stdin nobody can reach.

Commands are the CLI's: `:` runs hako itself (`:trust`, `:usage`, `:sessions`, `:pull <model>`,
`:help`) and `/` drives the model (`/compact`, `/retry`, every skill as `/<skill>`). Bare `:model`, `:provider` and `:theme` open the page's own pickers; `:sessions` and
the model's own questions arrive as a choice box: tap an option and the agent carries on.

On a desktop Enter sends and Shift+Enter adds a line; on a touch device Enter is a newline and
`send` sends. While a turn is running that button becomes `stop`, or `queue` once you type
(in the browser's own chats too, with hako v0.4.11): a command (`:mode`, `:model`) still goes at
once. Under 1024px the menu is a drawer, and the UI asks the agent what it supports before offering
it, so an older `hako` simply shows fewer buttons.

<p align="center"><sub><b>—— IV ——</b></sub></p>

## Where things are kept

Running from the binary, on that machine's disk:

```
~/.hako/projects/<encoded-cwd>/sessions/   conversations (shared with the CLI)
  <id>.jsonl                               the transcript, written by hako
  <id>.title                               optional name you gave it (sidecar)
~/.hako/credentials                        provider keys and OAuth tokens
~/.hako/models/<id>/<id>.mlf2              local weights
browser localStorage                       theme, spinner, model search paths, menu folded
browser IndexedDB (hako-account)           when signed in: this device's key and your account key; in the
                                           app or on a home screen, also the chats of the last eight code
                                           sessions as you last saw them. Signing out removes all of it
```

Running in a browser, in that origin's private storage: the same paths, in a
place no file manager can open:

```
/workspace                                 your files, unless a folder is granted
/hako/.hakorc                              provider and model
/hako/.hako/credentials                    your API key, on this device only
/hako/.hako/projects/<encoded-dir>/…       sessions, exactly as above
```

**Clearing site data erases all of it.** Save anything worth keeping out of the
files list; on iOS that lands in Files. Granting a real folder (Chromium
desktop) puts your work on disk instead, while the key stays on the device and
is never written into the folder.

The server holds nothing. It keeps a 2048-event replay buffer in memory so a reload restores
the current view, and that is all: no logging, no history of its own, nothing written to disk
that `hako` did not write.

With `:remote on`, the relay holds what the account needs to work and nothing else: a random
account id, your passkey's public key or a keyed hash of your email, the passkey-wrapped account
key, device public keys and their sealed names. The computer keeps its keys in `~/.hako/remote`
and `<project>/remote` (both 0600).

What you send to a **cloud** model goes to that provider under your own key. Local models go
nowhere.

<p align="center"><sub><b>—— V ——</b></sub></p>

## Security

- **Loopback by default.** `--bind` to anything else exposes the agent: anyone who can reach
  the port can run tools as you. `--token` requires a secret on every request; without it, use
  a network you trust or a VPN.
- **`--yolo` approves everything**, including shell commands and file writes, with no prompt.
  The approval boxes exist so you don't need it.
- Requests must come from this host: the `Origin` and `Host` headers are matched exactly, so a
  look-alike name (`127.0.0.1.example`) is refused. The `--token` cookie is `SameSite=Strict`,
  and tokens come from the OS entropy source. Session ids are validated against path traversal.
- **Remote devices get less than the desk.** Over `:remote on` or `--serve --token` every tool
  asks, whatever mode the desk is in, and "always" counts once. A device that can answer each
  question can also stop them with `:mode auto`: hako says so, never saves it, and it ends with
  remote. `:auto`, `:trust`, `:mcp`, `:editor` and `:skill install` are refused, and folders stay
  inside the one hako was started in.
- `hako`'s own trust gate still applies: an untrusted directory refuses every tool until
  `:trust`.
- **In the browser these two are different by necessity.** A wasm turn cannot pause to ask, so
  the approval gate and the trust gate do not apply there. The boundary is the browser itself:
  no shell exists, and the only reachable files are this origin's storage or a folder the user
  granted through the browser's own picker.

<p align="center"><sub><b>—— VI ——</b></sub></p>

## Contributing

If you share the belief that simplicity empowers creativity, feel free to contribute.

- Forking this repo
- Submitting a Pull Request
- Bug reports and feature requests

Please ensure your code follows the existing style: C99, tabs, `snake_case` fields, no
third-party libraries, and no agent logic in JavaScript; that belongs in `hako.c`.

<p align="center"><sub><a href="LICENSE">— SEE LICENSE —</a> &nbsp;·&nbsp; GPL-3.0</sub></p>

<p align="center"><sub><em>— deus sol invictus mithras —</em></sub></p>
