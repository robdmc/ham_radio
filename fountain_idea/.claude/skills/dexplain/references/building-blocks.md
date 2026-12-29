# Building blocks: how a page is worked out

Read this before starting a page, and whenever a reader's reaction changes what should come next.

## The idea

Think of yourself as a lecturer who is carefully building a tree of knowledge in one student's head. Every concept you add rests on concepts the student already has: ones they came in with, or ones you have explained. Nothing is ever placed on a concept that is not there yet.

Worked backward, that gives the method. The goal breaks into the claims it rests on; each of those breaks into the claims it rests on; a branch stops when it reaches something this reader already knows. Laid from the bottom up, one block to a step, the reader is never asked to stand on nothing.

Three things about the tree:

- **It is yours.** The reader never sees a tree, a dependency list or the word "block". They see one step at a time and hear plain sentences about where you started and what you changed.
- **It is a belief, not a plan.** At the start it is your best guess at what this reader knows and needs. Everything they do corrects it: a question, a "got it", a wrong picture of something, a change of mind about what they want.
- **It only has to be right one step ahead.** The job each round is to put the right next step in front of the reader. The far branches can stay rough until you get near them.

## Where the reader stands

Only knowledge the goal rests on matters. How well they know anything else is not your business.

Look before asking. In this order: what they have said in the conversation; the words they use unprompted and the ones they ask about; what they have built or written in the project; the project's records; who they are. Grade what you find, because the grades decide what to watch later:

| Grade | Meaning |
|---|---|
| said | They told you they know it, or do not |
| shown | They used it correctly, or built it |
| assumed | Your guess, with nothing behind it yet |

When the page is for someone who is not in the session, the user stands in for them: what the user tells you about that reader is `said`.

## The short interview

People lose patience quickly when they are quizzed before being told anything. Finding the foundation has to cost the reader almost nothing, or the explanation fails before it starts.

- **Sketch the blocks first.** A question is worth asking only if its answer adds or removes a branch. You cannot know that until you have the tree in rough.
- **Often there is no interview.** If what you read settles where to start, start.
- **One message, three questions at most,** each answerable in a few words.
- **Ask about the thing, not about them.** "Is correlation familiar, or should the page build it up?" works. "How much signal processing do you know?" gets a self-rating you cannot use.
- **State a likely guess instead of asking it.** "I'll take it you know what a symbol is." A correction costs them one word and silence costs nothing.
- **Never a second round.** Where you are still unsure, start lower. A step the reader already knows costs them one press of Next; a step that is missing costs them the rest of the page.

## The blocks file

Keep the tree in `_dexplain_/<page-id>/blocks.md` (`D open` and `D pages` print the id). Write it as soon as `D open` has made the folder, and bring it up to date before you build each new step. It is plain text for you and for the next session, which will have nothing else to say why the steps are what they are. No command reads it; rewrite it freely. It stays out of the page, because it holds notes about the reader and blocks not yet built.

```
# Blocks: How the receiver finds a signal

Reader: Rob.
Goal: say how the receiver finds a signal nobody told it about, and why it rarely fires on noise.

## Known: where the branches stop
- tones and symbols: shown (built explore/modem.py)
- a spectrum plot: assumed

## Blocks
- match: "A pattern slid along the audio gives a peak where the two line up."
  needs: tones and symbols
  taken: step "Match", passed without comment
- peak-in-noise: "Noise gives peaks too, but smaller ones."
  needs: match
  shaky: step "Noise peaks", comment 3f2a asked why the small peaks are not signals
- threshold: "A line between the two heights separates signal from noise."
  needs: peak-in-noise
  next
- finds: "So the receiver slides, compares with the line, and reports what crosses it."   (goal, first part)
  needs: threshold
- rarely-fires: ...   (goal, second part)
```

Each block is one claim in one sentence, which will be its step's headline or close to it. Its state is one of: nothing yet (not built), `next`, `built: step "Name"`, `taken: ...` (built, and the reader got it, with how you know), `shaky: ...` (built, and something showed it did not land, with the comment's id).

## Choosing the next block

- It must rest only on blocks that are known or taken. If one it needs is shaky, mend that one first.
- Among those that qualify, prefer the one that uses the block just laid, since that is where the reader's attention is. Finish a branch before starting another.
- One claim to a block. If a block needs the reader to take in two new things, it is two blocks.
- A block whose result is worth guessing at becomes two steps, the question and then the answer (`references/page-shape.md`, "Ask first").
- Before writing the step, read its headline and caption for any word the reader has not been given. A term nobody introduced is a missing block.

## What the reader's reactions change

| What they do | What it shows | What changes |
|---|---|---|
| Say "next" with no comment | The block landed, probably | Mark it taken ("passed without comment") |
| Say they knew that, or that it was slow | The foundation is higher than you thought | Mark it and its like known; drop or shorten steps still to come that only re-lay them |
| Ask about something a step leaned on | A block you took as known is missing | Back up: add the block and build it as a step placed before the one that leaned on it ("Backing up", below) |
| Ask about the step itself | The block is there but did not land | Mark it shaky; mend the step, or split the block in two |
| Show a wrong picture of something | A block has to be un-taught before anything is built on it | Add a block that corrects it, below whatever rests on it |
| Ask something past the goal | The goal is larger than you were told | Ask in one line whether to add it, then grow a branch |
| Redirect ("I care about why, not how") | The goal has changed | Rework the branches under it; say plainly what you will now skip |

Tell them what changed in ordinary words: "You asked what correlation is, so I've put a step in before this one that builds it." Say nothing when nothing in their route changed.

A comment made later, on a finished page, is the same kind of evidence. Record what it showed in the blocks file even when you only answer it.

## Backing up

When you find the reader lacks something a step leaned on, back up and fill it in, as a lecturer would who sees a blank face: "let me go back a moment".

- Build the missing block as a step and put it in the page before the step that leaned on it, not at the end. The page must read from the bottom up for anyone who goes through it again.
- The open page reloads on the step the reader was on, which now has a number one higher. Tell them: "I've put a step in before this one. Press Back once."
- If the missing block itself rests on something they lack, back up as far as the gap goes, and lay those steps lowest first.
- Then look again at the step that leaned on it. Now that its support exists, it may need a word changed to point at it (`{The new step}`).
- Backing up is not a failure to hide. The first tree was a guess, and finding its gaps is what the reader's reactions are for.

## Reaching the goal

The page is done when every part of the goal is laid and taken. Say so in a line. Then read the page through once as a whole, as `SKILL.md` describes, because steps built one at a time need their parts named and their references to each other checked.
