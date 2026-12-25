<!-- dnote log. Append-only; written only by `notes checkpoint`, queried only through
`notes search` / `notes show` / `notes recent`. Every entry opens with a dnote sentinel comment
carrying its id and metadata, then a generated `##` heading, then free markdown. Never edit an
entry: a revision is a new entry with `supersedes`. -->

<!-- dnote:entry 2026-12-25.69866866
timestamp: 2026-12-25T14:24:26-05:00
parent_commit: "359956d"
headline: "enrolled in dnote from the claude.ai HF handoff bundle"
-->
## 2026-12-25.69866866 · enrolled in dnote from the claude.ai HF handoff bundle · 359956d

Project enrolled, starting from the claude.ai handoff bundle now in `handoff/`. Everything so far is simulation: nothing has been transmitted, and there is no fountain layer, network, server or client code.

Checked on import: the raw F_*.json files reproduce the decode table in HANDOFF.md section 4 (six-carrier fixed: 95% at 0 dB fade, 99% at +4 dB). No bundle code was run.

Noticed by reading, not by running:
- The code targets Linux. `build.sh` and the commands in HANDOFF.md expect `libcodec2.so`, while a macOS build normally produces a `.dylib`.
- `six/compare.py` and `sim/spacing.py` start a multiprocessing Pool with no `__main__` guard, which fails under macOS's default spawn method. Use Linux or a container, or adapt them first.
- `sim/wb.py` is hard-wired to DATAC3 packet sizes, so it can't test six-carrier yet.

refs: handoff/HANDOFF.md · handoff/docs/wideband-datac3-findings.md · handoff/sim/wb.py:decode · ground rules `suspect wideband results`, `settled vs proposed`
