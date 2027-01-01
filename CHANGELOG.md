# Changelog

All notable changes to hako studio (the browser workspace). Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
The page ships two ways: hosted at hako.mithraeum.studio (built from the hako-code release `agent.pin` names) and
embedded in `hako --serve`. The agent itself is hako-code; its changes are in that repo's CHANGELOG.

## [v0.2.9] - 2027-01-01

### added
- a file opens as what it is, with nothing asked first: code in color with its lines numbered, a table as a table, notes as a page, a sound with a play button, a video, a PDF, a drawing. On a computer it stands beside the chat, on a phone and an iPad held upright it takes the screen. Copy, save and close at the top, its source or its text a tap away at the foot
- a web page a reply made is at work when you open it (on the hosted page now, over `hako --serve` from the first hako release that carries this page): its own scripts and styles run in a frame that sees neither the page around it nor your keys, loads nothing and sends nothing
- the files a turn made stand under its reply, each to open or to save. A name in a reply opens its file, `src/frost.py:12` at that line, and a link to a file does too
- code in a reply is in color, in the language its block names
- a file that is open and written again shows what it says now
- a reply can be stopped in the browser's own chats, and in the app (with hako v0.4.11): the button says stop while one is on its way, where it showed three dots until all of it had come. What came so far stays, in whole lines, and the model knows what it had said when you go on. Nothing it asked for after that is run, and a line that waited goes out
- your devices names a computer as a computer (with hako v0.4.11). Each has a line of its own there, beside one for every folder, and it said only "unnamed", so it was easily taken off. Before one goes the page says that its folders go with it, and "remove offline" leaves it alone

### changed
- one look at every width. The computer and the iPad have what the phone got in v0.2.8: no bars, the box you write in at one place, menus as pages, settings in one piece. From 1024 wide the menu stands beside the chat, with chat, code and files at its top; under that it is the drawer a phone has. A window pulled narrow or wide no longer jumps from one look to another
- "ask about it" on a file is "add to chat"
- the names to sign in with are hako's new ones (hako v0.4.11): `openai` is the ChatGPT sign-in and `openai-api` a key, as with `anthropic` and `nous`. The lists show the name one types, with what it is beside it
- usage counts down where the provider does: a ChatGPT sign-in says what is left, 100% to nothing, as OpenAI shows it (with hako v0.4.11). The others say what is used

### fixed
- a provider that says nothing no longer holds the browser's own chats, or the app, for as long as the network does: a call ends at the limit hako has for it, six seconds for usage (with hako v0.4.11). A reply cut off on the way keeps what had come, with the reason after it. All of it was lost
- any file in a folder can be saved from the page, a PDF or a table too (on a computer with hako v0.4.11). It said that it could not read it: only pictures, sound, video and text had a way out. By touch every file goes to the share sheet, as a picture did
- a file in a folder hako was not let into yet says that, and that `:trust` lets it in (with hako v0.4.11). It said there was no look inside that kind of file
- waiting for a sign-in in the browser's own chats takes no more of the processor
- the files and the list of chats can be looked at while a reply is on its way there
- relay v0.0.4: it does not start when the file with the accounts is there and cannot be read, and says so. It took that for an empty one, and the next change would have written it over every account. It has not happened
- in the browser's own chats and in the app the models page has its list. It asked for the models and the providers at once, one answer took the other's place, and the page stood empty. Opened while a reply was on its way it took the reply for its answer, so the reply was lost
- a new chat asked for from a phone, in a chat its terminal shares, is refused at once: the page went on as if it waited for an answer. `:clear` is refused there too, since it begins a new chat with hako v0.4.11
- the note that says where hako runs, on a first visit, is read once it is shut, at its corner too. It came back every time

## [v0.2.8] - 2026-12-27

### changed
- the phone's screens are new, and none has a bar. Small boxes stand at the corners (the menu, or the way back; what you have left of a plan; find and the chat's own menu), the chat fades out under them, and the box you write in stands at one place on the screens that have one, with +, the model, the mode and send in it. Under it, chat, code and files as three icons, a line under the open one and a dot on code when a session asks you something. The desktop is as it was
- code on a phone is a list by computer: each session with its chat's name, the last thing said or the question it waits on, and whether it is working, asks you, or when it last spoke. Tap one to open it. In place of a box to write in there is one button, new session: the hako that shares a folder begins another beside its own, with a chat of its own and every tool asking (with hako v0.4.10). It ends from its own menu, with `:remote off` at the computer, or after two idle hours
- every menu on a phone is a page of its own that comes up from the foot, with its name in large letters and one box to shut it: settings (one page, no tabs), the provider, the mode, usage, all chats, adding a device, your profile
- models have a page of their own on a phone: what the provider you use offers, the ones on your machine, the ones to fetch, and a line for every other provider you are signed in to. Typing in its box finds one, or takes a name as typed. The names of providers are words now, with what each needs beside it
- usage asks the provider by itself when what it has is older than ten minutes, says when each limit starts over, and when a provider says no, says why. With a key that has no plan to ask about it says that the numbers come with the next reply
- adding a computer from a phone says what to do there, step by step, before the code to scan
- files on a phone are a page: pictures of what was made lately, the folder under them, and a box to ask about a file or have one made
- a picture you attach is shown small above what you write
- the hako in the page is v0.4.10: in the chats that run there, and in the app, it makes, moves, copies and deletes files with simple commands of its own (`mkdir`, `mv`, `cp`, `rm`), where a file could not be renamed or deleted, and it finds your skills and your past chats (`:skills`, `:sessions`)
- a first visit, and the question before a folder is opened, say what goes to the model's provider: what you write or attach, the chat so far, and the files hako opens to answer. They said your files never leave, while a model reads the ones it opens, and the first named a desktop app there is not

