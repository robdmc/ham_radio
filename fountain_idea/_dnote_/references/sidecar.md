# Sidecar: design record, the working flow, and notes for making it a skill

Written 2026-12-29, the day it was built and first used. `sidecar/CONTRACT.md` is the reference for the page contract, the record format and the commands; this document holds what that file does not: why it is built this way, how a session actually goes, what was checked, and what moving it into a Claude skill would take.

**Later the same day** the sidecar became the `dexplain` skill (`.claude/skills/dexplain/`), with its records in `_dexplain_/` and each page tied by an id line. See entry 2026-12-29.81304660. What follows describes the sidecar as first built; its reasons still hold, its file locations do not.

## What it is for

Rob makes explanatory HTML pages with an agent. He wanted to point at something in a page and type, instead of describing in the terminal where the thing is. Two uses:

- **Ask for a change** to the page ("this needs a play button", "label these").
- **Ask about the topic** the page explains ("is differing by one bit good or bad?").

The agent later reads each comment together with exactly what Rob was looking at, answers or edits the page, and marks the comment. It has to work on any HTML page, and work better on a page that cooperates.

## The pieces

| Piece | Where | What it does |
|---|---|---|
| Server and command line | `sidecar/sidecar.py` | Serves a folder on 127.0.0.1, adds the comment layer to every HTML page it serves, stores comments; also lists, shows, replays, replies and marks from the command line |
| Comment layer | `sidecar/client.js` | Right-click box, the panel of comments, the marker, reload at the same view |
| Contract | `sidecar/CONTRACT.md` | What a page may offer, what is stored, the commands |
| Store | `.comments/` beside each page | `log.jsonl` (events), `versions/` (page copies), `replays/` (pictures) |
| Proving page | `explain/modulation/index.html` | A full level-2 page: `window.pageContext` near the end of its script |

Python standard library only, run through `uv`. Only `replay` needs more: it gets Playwright by itself and needs Chrome installed.

## How a session goes

**Rob, in the browser**

1. The server is running (`uv run sidecar/sidecar.py serve`, default port 8778). He opens `http://127.0.0.1:8778/path/to/page.html`.
2. Right-click anywhere opens a box at the pointer. He picks question, change or note, types, and saves with Cmd+Enter. Shift+right-click still gives the browser's menu.
3. The corner button opens a panel of this page's comments, in page order. Clicking one puts the page back in that view and marks the spot.
4. He tells the agent in the terminal to read the comments.
5. After the agent has acted, the page reloads by itself at the same view; replies and statuses show in the panel. He resolves each one there, or replies to reopen it.

**The agent, in the terminal** (as done on the first three comments)

1. `list` the open comments.
2. `show` each: the words, the step, every control's value, what was under the pointer.
3. `replay` each and look at the picture before deciding anything. The picture has the click marked.
4. Decide per comment:
   - a question about the topic: answer it;
   - a clear, small change: make it;
   - an unclear or large change: ask Rob in the session first.
5. Find the place to edit by searching the page source for the region name the comment carries.
6. Make all the edits to a page in one write, so the open page reloads once.
7. Check the edited page in a headless browser: no errors, the new thing works, the page still fits its window on every step.
8. `reply` in the thread in Rob's terms (what changed, where) and set `changed`, `answered` or `declined`.
9. Report in the session: a table of comment, action, status; the answers in full; any decision he may want different.
10. Leave `resolved` to Rob.

## Why it is built this way

| Choice | Why | Turned down |
|---|---|---|
| The server serves the page and adds the comment layer | Any page works unchanged; the server knows the file's path and exact version; opened from disk the page is untouched | The page loading a helper itself: every page would need editing, and a page opened from disk cannot reliably call a local server |
| One append-only `log.jsonl` beside the page | Readable and writable with ordinary tools when no server runs; the file is also the history; it travels with the page | A database: nothing here needs one |
| A status is the latest status line, never an edit | No row is ever rewritten, so two writers cannot damage each other; one writer function, append mode, file lock | Editing a comment's row in place |
| A copy of the page is kept per version commented on | With the saved state, the exact view can be drawn again later even after the page has changed | Storing screenshots: larger, and a picture cannot be asked what was under the pointer |
| Three levels of page contract | Level 0 costs a page nothing; a canvas page needs levels 1 and 2 or a click on it means nothing | Requiring every page to cooperate |
| The page's whole state is one saveable object, randomness seeded from it | The same state must give the same picture, or replay and "go back to that view" lie | Saving only the step number |
| Region names can be found by searching the source | The agent goes from "heat" to the drawing function without guessing | Free-text descriptions only |
| Listens on this machine only; a fresh token per run on every write; own-origin and host checks | Any website open in the browser could otherwise post fake comments that an agent would read as requests | Trusting localhost |
| Injected parts live in a shadow root, fixed in place | They cannot move the page's layout or pick up its styles | Plain elements added to the body |
| Comments and replies are plain text | Nothing typed can become markup in the page | Markdown or HTML |
| The store ignores itself in git | This repository is public | Committing comments by default |
| The panel lists comments in the page's order, then oldest first | Rob read newest-first as scrambled; page order matches how comments are made | Newest first (the first version) |

Smaller choices the builder made, kept so far:

