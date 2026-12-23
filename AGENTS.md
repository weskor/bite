# Working on bite

Blood package, pinned to compiler 0.0.20. Read Blood's `skills/blood/SKILL.md` first; do not guess
syntax, and do not use docs from `jkindrix/blood`, an unrelated language.

- `./check.sh` must pass before any change lands. While editing, `blood check && blood test`.
- `picker.blood`, `view.blood` and `preview.blood` stay free of I/O. The clock is a service there, so tests can fix it.
- Standard output carries only the choice. Everything else goes to `/dev/tty` or standard error.
- Candidate bytes print back exactly as they came in, and never reach the terminal unescaped.
- Candidates go into preview commands only through `push_quoted`.
- Nothing may hold the loop for more than about 15 ms: work in slices and look at the keyboard.
- `engine.blood` is vendored. Avoid edits; list any in `THIRD_PARTY_NOTICES.md`.
- Match `fzf` for flags, keys and exit codes. If it must differ, say so in the README.
- Speed claims need a run of `bench/keys.py` and the machine they ran on.