### fixed
- the page beside the open menu keeps its round corners with a picture or a pattern behind the chat too
- code in a reply has the page's own type at every width: it came in the browser's Courier, too large
- the greeting's mark stays with its words at every width: on an iPad held upright a longer greeting took two lines and left its mark at the far edge
- a letter or a note in a folder of your computer opens as text on the phone: only pictures did, and the rest came up empty (with hako v0.4.10)
- in the app hako sees a file that lies beside a very large folder. It asked the phone for all there is under a folder and got the first five thousand files, so one could be missing from a list and from a search, as the phone's disk had it. It asks for one folder at a time now, and is quicker
- in the browser's own chats and in the app, a folder's list asks for names and sizes only. It read every file to learn how long it was, so a folder in iCloud was fetched whole
- there, too, a file or a folder that could not be made, saved, moved or deleted says so, to you and to the model. Both were told it had worked
- the phone app's folder code (`ios/`) writes a file that is not there yet. Every path to one was taken for a place outside the folder, so nothing new was ever saved. It moves and copies too, says why it could not, and the page runs up behind the clock
- usage shows the numbers when they come, however long the provider takes. The page looked once, a moment after it asked, and what came later was not shown. And in the browser's own chats the answer of a command still at work goes to the chat: usage took it for its own
- signing in to Nous in the browser's own chats, or in the app, names the page that hands out a key. Since v0.2.2 that line held the drawing of its logo, all of it
- a question goes when its turn is over. After a stop the card asking to allow a call stood on, its buttons doing nothing, and so did the box for a key or a code. A box answered on one page stayed up on the others, and a second one could come over it when a line to a computer came back

## [v0.2.7] - 2026-12-22

### added
- the app, and the page on a home screen, keep each code session's chat on the phone. iOS ends a page it wants the memory of, and every return went through the whole chat again: 150 turns ran past for more than four seconds on a slow line. The chat is there at once now, on the line you were reading, and only what came since is fetched (with hako v0.4.9; an older one sends it all, which takes the chat's place once it is in). With no network it is there to read. The app opens in the session it was left in. Signing out removes the chats; a tab in a browser keeps none
- the page runs its own scripts and no other: each build writes their fingerprints into a content policy, so a script planted in the page any other way (a tag, a handler, a link, another site) does not run, and no frame, plugin or other site's form either
- pictures, sound and video in a reply: `![a chart](chart.png)` shows the file from the project (with hako v0.4.9), tap it to see it whole (pinch, drag, double tap), save it or share it; audio and video get a player. A picture on the web says which site it is from and loads when you tap it, never by itself, since an address can carry part of a chat away. In the browser's own chats, drawings (SVG) from the folder show too. One a turn made and its reply only names (`chart.png`) is shown under the reply; an older one it talks about is not
- read aloud takes the best voice on the device for your language, one downloaded as Premium or Enhanced before the small one it starts with, and settings says where an iPhone or a Mac keeps them
- an edit shows what it changes, as hako's terminal does: in the card asking to allow it, and under its result when it ran without asking (auto mode); removed lines in red, added ones in full ink
- the turn so far on the thinking line, as hako's own spinner has it (`thinking 12s · 2 calls · ↑~15k ↓50 · $0.008`): calls, tokens up and down, and the price, with a call on its way counted at once and marked `~`; when the turn ends its total stays as one faint line under the reply until the next turn starts. Needs hako-code v0.4.9 on the other end; an older one sends nothing and nothing shows

### changed
- the hako in the page is v0.4.9: in the chats that run there it reads and edits files (it could only write them), keeps the folder's `AGENTS.md` and what it was told to remember in mind, takes messages of any length with their quotes and line breaks, and lists all of a provider's models
- on a phone the header is the chat's name and its marks on the page's own ground. Each part had a pill, and the marks ran off the screen; what is only worth knowing at a desk (how many screens are open, how many turns, that a code session is remote) is not there, and a word shows only while it is not connected
- on a phone the model is named whole, without the maker's name a router puts before it, and with no chip around it; the button back to the newest sits in the row under the message box, where it covers none of the chat; a row of work is as tall as its words, and `code` in a line of text can be told from the text
- the files sheet: the path is words, not a row of boxes, and is not there at the top of the folder, which the title names; its buttons fit in a row and stand clear of an iPhone's home bar
- the card asking to allow a tool of an MCP server shows what the tool is given and offers "always run this tool" (with hako v0.4.9), and one for a web page says "always fetch from the web"
- the model and provider lists, and the folder the files sheet opens on, are fetched behind the page once a session says its provider and folder, so a page's first picker or files sheet draws at once instead of waiting a round trip (over the relay, a phone's wait: about 0.3 s on a 150 ms line); not for this browser's own agent, where the fetch would hold the one thread a first prompt needs
- the files sheet opens on what each folder showed last, then the fresh listing in its place if it changed; a folder tapped while another was still loading no longer gets drawn over by the earlier one
- switching to a chat seen in this page puts it back on screen at once, as it was left and on the reader's row, and hako's replay takes its place in one go when it lands; a chat not seen yet asks for its history as the switch starts, beside hako's resume, not a round trip after it (on a 150 ms line a first switch went from about 0.8 s to under half a second, a second from about 0.8 s to at once)

