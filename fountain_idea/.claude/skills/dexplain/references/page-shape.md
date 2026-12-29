# The shape of an explanation page

Read this before writing a step. Which steps a page has, and in what order, comes from `references/building-blocks.md`; this file is about what each one looks like. It describes the pages this skill was drawn from, why each feature is there, and how to get the same look. `assets/template.html` is this shape in working form: start from a copy of it.

## What the page is

One HTML file that explains one thing by stepping through it. The reader presses Next; each step shows one idea, in a picture that moves, with one sentence above it and a few below. Nothing scrolls. Stepping is the point: the reader (or a presenter with a clicker) sets the pace, each step asks for only one new thing to be understood, and a comment can say exactly which moment it is about.

- **One file, nothing fetched.** Styles, script and data are all inside it. It opens from disk with no internet, and it can be mailed or dropped in any folder.
- **One window, no scrolling.** Everything fits 1366 x 768 at every step. A clicker cannot scroll, and a picture half off the screen explains nothing. The stylesheet does this by making the picture as wide as the window's height allows (the `.main` rule); if you add rows of page furniture, raise the 262 in that rule to match.
- **Steps drive everything.** Next and Back, the arrow keys, Page Up and Page Down (what a clicker sends), numbered buttons along the bottom, and the step number in the address bar. Space pauses.

## Each step

| Part | What it is | Example from the modem walkthrough |
|---|---|---|
| Headline | A full sentence that states the step's one claim, not a topic label | "Three bits pick one of eight phases." not "Bit mapping" |
| Picture | One or more named panels on a single canvas, drawn every frame from the state | A dial and a wave, side by side |
| Caption | Two or three sentences: what to look at, what each colour is, what to try | "Gray is a plain carrier. Black is the same carrier, pushed ahead by the angle on the dial. Drag the hand; Play sets it sweeping again." |
| Controls | Only the ones this step uses; all others are hidden | The phase slider appears on the phase step alone |

At 1366 pixels wide a headline holds about 60 characters on its one line, and a caption about 300 in its three. Longer ones push the page past the window.

Write for someone who does not know the subject. Say what they would see or hear, in ordinary words; give a term only after the thing it names is on screen. If a step needs two claims, it is two steps. A walkthrough of a real subject is usually 8 to 25 steps, grouped into a few named parts (the `part` field labels the step numbers: "Sending", "Receiving").

## How steps follow each other

- **Every step rests on earlier ones.** A step uses only what the reader came in knowing and what earlier steps showed: no term, colour or picture that has not been given. `references/building-blocks.md` is how the order is found.
- **The same picture carries on.** A panel that is in two neighbouring steps glides to its new place and size; a new one fades in beside it. The reader keeps their bearings because nothing they were looking at vanished. The template's `show` rectangles and `S.panels` do this; use them and do not redraw a step from nothing.
- **Build, then combine.** Introduce a thing alone, then put it next to what it produces: one glide, then three glides, then their sum, then the wave the sum steers.
- **Ask first, then let the picture answer.** For a result worth guessing at, use two steps: the first puts the question in the headline with the answer hidden, the second reveals it by animation. The caption of the question step must not give the answer away. This works for a reader alone, and in a class it starts the discussion. In the template: `Ask`, then `Reveal`.
- **End with the whole trip.** A last step that lays out every idea as a box which jumps back to its step, when the page has more than about ten steps.
- **Refer to steps by name.** In a caption write `{The path}`; the page shows it as "step 9". Steps can then be added and moved.
- **A step sets what its headline needs.** If a headline is only true with a control in some position ("the average of 16"), give the step a `set` with those values. Otherwise a slider left over from another step makes it false.

## What moves, and what the reader can do

