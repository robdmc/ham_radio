# The page contract, the record, and the commands

Read this when writing `window.pageContext` for a page, when a comment's record needs interpreting, or when a command behaves unexpectedly.

## What a page can offer

The server adds the comment layer to pages as it serves them. A page never loads dexplain itself, and opened straight from disk it is unaffected. What the page offers decides how much a comment can say about what the person was looking at.

**Level 0: nothing.** Any HTML page works. A comment records the element, its text, the selection, the scroll position, the window size and the click.

**Level 1: state.** A page whose picture depends on more than scrolling (steps, sliders, playback) sets `window.pageContext` with `id`, `getState` and `setState`.

- `getState()` returns one JSON-able object with everything that affects what is on screen: the step, control values, the playback moment, random seeds.
- `setState(state, { hold })` puts it back, controls included. With `hold: true` a moving picture stays at that moment; without it, it carries on as the state says.
- The rule: the same state in the same window size gives the same picture. So no hidden variables, and random numbers come from a seed that is in the state. Replay and "go back to that view" are only honest if this holds.
- Let `setState` accept a state saved by an older version of the page. Refer to steps by name, not number, so steps can be added and moved without breaking old comments. Keep the current step's name in the state as `step`: the comment panel compares it with `pageContext.steps`, and for a comment on a step that has been removed (or renamed) it says so and leaves the page where it is, instead of marking the wrong step.

**Level 2: what is under the pointer.** Needed for a canvas or chart, where the element alone says only "canvas". Offer either or both:

- `pageContext.describe(clientX, clientY)` returns `{ region, label, data }`. `region` names the part, `label` is a short phrase for people, `data` holds the values at that point. It may add `order`, a number for where this view comes in the page's own sequence (the step number); the comment panel lists comments in that order, then oldest first. Without `order`, a plain page is ordered by how far down the click was, and a page with state by time.
- `data-region="name"` on DOM elements. The names are collected from the click outward.

Use region names that can be found by searching the page's source, such as the key of the function that draws the part. That is how the agent gets from a comment to the code.

**Steps (for stepped pages).** `pageContext.steps` is the list of step names in order, and `pageContext.goTo(name)` shows one. With both, `check` visits every step. They are not needed for commenting. A step that plays in scenes is listed in `pageContext.scenes`, as `{ 'step name': [seconds each scene plays] }`, and `pageContext.goToScene(n)`, counting from 0, opens one on the current step; with both, `check` visits every scene and looks when it has played out. `check --state` relies on `setState` accepting the current state with a few values changed.

```html
<canvas id="plot" data-region="noise-plot"></canvas>
<script>
const S = { step: 'intro', gain: 3, seed: 1, t: 0, paused: false };
window.pageContext = {
  id: 'noise-demo',
  steps: STEPS.map(s => s.name),
  goTo: name => goTo(name),
  getState: () => structuredClone(S),
  setState(s, { hold = false } = {}) { Object.assign(S, structuredClone(s)); if (hold) S.paused = true; syncControls(); draw(); },
  describe(x, y) {
    const r = plot.getBoundingClientRect(), seconds = 10 * (x - r.left) / r.width;
    return { region: 'drawNoise', label: `noise at ${seconds.toFixed(1)} s`, data: { seconds, value: noiseAt(seconds) }, order: stepNumber() };
  },
};
</script>
```

`assets/template.html` is a full level 2 page with steps.

## Where things are kept

A project is the folder that holds `_dexplain_/`. The nearest one going up from the page is used; `open` creates one in the folder you run it from when there is none.

```
_dexplain_/
  .gitignore              server.json, server.log and */replays/ : only what can be made again
  server.json             the running server's port and process (gone when it stops)
  <page-id>/              one folder for each page, for example modulation-3f9a
    log.jsonl             every event, one JSON object a line, only ever added to
    versions/<hash>.html  the page as it was each time a comment was first made on that version
    replays/<id>.png      pictures made by replay
```

**How a page is tied to its folder.** The page carries one line in its head, `<meta name="dexplain-id" content="modulation-3f9a">`, and its folder has that name. The id is the page's file name when it was taken on plus four random characters; it never changes. Because the id is inside the file, renaming or moving the page needs nothing: the next command finds it and adds a `page` line with the new path. The cases:

| What happened | What dexplain does |
|---|---|
| The page was renamed or moved | Finds it by its id line; logs the new path |
| The page was copied | The copy is given its own id and an empty folder the first time it is opened or commented on |
| The id line was lost (a script rewrote the file) | The page is recognized by its path and the line is put back |
| The page arrives with an id this project has no folder for (a fresh clone, another project) | It keeps its id and gets a folder |
| The page was deleted | Its folder stays; `pages` says the file is missing |