### fixed
- a tool's call reads `→ read_file(notes.md)`: it had hako's mark for a terminal without color in front (`→ r read_file(notes.md)`), gone once the chat was read back
- a code session opened for the first time shows its chat once all of it is in, on its last line, with one quiet line until then: it was drawn from the first line on, a screen at a time
- a session shown again while its line was down came back with only what had been said since
- the iPhone app's files sheet and its own agent see what is in the folder: a folder called Downloads read as one folder called Downloads with nothing in it (`ios/FolderServer.swift` named the folder in each path, and the page put it there again)
- the iPhone app's shell loads a page when it asks for another, not whenever the page's address differs from the one it opened: the page gives itself a new one as it goes (`ios/HakoApp.swift`)
- in the chats that run in the page itself (hako.mithraeum.studio with no computer linked, and the app's own), a message with an accent, an emoji or the curly apostrophe an iPhone types by itself never reached the model, and the page went on thinking. Every character arrives now
- a message over 4,000 characters in those chats was lost, and the page went on thinking. All of it goes now, up to 256 KB, and a longer one is answered with what to do instead
- a long reply keeps all of its text when the hako on that computer is older than v0.4.9, which sent the finished copy cut at about 4000 characters
- back in the app, the chat stays as it is and only what is new is added (with hako v0.4.9): the page was sent the whole recent chat again and drew it over. After a network change it is caught up in 2.5 s, not 4.4, since the wait for a dead line follows how fast the line answers; a message sent on a dead line goes as fast
- back in the app after leaving mid-reply, the page kept saying "thinking 12s" over a turn that was already over, then dropped the line, then showed the reply: it says it is catching up, and that line stays until the reply takes its place
- the small black square before "worked for" is left out: iOS draws it as an emoji (hako itself drops it from v0.4.9)
- on a phone the files sheet's path field was squeezed to a sliver beside its buttons: it takes a row of its own now, and the buttons fit their names on one line
- on a phone the composer's buttons, the pills under it, the header's buttons and the to-newest ring take a tap anywhere in 44 x 44 points around them (Apple's floor; they were 32 to 42), with no change to how they look
- on a phone the model chip takes a tap across 44 points too, and every other button is at least 44 tall (was 40): the folder browser's crumbs, a sheet's buttons, the menu's; a crumb for "/" or a one-letter folder is as wide as it is tall (was 23 points)
- the model and folder fields in the sheets are named for VoiceOver
- VoiceOver says what the rest of the buttons do: the × that removes a queued line or an attachment read as a multiplication sign, the folder browser's "/" and "../" as punctuation, and read aloud kept saying "read aloud" while it read (now "stop reading")
- a chat's replay that came in after the page had moved on to another chat drew its rows into that one (two quick taps)
- `tools/chaosproxy.py` delays each chunk one way, as a line does: it slept the delay per chunk in turn, so a reply in two chunks paid two trips and every timing over it read about a trip slow; `make phone-test` checks the proxy first

## [v0.2.6] - 2026-12-20

### changed
- the site builds the agent from the hako-code release `agent.pin` names, checked by its sha256, instead of hako-code's `main`. A code push (and a nightly rebuild) changed the live site with no studio change, and a studio release could not be built the same again. this release builds hako-code v0.4.8. `make pin TAG=v...` moves it; a checkout next door still wins for local builds, and says which version it is
- nothing here writes into hako-code any more: `make embed` and `make build` are gone, since hako-code takes a named release of this page on its own (`make studio TAG=v...` there), and `make check` says which release `hako --serve` carries instead of failing until the page was copied in. `make dev` still serves this checkout off disk
- the editor's theme list is taken on purpose (`make themes`): a theme hake has and this page does not is a note in `make test`, not a failure
- read aloud sits under each reply, where reading it ends. A tap reads from that reply to the end of the chat, so a turn that came in pieces is heard in one go, and a reply the turn writes while it reads is read too, until the turn ends. Tap again to stop
- with read aloud on for every reply, a new reply waits for the one being read instead of cutting it off
- code lists its sessions as rows of their own: each one says the chat open there, then its folder and computer, with its mark (asking, working, finished) at the right, and the open one has a menu to rename it. A folder's other chats are no longer listed under it: a session shares the chat its terminal has open, and tapping another only got a refusal
- on a phone, chat and code are the bottom bar's alone: the menu no longer has the same switch at its top. A wider window keeps it there
- your image behind the chat shows in its own colors under a veil of the theme's ground, light or dark, instead of grey at a fifth of its strength, and a GIF keeps moving. The picture is kept as a file in the browser's storage, not as text in its settings, so a GIF up to 24 MB fits (a bigger one is kept still, and says so), and in the iPhone app it comes from the app's own photo picker: the page's picker hands over a still JPEG of an animated GIF

### added
- a reply its tool step breaks reads as one reply: one name over it, its read aloud and copy once, at its end, reading and copying all of it. The step is a card of its own instead of a grey line like the text around it
- `tools/apart-test.sh` (in `make test`): the pinned hako.c is fetched and anything else refused, no build fetches hako-code's main or redeploys without a studio change, and an older page in hako-code or a new editor theme is not a failure
- find in this chat: the magnifier in the header (or ctrl+f, cmd+f on a Mac) turns the header into a find bar. It counts the matches, starts at the newest, and enter or the up arrow steps back to older ones, each brought into view. Matches are painted over the chat, never written into it, and rows that come in while it is open are searched too
- each chat keeps the line being read, across switching chats, a reload and the app's restart: back in it, it is on that line, not at the bottom
- in the iPhone app, read aloud goes on with the app in the background: the phone's own speech reads, handed the rest of the chat at once
- the iPhone app's menu lists every chat at once: each session open on one of your computers (remote on), with its chat, folder and computer, above the phone's own chats from every folder, in chat and in code alike, as Claude's app does. A phone chat opens on the phone, in its own folder. Studio in a browser keeps chat and code apart
- your lines are a filled bubble at the right with no label on every screen, as Claude has it: the desktop drew them as a labelled box, and the phone's bubble was faint
- copy under each reply, beside read aloud: the whole reply as it was written, markdown and all
- code's sessions say what they are: each row is the chat open there, learned from the session itself (kept for the next launch), over its folder and computer, with its mark, on the code landing and in the menu alike. A session with nothing said yet says no messages yet
- read aloud shows as a player while it reads, on Android's lock screen and notification shade: the chat's name, pause and play, the next or the last part, stop. Chrome gives those only to a page playing sound, so a silent track runs under the voice, and since Chrome there cannot pause speech, play reads that part again. The page also hands the iPhone app the chat's name for its own
- a button back to the newest, by the composer's corner, once the chat is scrolled up a way: a ringed circle that lights when more comes in below, a thumb's size on a touch screen

### fixed
- a tap on a session on the code landing only moved a check mark (where typing would go); it opens the session now. Typing there still goes to one, named in the box, and its folder pill picks another. The list could also shrink under the composer until the third session was cut in half: it is as tall as its sessions now (up to about half the screen, then it scrolls), with the room under the composer, empty on code's landing, given to it. Each row's folder sat centered under its name (the greeting's style leaked in); it sits under the name
- the page slid aside by the menu on a phone went black over a picture behind the chat; the picture stays
- files in a code session showed the computer's whole path (/ Users ... Code proj), a ../ out of the folder and a home button. It starts at the shared folder now, nothing above it, and its box only names a new folder there. The phone's own chat the same: its folder (or the browser's workspace), never / above it, and no home button that led to /workspace hako always kept a device inside the folder; the page no longer suggests otherwise
- a picture an older page kept as text in localStorage moves into the file store on start and shows as a file, as one picked now is
- on a phone the picture behind the chat is as tall as the screen, not the window, so the keyboard no longer resizes it
- a code block's copy is a small icon in its corner instead of the word on a 40 px touch button over the code
- on a phone that changed networks (out of Wi-Fi, onto cellular), the stream to the computer died without a word and the page waited for its 40 s silence mark: back in the app, what was said meanwhile took 24 s to show, and a line sent on it 45 s to be answered. Back in front, and with each line sent, the page now asks the computer for something small, and if nothing comes back within 3 s it connects again at once: 4.5 s for both on a 300 ms line
- a reload in a code session showed the greeting for a second before the chat came in. The greeting waits until the chat turns out to be empty
- in a chat a terminal shares, new (and `:session new`, `:resume`, `:sessions clear` typed in) went to the computer, which refused it, and the phone showed nothing of it. It sends nothing now and says a new chat starts at that terminal
- back from the background, the chat was wiped and drawn again from the top: it blinked and dropped the reader at the bottom. The catch-up is drawn out of sight now and swapped in on the same line
- reading aloud stopped whenever the chat was drawn again (a reconnect, switching chats, a replayed line); it goes on now, and a run that waited on one reply picks up the next
- read aloud could read numbers in another language: with no voice in yours it took the first on the list (on an iPhone, Arabic), and before the list loaded it said no language at all. It always says yours now, and uses no voice from another
- the iPhone app showed black at the top in light themes: its own ground under the status bar was a fixed near black. It takes the page's color now, remembered for the next launch, with the status bar's text to match
- a reply streamed in as raw text (`**`, `##`, code fences showing) and turned into markdown only when it was done, and the chat jumped by the difference. It is drawn as markdown while it streams, at most once a frame, so the finished reply takes its place without moving anything
- a second after a chat caught up (a reload, opening the app, a reconnect), every row blinked and moved 5 px at once: the rise each new row has was held during the replay and then started on all of them together. Rows drawn during the replay stay still
- the thinking line under a reply was removed when the turn ended, which pulled the chat down by its height. Under a reply it is hidden; it still shows while hako thinks or runs tools

## [v0.2.5] - 2026-12-06

### added
- a line said after half an hour or more of quiet has the time above it, as chat apps do; a chat opened later keeps its times
- view all lists every folder's chats, the folder you are in first, in this browser, the app and on a computer (hako v0.4.7); a tap on one opens it in its folder

### changed
- chat lists this browser's chats only; the code sessions are under code
- what you send shows the moment you send it, faint until hako has it; in a code session it waited a round trip to the computer
- the model and provider pickers open at once on the list they showed last, and refresh in place
- going back to a session shows its chat as you left it at once, while it catches up out of sight
- a page that opens on its own chat connects the code session you used last in the background, so a tap on it shows its chat in a fraction of a second (it took about a second and a half over a phone's connection)
- a provider switch is done the moment hako says so, not at the next check
- back in front after the phone slept, a connection that died without a word reconnects at once, not 40 seconds later

### fixed
- this browser's own chat (and the app's): new chat went on in the old chat. The page only forgot which chat was open, and hako, started fresh for the next line, picked its folder's last chat back up, so the model was sent the old conversation with the new line and the list never grew a second chat. A new chat and a chat opened from the list are now hako's own `:session new` and `:resume`, so the next line, and a reload, go where you are
- a reload or a folder opened came up empty while hako went on in that folder's last chat, in this browser, the app, on a computer and in a code session; that chat is shown now (on a computer and in code sessions with hako v0.4.7)
- a chat opened from the list while a reply was still coming went blank when that reply ended; it stays now
- on a computer and in code sessions, a reconnect after opening a chat from the list (a phone back from sleep) showed only what came after; with hako v0.4.7 the chat is drawn whole, and a chat opened from the list no longer shows a `:resume` line
- a folder named hako, opened in the app or a browser, would have taken in the agent's own home (its key and its chats); it is mounted beside it now
- code sessions: a message sent as the phone's network dropped could be lost without a trace, its line and its "send failed" both gone when the chat redrew. A request the connection lost is asked again once it is back, and hako (v0.4.7) runs it once, so nothing goes in twice either. Checked with the connection cut every one to four seconds on both sides: every message arrived, once
- code sessions: an upload that did not reach the relay was dropped, and the computer then ignored everything this page sent until the next reconnect; it goes again now
- code sessions: on a network that kept dropping, reconnecting waited up to 15 seconds between tries, a minute and more after the computer was back; at most 4 seconds now, and at once when the computer says it is back or the phone's network returns
- linking an app or a computer that was not listening right then (an app in the background) said linked while the key went nowhere; the page now says it is waiting and keeps sending for a few minutes, so the app gets it when it comes back
- scrolled up once (to read a reply as it came), the chat stopped following for good, and every turn after it was a scroll down by hand. Sending from the page takes you to the bottom and follows again; a turn asked elsewhere (the desk, in a code session) still leaves you where you are
- a chat opened from the list read as another app, its steps as plain arrows and an "end of saved history" line, and every reply wore the provider on now; it is drawn the way it ran, steps that fold and open included, and each reply wears the logo and name of the provider and model that wrote it
- switching providers in this browser's own chat swapped the theme for hako's default

## [v0.2.4] - 2026-12-03

### changed
- the page's wasm is built the same way everywhere (binaryen pinned, `make toolchain` fetches it): 315 KB, 137 KB over the wire; the hosted page had shipped a larger one (368 KB) than the one tested
- `hako --serve` carries the page gzipped (`tools/embed.sh`) and sends it as it is

### fixed
- a code session whose computer's link to the relay dropped and came back went quiet, and a turn running then never ended on the page; the computer says so once it is back, and the page connects again and picks up the stream, the turn's end included
- a code session on a Windows computer was listed by its whole path (`C:\…\proj`); by its folder now, like the rest
- read aloud on an iPhone sat silent after a tap, until stop and play again; it speaks at the first tap now (iOS starts speech only from inside the tap, and the page waited for its voice list first)
- a reply still streaming in was labeled hako, then took its hako's name once finished; it wears that name from the first word

### security
- relay (v0.0.3): one account could add passkeys without end and fill the table every account shares, so nobody else could make one; an account stops at 16 now
- relay (v0.0.3): the sign-in limit per address counted each IPv6 address on its own, and one IPv6 connection holds a whole /64 of them; a /64 counts as one address now

## [v0.2.3] - 2026-11-30

### changed
- a phone feels like an app: the menu button, the chat's title and the status float over the chat as pills, and the chat scrolls under them; the bar along the bottom is a pill off the edges with the open tab filled in
- the composer on a phone is a raised, filled block with no outline; + and the model are chips, send a bigger circle
- the menu on a phone pushes the page aside, the page a card with a rounded edge, instead of covering it; rows are taller, a chat waiting for you or finished since you looked wears a dot, and new is one big button at the foot
- a chat on a phone reads like a messenger: messages and replies in the device's own sans (nothing fetched, no font files), code, tool output and notices stay monospace; your lines are bubbles, without the "you" label
- the bar along the bottom on a phone is slimmer, its shadow lighter

### fixed
- iOS 26: the bar along the bottom and the pills stayed up over the keyboard (Safari now shrinks the window along with the keyboard, so it never looked open)
- a phone: the composer jumped to the top of the screen for a moment as the keyboard opened (iOS moves the page late, after its last word to the page); for a moment after a tap on a field the page follows it frame by frame
- a phone: the pills over the chat were of different heights and the chat showed between them; one height, solid behind them, a short fade below

## [v0.2.2] - 2026-11-24

### added
- who is talking, at a glance: each reply wears its provider's logo (Anthropic, OpenAI, Gemini, Nous, OpenRouter, Copilot, DeepSeek, Mistral, xAI, Groq and the rest, hako's own for a local model), so Claude through Nous shows Nous. drawn in the theme's color, in the page, nothing fetched; a provider it does not know keeps the initial
- a usage ring in the header, Claude's way: the fullest limit your provider reports, the week when it is nearly gone and the 5 hours otherwise, in the warning color past 80%. a tap lists every window with its bar and when it resets, and asks again; a prepaid key shows its balance instead. on by default, a switch in settings (hako). needs hako with `limits` (v0.4.4); the hosted page shows it where the provider lets a browser read its headers
- a bar along the bottom on a phone, where a thumb goes: chat and code (signed in), recents, files and you; on a computer's own page new takes the place of chat and code. it steps aside while the keyboard is up, and the menu still has everything
- settings in three tabs (look, hako, your data) at one height: themes are a grid of small previews in their own colors (four across on a phone), light or dark, a background and the thinking indicator are one line of choices each, paper grain and reading aloud are switches. the look tab fits a phone screen without a scroll

- a tighter composer on a phone: the box is lifted off the chat, + and the model sit in it (a tap picks another), send is a round arrow (a square to stop); the folder, hakos and mode stay under it

### fixed
- the menu on a phone let the page show through it (the see-through panel meant for backgrounds); it is solid as a drawer

## [v0.2.1] - 2026-11-19

### added
- while a turn runs you can still type: a message waits above the field and goes when the turn ends (several go as one), `send now` puts it into the running turn (hako reads it after the tools it is running; an older hako stops the turn and sends it), `×` drops it. a command (`:mode auto`) goes at once
- a turn's tool calls fold into one row, "worked 42s · 6 steps · 1 failed", that opens to show each, so the reply reads as the main thing; an approval, once answered, folds into it too; code blocks have a copy button
- who is on the chat: each hako in the header (its initial, ringed or filled, a pulse while it works) and how many pages are open; a reply is marked with the hako that gave it, and a line asked at another hako's pane shows as theirs
- a `:say` line (between the people on the chat, no model answers it) shows as one, with who said it
- backgrounds in settings, drawn from the theme's own inks: rays, stars (a mithraeum's painted ceiling), dusk, or your own image, toned to the theme; a faint paper grain under everything (on by default, can be turned off)
- motion: rows rise in, the streaming reply has a caret, a chat switch fades in, menus ease open; none of it on a replay or with reduced motion on
- a serif for what reads as a title (a reply's headings, the chat's name, menus), and a rule in a reply is a mark between two hairlines

### fixed
- switching to auto from the mode pill mid-turn took effect only after the turn, so every approval still had to be answered; it takes at once now, the waiting one included (hako-code)
- a long chat follows each reply to its end again: once it was taller than the screen, a reply landed below the fold and the chat stopped following, so on a phone you kept scrolling down by hand. scrolled up to read, it leaves you there
- a reconnect (the phone waking, a network blip) rebuilt the chat at its top; it opens at its end now

## [v0.2.0] - 2026-11-11

### added
- a code session with several hakos on it (each with its own model) says so: a pill lists them, and `@` in the composer completes only the live ones; a line for one is answered there and shows here
- switching sessions no longer reloads the page: a code session, another one or chat opens in place, and the one left stays connected, so coming back is instant and its transcript is there
- each code session open in a window keeps its own end-to-end session (a hako.wasm slot, up to 8), and the menu marks one out of sight that is asking you something, working, or finished since you looked
- the session's mode pill offers auto from a linked device too; set that way it ends when remote turns off
- account, your devices: everything bound to the account, with remove, and remove offline for the lot; a deleted home-screen app or cleared site data has no way to sign itself out
- images in the browser's own agent: paste, drop or pick a picture and the model sees it with your message, as it already did under `hako --serve`. The page hands the bytes to the agent in hako.wasm, which attaches them the way it does everywhere else

### changed
- the menu: an open folder holds its chats, indented under it, and only the open chat is highlighted, as one even bubble with its ⋯ inside
- the home-screen icon is full-bleed, one flat light mark on black, so a tinted home screen keeps it legible
- on a touch screen nothing reacts to where a finger was: hover styling is for mouse and trackpad only, and a tap dims what it pressed

### fixed
- a home-screen app on iOS 26: sheets' buttons and the composer were out of sight, the page was sized to the screen while iOS paints less; the header clears the blur under the status bar
- a home-screen app on iOS 26 stopped a status bar short of the screen, which showed as a band under the menu: the root height is 100vh there, and the page never runs past where a fixed layer reaches
- two windows of one browser no longer knock each other offline, reconnecting for good: one device key per browser, and each window opens its own stream on the relay, named by a tag
- code lists live sessions only, one per `:remote on`: two hakos in one folder show as two, and the folder's past chats stay off a linked device
- relay: a device holds up to 8 streams, each with a tag, and a frame goes to `<id>/<tag>` or to all of a device's streams; `/v1/devices` lists each device's open tags, in memory only
- relay: a device keeps its newest 8 sign-in tokens, so a window signing in no longer ends another's
- a full account no longer says "this browser is signed in to another account": the relay answers 507 and the page says the account is full
- on a phone the keyboard no longer covers a sheet's field (the profile name, sign-in, pairing): sheets sit in the visible part of the screen, like the composer
- tapping the chat that is already open just shows it: it resumed it again, and a remote session's desktop printed "resumed" for every tap
- the browser's store keeps a binary file as its bytes: it read every file as text, which would have mangled any image it held

## [v0.1.1] - 2026-11-04

### added
- every tag publishes a GitHub release: that version's notes from this changelog and the built site (`hako-studio-site.tar.gz` with its sha256), ready for any static host
- pinned chats above recents; each chat's ⋯ menu pins, renames, archives or deletes it
- recents shows the newest 12; "view all" opens every chat with search and an archived tab
- hako keeps the pins and the archive beside each chat, so every device on that computer sees the same list; the browser's own chats keep theirs the same way, in the browser (an older hako without `mark` gets this browser's own)
- a code from `:remote` (or `:remote pair`) opens that session: a browser that already holds your account key goes straight in, one without it pairs first
- you, at the foot of the menu: a name and a picture (cut to a small square, kept in this browser, never uploaded); a tap opens profile, settings and, in the browser build, the account

### changed
- link and pair codes are shorter (base64url and a 128-bit secret), so their QR codes are smaller; add a device makes the short one too, and an older hako's hex codes still work
- the default theme is mithraeum: the site's paper by day, night in the dark; terminal is the plain black and white; both have light, dark or auto (follows the device) in settings; the other themes are unchanged
- settings moved from the menu's rows into the user menu

## [v0.1.0] - 2026-10-29

### added
- ↑ and ↓ in the composer walk what you sent (from the first or last line, so a long draft still moves), and a resumed chat's lines are in it too
- replies render their markdown: headings, lists and task boxes, `code`, code blocks, quotes, tables, links. built as page elements, never as HTML, so nothing a model writes can run in the page
- a new menu: the wordmark at the top (HAKO in chat, CODE in code), two small icons to switch chat and code, then new, search, files and settings, then recents, then your account. search filters the sessions as you type
- the menu folds away entirely and a button in the header brings it back; ctrl+b (cmd+b on a Mac) does both. this browser remembers which. folded, the header shows the wordmark. on a phone it stays a drawer
- an empty chat is a landing: a greeting for the time of day (dawn, morning, afternoon, evening, late night, a few of each), the composer centered under it, and the working folder's newest files as cards. a tap on a card adds the file to your message. the first message slides the composer down to the foot (not with reduced motion)
- code, before a session is open, is a landing too: pick a folder on one of your computers, add a device, and type what to do. sending opens that session and the message goes with it
- under the composer: the folder, the model and the mode (ask, plan, auto), each opening its picker. auto stays at the computer itself
- a command menu over the composer when a line starts with `:` or `/`, from the commands hako sends (`:` runs hako, `/` drives the model, each with its category). arrows move, tab completes, enter runs, esc closes only the menu. a hako that sends no list gets the old behavior
- read aloud: a small speaker on each reply, a second tap stops it. in settings (or `voice=1` in your `.hakorc`) every reply is read. only this device's own voices, so nothing is sent anywhere; code blocks are skipped and a new message stops it
- the header says, quietly, when the session is shared (`:remote on`) and when a newer hako is out
- a session's name from hako shows in the header and the list. ✎ on the open session of a code session names it through hako (`:name`), so the terminal and every page agree; the command and its answer stay out of the chat
- the rc's theme reaches the page (hako sends it), a custom `theme.<name>.<slot>` one too
- the files sheet adds a tapped file to your message; in a code session it stays inside that folder

### changed
- washi and mithraeum print in one ink: sumi on washi, and bone on near-black for mithraeum. no blue, no red. the icon, `favicon.ico` and the share tile follow
- the default theme is `terminal`: a plain neutral page that follows your system's light or dark, with none of our inks. the 19 others are all still in settings, and a theme picked before stays picked
- the composer is one rounded box with + and send inside, centered with the chat at a readable width; your messages sit in a soft block on the right
- the chat tab no longer has the CODE block with add a device on top. code sessions are listed in recents (▣) above this browser's chats (○); add a device lives in the code landing and the account sheet
- reload this folder moved into settings

### fixed
- on a phone, a long session title ran under the HAKO/CODE wordmark in the header; the mark keeps its width now (pinned in `make ui-test`)
- hako.mithraeum.studio kept showing the old icon. the server sent the ス, but browsers keep an icon by its address and the new one had kept the old address plus `?v=2`. the build now names it by its checksum, the manifest points at that name, and `favicon.ico` and `apple-touch-icon.png` answer at the root. an icon already on a home screen stays until it is added again
- a chat with no message in it ("(empty)") was still listed when it was the open one
- on an iPhone, a swipe with the keyboard open could scroll the page itself, leaving the bar at the top and a keyboard's height of blank under it. the page no longer scrolls under the keyboard, a swipe outside the chat cannot move it, and it re-pans whenever the visible area moves
- files in the browser had no modified time, so "newest" meant nothing; they keep one now

## [v0.0.9] - 2026-10-28

### added
- **images**: paste a screenshot, drop a file or pick a photo with +, and it waits on the tray as a ▣ chip. send, and the model sees it with your message as `[image #1]`. a phone photo is shrunk to 1568 px on the device first, so a code session sends hundreds of KB through the relay, not 10 MB. needs a hako with the `image` capability; the browser's own agent cannot take images yet and says so
- a message can be only an image, no words needed

### fixed
- a code session whose connection dropped (a network change, a phone back from sleep) stopped with "the connection dropped" and a reconnect button that reloaded the page. it now reconnects by itself, says "reconnecting" in the status line while it tries, and the transcript comes back with it. only a key problem still stops with a dialog
- a phone back from sleep could sit on a connection that had died without a word, looking connected but hearing nothing until the next message went out. more than 40 seconds of silence (the relay writes every 25) now counts as dropped
- opening a code session (a reload, a phone coming back) took about ten trips to the relay one after another; it takes five now, about half the wait at a phone's usual 100 ms round trip (measured: 1.0 s → 0.56 s). a reload keeps this tab's sign-in instead of signing in again, the page no longer waits a fixed 150 ms before the handshake, requests made in the same moment go up together, and the same list asked for from several places at once is fetched once
- a reconnect holding a token the relay had replaced (this device signed in again somewhere) kept failing for up to ten minutes; the 401 now drops it and signs in again
- on an iPhone, opening the keyboard threw the input bar up to the top of the screen with blank space under it. iOS slides the visible part of the page down to show the field, and the page shrank to fit the keyboard but stayed at the top. it now follows the slide, so the bar sits right on the keyboard

## [v0.0.8] - 2026-10-27

### added
- a `:remote pair` code opens this page as "add this device": sign in (an emailed code is fine) and the browser gets your account key from that computer, so code sessions open here too. a signed-in browser without the key now says how to get it
- sign in with GitHub, once the relay is set up for it (`relay/deploy/deploy.sh github`). the relay keeps a keyed hash of your GitHub account id, never the id, your name or a token, and asks for no GitHub permissions. like an emailed code it does not carry your account key: use it mid `:remote pair`, or sign in with a passkey once
- sign in with Google, the same way (`relay/deploy/deploy.sh google`). it asks Google for `openid` only, so the relay sees nothing but the account's id, and keeps only a keyed hash of that
- relay: `POST /v1/github/start`, `/v1/github/verify` and the same two under `/v1/google/`; health says `github` and `google` when they are on. the client secrets and the tokens go to curl on stdin, never its arguments
- an account row at the foot of the menu: "sign in", or who is signed in (GitHub, Google, a passkey or email, with that mark) and the first characters of the account id. it opens the account sheet: your code sessions, add a device, switch account, sign out
- sign out drops this browser from the account on the relay as well as forgetting its keys here. switch account signs out, then asks GitHub which of its accounts (Google always asks)
- add a device, on a browser that holds your account key: a QR code and a link. open it on a phone or another browser, sign in, and this browser hands it the key, sealed under a secret only the code carries, the way `:remote pair` does on a computer. one use, while the sheet stays open
- a new account by GitHub, Google or email that stops at "invite needed" finishes with the invite: type it and continue, no second trip to GitHub or Google, no new code
- a browser that holds the account key lists itself on the relay with a name sealed under it ("browser:iPhone · Safari"), like a computer does. when no device and no passkey holds the key, nothing is sealed under it, so a browser signing in makes a new one instead of waiting for a pairing that cannot come
- relay: `POST /v1/invite` (finishes a sign-in held for ten minutes after "invite needed", five tries), `GET /v1/account` (the account id and how many passkeys hold its key), `-l` sets the sign-ins per IP per minute (30)

### changed
- the sign-in sheet: one wide button per way in, Google and GitHub with their own marks, a key for a passkey, an envelope for email; what an account keeps sits under the buttons instead of above them
- fixed: coming back from GitHub or Google could fail with a 401. the page signed in twice at once, the relay keeps one token per device, and the page kept the one it replaced. sign-ins at once now share one
- fixed: the "this runs in your browser" notice opened over the sign-in sheet on an invite link, a `#signin` link or a return from GitHub or Google. it waits for the next visit there
- fixed: coming back from GitHub or Google after an invite or `#signin` link opened two sign-in sheets, one over the other
- a browser without the account key says your code sessions are sealed with it and how to get it, instead of a red warning and "none open"; a passkey that is missing or cancelled says so instead of the browser's own error text
- the sign-in sheet links the privacy page (mithraeum.studio/privacy), under what an account keeps
- a link page (`:remote on`, now also a QR code in the terminal) opened on a browser without the account key says how to get it (add a device on one that has it, or a passkey), not just "sign in with your passkey"
- relay: `make fuzz` sends mutated requests through the relay's request handler under ASan and UBSan, signed in with a passkey challenge and an email code open so they reach past the first check, plus the store loader and the passkey parsers. 200,000 inputs clean; two planted overflows are caught
- `.gitignore` keeps a relay data dir (`relay-data/`: the hashing key, the store, sign-in secrets) out of the repo
- relay: the email, GitHub and Google sign-ins share one account step, and the relay's sockets and pipes stay out of the processes it starts

### fixed
- the browser tab and home-screen icon could stay the old art: browsers cache an icon by its address, and the new one kept the old address. it has a new one now

## [v0.0.7] - 2026-10-25

### changed
- signed in, chat lists your code sessions above this browser's chats; code lists code sessions only (inside a session, that folder's chats too)
- each row says what it is: ▣ a code session, ○ a chat in this browser