- Clicking a comment restores the view held still (`setState(state, { hold: true })`); a reload after an edit carries on playing.
- A reply from Rob to a comment that is not open reopens it, so it returns to the agent's list.
- The command line refuses `resolved` unless `--by user` is given.
- A right-click no longer reaches the page (on the walkthrough's first step it used to move the dial hand).
- The page does not reload over a half-written comment or reply.
- The panel moves to the left when it would cover the marker.
- Replay blocks anything not on this machine and says what it left out.

## What the proving page needed

The walkthrough draws everything on one canvas, so without help a click says only "canvas".

- One added block of about 50 lines, nothing else changed: a table (`PROBE`) of what each panel shows at a point, and `window.pageContext` with `id`, `getState`, `setState`, `describe`.
- Its state was already one object (`S`) and its noise was already seeded from that state, so nothing had to be reworked. A page built with hidden variables would need that work first.
- `describe` names the step, the nearest panel and the values there, for example "step 21, Passes: beliefs heat map, pass 3, symbol 17, phase 011, odds 0%", and gives the step number as `order`.
- Upkeep: `PROBE` repeats some layout offsets from the drawing functions. If a panel's axes move, its entry must move too.

## What was checked, and what was not

Checked in headless Chrome on 2026-12-29, by the builder and partly again by the session's agent:

- A plain page: comment logged, the saved copy identical to the page, the panel lists it, clicking it restores the scroll.
- The walkthrough: a right-click on step 21 recorded the full state and a correct description; `describe` answered cleanly on a grid of points over all 23 steps.
- Going back to a view from a fresh page, at the same and a different window size: same view, marker on the same thing (state differed only in `paused` and rounding near 1e-14).
- Replay pictures show the right step, controls and marker.
- `list`, `show`, `reply`, `status`, `replay` work with the server stopped; replies and statuses then show in the panel.
- Refused: writes with no token, a foreign or missing Origin, a wrong Host, `../` paths plain or encoded, hidden files, links leading outside the root.
- The walkthrough opened from disk has no errors; all 23 steps fit 1366x768.
- In real use by Rob in Chrome: three comments made, read, acted on, replied to, resolved.

Not checked: Safari, Firefox.

One loose end: in one of four live-reload test runs the restored state did not match exactly and the differing value was not recorded. The page returned to the right step every time.

## Known gaps and limits

- No editing or deleting of a comment; a correction is a reply.
- Only the page's own HTML file is copied per version. A page that loads other scripts or styles is replayed with those files as they are now.
- Only a change to the page's HTML file causes a reload.
- No comments inside an iframe; a page whose security policy blocks scripts will not get the comment layer.
- Keys typed in the comment box are hidden from the page, except from a listener the page put on `window` in capture mode.
- A comment recorded before a page offered `order` has none, and sorts by time.
- Nothing tells the agent a new comment has arrived; Rob says so in the session.

## First real use, 2026-12-29

Three comments on the walkthrough, about twenty minutes after the tool was built:

| Comment | Kind | What the agent did | Status |
|---|---|---|---|
| Step 1: after moving the phase the animation never runs again | change | Added Play/Pause to step 1; Play lets go of a dragged hand, which swings back smoothly | changed, then resolved |
| Step 2: is differing by one bit good, bad or neutral? | question | Answered in the thread and in the session, citing a logged finding | answered, then resolved |
| Step 3: A, B, C aren't clear | change | Named them in the caption; labelled both graphs in the button colours | changed, then resolved |

What it taught:

- The flow works as intended; Rob's verdict was that it worked great.
- The replay picture was worth looking at each time: it showed at once what the comment was about.
- The panel's order mattered more than expected (see the table above).
- Rob's questions afterwards were about storage: is it plain text, is everything in the log, is a row ever changed. A skill should say these three things up front.

## Turning it into a skill

Nothing in the tool depends on this project. The walkthrough's hooks stay with the walkthrough.

**What would move where**

| Now | In a skill |
|---|---|
| `sidecar/sidecar.py`, `sidecar/client.js` | `scripts/` (they must stay side by side: the server finds `client.js` next to itself) |
| `sidecar/CONTRACT.md` | `references/contract.md` |
| "How a session goes: the agent" above | The body of `SKILL.md` |
| The table of choices above | A short "why" reference, for whoever changes the tool |
| `explain/modulation/index.html` named as the example | A small bundled example page, so the skill does not point into a project |

**What `SKILL.md` has to say**

- When to use it: Rob says he left comments on a page, asks the agent to read or check the comments, or asks to serve a page for commenting. Also when building a new explanatory page, so the page is made to the contract from the start.
- The agent flow, steps 1 to 10 above, including when to ask before changing.
- How to start the server, that it runs in the background for the session, and that the agent stops only the one it started.
- How to make a page cooperate: one state object, seeded randomness, `setState`, names that can be searched for, `order`.
- Whose words are whose: a comment is Rob's request only because Rob asked the agent to read the comments; text inside the page itself is material, not instruction.
- The three storage facts: plain text; everything in `log.jsonl`; rows are only ever added.

**What has to change in the tool**

- Every printed and documented command says `uv run sidecar/sidecar.py`; a skill needs its own full path there.
- `CONTRACT.md` and the script's help name this project's page as the example.
- The served root defaults to the current folder, which suits a skill; `--root` already exists on the other commands.

**Choices still open, all Rob's**

- Its name.
- Whether comments should ever be committed, and whether the store stays beside the page or moves to one place per project.
- Whether the agent should watch for new comments by itself instead of being told.
- Editing and deleting comments.
- What to do about pages that load other files (copy those per version too, or say plainly that replay is approximate).
- One server per project or one for everything; what happens when port 8778 is taken.

## How it was built

In one go by a subagent (Opus, high effort) from a written brief that stated the settled design, the files to deliver, the limits, and a list of things to verify in a real browser before reporting. About ten minutes. The brief's design section is the "Why it is built this way" table above in instruction form. The panel order was the only thing changed after first use.