Everything in `_dexplain_/` is committed by default except what `.gitignore` there names. To keep comments out of git, add `*/log.jsonl` and `*/versions/` to that file.

## The log

```
{"type":"page",    "time", "id", "path"}                                      where the page was seen; the last one is where it is
{"type":"comment", "id", "time", "page", "version", "kind", "text", "context":{...}}
{"type":"reply",   "id", "time", "comment", "author", "text"}                 author: agent or user
{"type":"status",  "time", "comment", "status", "by", "version"}              version: the page's hash when it was marked
```

- `kind` is `question`, `change` or `note`.
- `context` always has `url`, `title`, `selector`, `element` (tag, text), `selected`, `click` (`x`, `y` in the window; `fx`, `fy` as fractions of the element), `viewport` (width, height, dpr) and `scroll`.
- `context` has `pageId`, `state`, `regions` and `describe` when the page offers them, and `errors` if one of the page's own functions failed.
- A comment's status is its latest status line. No line is ever rewritten. Text is plain text: nothing typed becomes markup.

**Statuses:** `open`, then `answered`, `changed` or `declined` (set by the agent), then `resolved` (set by the user, who can also reopen). When the user replies to a comment that is not open, it opens again.

## The commands

`D` stands for `uv run <this skill's folder>/scripts/dexplain.py`. Run from inside the project, or add `--project DIR` after the command. A comment id can be shortened to its first letters.

| Command | What it does |
|---|---|
| `D open PAGE [--no-browser] [--port N]` | Takes the page on (id line, folder), starts this project's server in the background if it is not running, prints the address and opens it in the browser |
| `D pages` | Every page the project knows: id, file, open comments; and the server's address, or that it is not running |
| `D list [PAGE or PAGE-ID] [--status all] [--json]` | Open comments, on every page or one |
| `D show ID [--json]` | The words, the thread, the region, the data, the state, and whether the page has changed since |
| `D replay ID [--out FILE]` | Draws what they saw from the saved copy, with the click marked; prints the PNG's path |
| `D reply ID "text" --status answered` | Replies and marks (`answered`, `changed`, `declined`). `{A step's name}` in the text is shown in the panel as that step's number at the time of reading. `-` as the text reads standard input |
| `D status ID changed` | Marks without a reply. `resolved` needs `--by user` and is the user's to give |
| `D check PAGE` | Loads the page in a headless browser and reports script errors, contract faults, and any step that does not fit the window. Exit 1 if it found a problem. It only reads: nothing is written to the page or to `_dexplain_/` |
| `  --shots [DIR]` | Also saves one picture of each step, in DIR or else in the system's temporary folder; prints where |
| `  --step NAME` | Checks only that step |
| `  --at SECONDS` | How long after a step opens to look (default 1.5): later, for a picture that builds over time |
| `  --state JSON` | State values to change on each step before looking, such as `'{"count": 64}'`: a control in another position |
| `  --scale N`, `--size WxH` | Pictures N times larger (2 shows small text); another window size (default 1366x768) |
| `D serve [--port N]` | Runs the server in the foreground (what `open` starts for you) |
| `D stop` | Stops this project's server |

`replay` and `check` need Chrome installed and fetch Playwright by themselves through `uv`. Everything else is the Python standard library. All but `open`, `serve` and `stop` work with no server running.

**The server.** One for each project, on the first free port from 8778, on this machine only. It serves the project folder (never `_dexplain_/`, hidden files, or anything outside). Each run has a fresh token that every write must carry, and writes must come from its own pages: otherwise any website open in the browser could plant comments an agent would read as requests. Its errors go to `_dexplain_/server.log`.

**In the browser.** Right-click opens the comment box (Shift+right-click gives the browser's own menu). Cmd or Ctrl+Enter saves, Esc cancels. The corner button lists the page's comments in page order; clicking one brings back that view and marks the spot. When the page's file changes, the open page reloads at the same view, but never over a half-written comment.

**Step numbers.** The log keeps a comment's label as it was, number and all, but nothing shows that number again. For a page with steps, the panel finds the step by its name (`state.step` in `pageContext.steps`) and uses its number now, for the label and for the order of the list; comments on steps that are gone come last, without a number. `list` and `show` cannot see the page's steps, so they give the name alone.

## Limits

- No comments inside an iframe, and a page whose own security policy blocks scripts will not get the comment layer.
- Keys typed in the comment box are hidden from the page, except from a listener the page put on `window` with `capture: true`.
- Only a change to the page's own HTML file reloads it, and only that file is copied per version. A page that loads other scripts or styles is replayed with those files as they are now.
- A comment cannot be edited or deleted; a correction is a reply.
- Nothing tells the agent that a comment has arrived. The user says so.