### fixed
- with no provider picked, a prompt in the browser asked to "paste your none API key". it says to pick a provider first now
- Nous Portal is in the key list, with a link to get one
- `tools/remote-test.py` checks that a dead upload reconnects, and only looks at its own hako's curls for an inherited socket

## [v0.0.6] - 2026-10-23

### fixed
- a home-screen app on iOS still left a strip under the composer: there `innerHeight` is a status bar short too, so it sizes to the screen

## [v0.0.5] - 2026-10-23

### changed
- **☰ → code lists your code sessions right in the menu**, with **+ add a device** (how to share a folder with `:remote on`), instead of a popup on every tap. signed out, the menu still offers chat · code: a home-screen app starts with nothing stored and had no way in
- **signing in says what the beta is.** code sessions are a closed beta; the sheet says what an account keeps (a random id, your passkey's public key, your account key locked by it, your devices' public keys and sealed names) and what it never does (chats, files, prompts, provider keys). without an account, chat runs in this browser and keeps its history there. **request access** opens your mail app to contact@mithraeum.studio; nothing is kept. email codes show only when the relay can send them
- **themes preview as you tap them**; closing settings keeps the last one and says so in the status line, never in the chat (it used to post `:theme` per tap, each one a chat line)

### fixed
- a home-screen app on iOS sized the page a status bar short (a strip under the composer), and the closed menu's shadow showed down the left edge
- the page signs in to the relay once per ten minutes instead of on every tap (sign-ins are rate limited)

