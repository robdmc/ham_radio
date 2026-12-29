# Sidecar: comments on local HTML pages

A person right-clicks anything on a page and writes a question or a request. It is saved beside the page together with what they were looking at. An agent reads it later, answers or edits the page, and marks it.

    uv run sidecar/sidecar.py serve [ROOT] [--port 8778]     then open http://127.0.0.1:8778/path/to/page.html

The sidecar adds its script to pages as it serves them. A page never loads the sidecar itself, and opened straight from disk it is unaffected.

In the page: right-click comments (Shift+right-click gives the browser's own menu). Cmd or Ctrl+Enter saves, Esc cancels. The corner button lists the comments; clicking one brings back that view and marks the spot. When the page's file changes, the open page reloads at the same view.

## What a page can offer

**Level 0: nothing.** Any page works. The sidecar records the element, its text, the selection, the scroll position, the window size and the click.

**Level 1: state.** A page whose picture depends on more than scrolling (steps, sliders, playback) sets `window.pageContext` with `id`, `getState` and `setState`.

- `getState()` returns one JSON-able object with everything that affects what is on screen: step, control values, playback moment, random seeds.
- `setState(state, { hold })` puts it back, controls included. With `hold: true` a moving picture stays at that moment; without it, it carries on as the state says.
- The rule: the same state in the same window size gives the same picture. So no hidden variables, and random numbers come from a seed that is in the state.
- Let `setState` accept a state saved by an older version of the page. Refer to steps by name, not number, so they can move.

**Level 2: what is under the pointer.** Needed for a canvas or chart, where the element alone says little. Offer either or both:

- `pageContext.describe(clientX, clientY)` returns `{ region, label, data }`. `region` names the part, `label` is a short phrase for people, `data` holds the values at that point. It may add `order`, a number for where this view comes in the page's own sequence (a step or slide number); the drawer lists comments in that order, then oldest first. Without it a plain page is ordered by how far down the click was, and a page with state by time.
- `data-region="name"` on DOM elements. The sidecar collects the names from the click outward.

Use region names that can be found by searching the page's source, such as the name of the function that draws the part.

```html
<canvas id="plot" data-region="noise-plot"></canvas>
<script>
const S = { step: 'intro', gain: 3, seed: 1, t: 0, paused: false };
window.pageContext = {
  id: 'noise-demo',
  getState: () => structuredClone(S),
  setState(s, { hold = false } = {}) { Object.assign(S, structuredClone(s)); if (hold) S.paused = true; syncControls(); draw(); },
  describe(x, y) {
    const r = plot.getBoundingClientRect(), seconds = 10 * (x - r.left) / r.width;
    return { region: 'drawNoise', label: `noise at ${seconds.toFixed(1)} s`, data: { seconds, value: noiseAt(seconds) } };
  },
};
</script>
```

`explain/modulation/index.html` is a full example.

## What is stored

For a page in folder `D`: `D/.comments/log.jsonl`, one JSON event a line, only ever added to; `D/.comments/versions/<hash>.html`, the page as it was when first commented on; `D/.comments/replays/`, pictures made by `replay`. Git ignores the whole folder.

    {"type":"comment", "id", "time", "page":{"path","file"}, "version", "kind", "text", "context":{...}}
    {"type":"reply", "id", "time", "comment", "author", "text"}                author: agent or user
    {"type":"status", "time", "comment", "status", "by", "version"}            version: the page's hash when it was marked

- `kind` is `question`, `change` or `note`.
- `context` always has `url`, `title`, `selector`, `element` (tag, text), `selected`, `click` (`x`, `y` in the window; `fx`, `fy` as fractions of the element), `viewport` (width, height, dpr) and `scroll`.
- `context` has `pageId`, `state`, `regions` and `describe` when the page offers them, and `errors` if one of the page's functions failed.

**Statuses:** `open`, then `answered`, `changed` or `declined` (set by the agent), then `resolved` (set by the user, who can also reopen). When the user replies to a comment that is not open, it opens again.

## For the agent

These work on the files, with or without a server. An id can be shortened to its first letters. Run them from the project root, or add `--root DIR` (`list` takes the folder or page as its argument).

1. `uv run sidecar/sidecar.py list` shows open comments. Add a folder or a page to narrow it, `--status all` for every one, `--json` for the records.
2. `... show ID` prints everything: the words, the thread, the region, the data, the state, and whether the page has changed since.
3. `... replay ID` draws what they saw, with the click marked, and prints the PNG's path. Look at it before answering. It uses the saved copy of the page; the page's other files are as they are now. It needs Chrome and gets Playwright by itself.
4. Search the page source for the region name, then answer or edit. An open page picks up the edit by itself.
5. `... reply ID "text" --status answered` (or `changed`, `declined`). Use `-` as the text to read it from standard input. `... status ID changed` marks without a reply.
6. Leave `resolved` to the user. If they tell you to do it: `... status ID resolved --by user`.

## Limits

- Comments inside an iframe are not possible, and a page whose own security policy blocks scripts will not load the sidecar.
- Keys typed in the comment box are hidden from the page, except from a listener the page put on `window` with `capture: true`.
- Only a change to the page's own HTML file causes a reload, not a change to a script or style file it uses.
- Hidden files and anything outside ROOT, also through a link, are not served.