- A picture that changes in time plays by itself in a loop, so a reader who only watches still sees it. Pause and Play are always there when something moves.
- A reveal or a build should be finished within about a second and a half of the step opening, or loop. A reader who steps quickly should not miss the point, and `check` looks at that moment unless told otherwise (`--at`).
- Let the reader put a hand in: drag the thing itself where that is natural (the dial's hand), a slider where it is not, a button for "another example" or "new noise". When they take hold, the loop stops; Play hands it back without a jump.
- Controls change the state object and nothing else; the picture is drawn from the state. See "State" below.

## Real, not drawn

The strongest pages show the project's own thing working: the walkthrough's receiver is the real algorithm, run in the page on real noise, and where that was too heavy its results were recorded beforehand.

- Compute in the page whatever is light enough: the curve from its formula, the noise from a seeded source, the estimate from the samples.
- For anything that needs the project's code, write a small script beside the page that runs the real code and writes the numbers into the page as one `const DATA = {...}` line. Say in the caption that it is the real thing ("This is our real receiver, at −6 dB").
- Do not sketch a plausible-looking curve. If it is a sketch or not to scale, say so on the step.
- When the story needs something the project does not have (a server for the client to fail against), make up the least that will do and say in the caption that it is made up.
- Check any number the page states against the code or the project's records before writing it. Where the page copies constants from the project's code, name the file they came from in a comment beside them, so a later edit can check they still agree.

## The look

Copy the template's stylesheet and drawing helpers unchanged; they are the look. What it comes to:

| Thing | Choice |
|---|---|
| Type | Calibri, then Segoe UI, Helvetica, Arial. Headline 33 px weight 600, centred. Caption 20 px. Controls 17 px. Step numbers 14 px |
| Page | White, 20 px side padding, the picture centred |
| Picture | One canvas drawn in 1000 x 520 units, on warm white `#fffdfa`, with a thin `#d9d9d9` border and 6 px corners |
| Colours | Blue `#0072B2`, orange `#C75300`, green `#00805C`, purple `#8E3BB0` for the things being told apart: they stay distinct for colour-blind readers. Ink `#222`, soft text `#5a5a5a`, faint marks `#a7adb4`, rules `#d9d9d9` |
| One colour, one thing | A thing keeps its colour on every step, and its label and its button wear that colour (a toggle: `style="--on:var(--A)"`; the stylesheet has `--A` to `--D`). Never use a colour for decoration |
| Lines | 3 px for the curve that matters, 1.5 px for axes and rules, round joins; dots of 2.5 to 6 px |
| Text in the picture | 15 to 17 px for axes and notes in soft gray, 17 to 21 px bold in the thing's colour for its label, placed next to the thing; no legend box. Put spaces round maths signs ("1 / √n"): the fonts that stand in for Calibri crowd them |
| Axes | Only what is needed to read the picture: a baseline, a few numbers, a word for the unit. No grid, no frame |
| Buttons | Light gray with a thin border; the Next button dark and larger; a pressed toggle dark |
| Motion | Fades of about half a second, glides eased, nothing that flashes |

In words: quiet page, large plain type, one picture, colour used only to mean something.

## State, and why it is one object

Everything that decides what is on screen lives in one object, `S`: the step's name, every control's value, the clock, the random seed, the panels' places. Random numbers come from `randoms(S.seed)`, never `Math.random`. Two things depend on this: a comment saves `S` so the exact view can be drawn again later, and the page reloads at the same view after an edit. A variable kept outside `S` breaks both without any error. `check` tests it by saving and restoring the state on every step.

`window.pageContext` at the end of the template is what the comment layer talks to. When you replace the pictures, keep it and rewrite `PROBE`: one entry per panel, saying in words and numbers what is under a point. Its offsets repeat the ones in the drawing function, so when a panel's axes move, move its entry too. The full contract is in `references/contract.md`.

## The outline

A page built one step at a time has no outline: the next step is decided each round. When a page is built whole (`SKILL.md`, "Building the whole page at once"), write the outline before any HTML and get it approved. It is the blocks in the order they will be laid, one line a step:

```
Part: Sending
1. Phase            "Phase is how far a wave runs ahead of a steady one."   dial + wave; drag the hand
2. Eight phases     "Three bits pick one of eight phases."                  dial with eight labelled points
3. Ask: one glide   "How should the phase get from one point to the next?"  the dial, two points lit; answer hidden
4. One glide        "It glides, over two symbols."                          the glide curve fades in under the dial
```

Name, headline, what is on screen, what the reader can do. Mark the ask-first steps and say where real recorded data is needed. Say too what you will have to make up, if anything. The approved outline becomes `STEPS`; it is not kept anywhere else.

## The other shape: free play with a guided mode

Only when asked for. A simulation with all its toggles showing, for a presenter who tells their own story, plus a Questions button that hides the controls and steps through ask-then-reveal questions with the arrows (Esc leaves). The same rules hold: one file, one window, one state object, the same look. The default is the stepped walkthrough.