## [v0.0.4] - 2026-10-22

### added
- **code** (invite beta): sign in with a passkey (face id, a fingerprint) or an emailed code, and ☰ → code lists the code sessions running on your computers, one per shared folder, by folder and machine. open one and the page becomes that session: the same chat as the terminal, every byte sealed by `hako.wasm` before it leaves the tab. ☰ → chat goes back to this browser's own agent; code goes back to the last session. the passkey unlocks your account key on a new device; the relay never sees it. nothing about accounts shows until you are signed in
- `relay/`: the relay itself (C, libcrypto), with `make test`; `make remote-test` runs the whole thing in a real browser

### changed
- `:login` opens the sign-in menu and `:login api` the API-key one, the same rows the terminal shows; bare `:models` and `:providers` open the pickers too. on the hosted page sign-in says it needs `hako --serve`
- the status line follows hako's `state` event; the old "scrape the printed list" picker is gone
- on a remote device (`hako --serve --token`, e.g. over tailscale) the folder browser starts in the project and the system picker is hidden: hako keeps a phone inside the folder it was started in
- the model's reply appears as it is written (hako's `delta` events) and is replaced by the finished message

### fixed
- safari opened the session only after its first keepalive (up to 25 s): what you typed sat there "thinking" and stop did nothing. the relay starts every stream with a few bytes
- a reload mid-turn keeps the turn: stop is offered, the input waits

## [v0.0.3] - 2026-10-15

### changed: the new look (2026-10-12)
- `washi` is the default theme; `mithraeum` is the same inks on a dark ground. 19 themes
- the page is printed in two inks, ultramarine and vermilion on washi; the header carries the コ mark and the home-screen icon is the block katakana ス

### fixed
- **every command failed in a long session** with "Underlying ArrayBuffer has been detached". reading a file took a view of wasm memory and then allocated, and an allocation can grow memory, which detaches the view; each command resumes its session first, so a big enough session broke all of them. pinned by `tools/glue-test.js` (in `make check`)
- **settings showed two themes selected** on a touch screen: the last row tapped keeps `:hover`, and hover was styled exactly like the selection. hover is lighter now, and only on devices that hover
- **safari private windows failed with "The operation failed for an unknown transient reason".** webkit gives a private window no on-device storage; the page now says that, and to open a normal window
- **every past session was dated Dec 31** (browser storage keeps no file times); the date now comes from the session id. sessions with no prompt in them are no longer listed, so a page load does not add an "(empty)" row
- the hosted build's settings no longer offer "where to look for model weights": the browser has no engine and no disk to search. `hako --serve` keeps it
- with no provider chosen, the key notice said the key is "sent only to none"; it now says to pick a provider first
- **a failed tool looked like a success, and in the new look a success looked like a failure.** a tool result starting `error:` now shows in the error color, and tool lines in `washi` and `mithraeum` take the theme's string color instead of vermilion
- **pickers froze the page.** `:model`, `:provider`, `:sessions`, `:theme` and the model's own `ask_user` arrive as `choice_request`; the page had no handler, so the agent waited forever. they render as a choice box now, answered by index, and settle when the turn ends
- **the hosted build was stuck on august's agent.** `hako.c` had stopped compiling for wasm (fixed in hako-code, which now runs `make wasm-check`), so the nightly deploy would have failed as soon as hako-code v0.2.4 reached `main`

### changed
- **all 19 themes**, the same list and names as hake and hako, generated from hake.c (was 4)
- `make serve` sends nothing cacheable (it used python's plain server, which let a stale worker outlive a fresh page); the unused `tools/run-node.mjs` is gone; `session-test.js` loads the wasm the same way
- **the browser bundle is 59% smaller**: 489 KB → 201 KB (gzip 152 → 86 KB), built `-Os` with debug names stripped. every phone that opens the page downloads it

### added
- a share-preview tile (`og.png`) and description, so a link to hako.mithraeum.studio unfurls with a card
- a banner, like the rest of the suite's READMEs
- `make ui-test`; a headless browser drives the page against `hako --serve` and the fake engine: a turn, an approval, the tool's output, the folder picker, two uploads of one name, desktop and phone widths, no JS errors
- `make test`; `check`, plus `ui-test` when playwright and a built hako-code are present
- choice and approval boxes show their verdict with a little space after the question

## [v0.0.2]

The first public release of the page: chat, tool-approval boxes, folder browser, per-folder
sessions, model picker, themes, uploads, add-to-home-screen. Shipped with hako-code v0.2.3,
which carries the details.
