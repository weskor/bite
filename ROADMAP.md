# Roadmap

Goal: replace `fzf` in your own shell for a week without missing it. Each milestone ships in the
real binary.

## 0.1: a picker you can use (done)

Interactive UI, streaming input, multi-select, `--height`, `fzf` keys and query syntax, bash
bindings, end-to-end and property tests.

## 0.2: daily driver

- [x] Preview pane (`--preview`), cancelling a stale preview when the cursor moves
- [ ] Preview: wrap, start line (`+N`), wake on output instead of polling every 8 ms
- [ ] Accent folding: `cafe` finds `café`
- [ ] `--nth`, `--with-nth`, `--delimiter`
- [x] A built-in file walk when nothing is piped in (not the `walk` package: it cannot follow links)
- [ ] `BITE_DEFAULT_OPTS`
- [ ] Run the zsh bindings on a real machine; add fish if wanted
- [ ] Measure on GCP M2 and M4, and on macOS

## 0.3: better than fzf

- [ ] Rank by use: recent and frequent choices in this repository first
- [ ] Reuse the last result set when a query only grows
- [ ] Ranking review: where the first result differs from `fzf`, decide who is right

## 0.4: works in place of fzf

- [ ] `--bind` for the common actions, `--expect`, `--ansi`
- [ ] Pass the relevant parts of `fzf`'s own test suite

## Stop or go

Stop if a Blood release breaks this in a way that takes more than an evening to repair, twice.
Blood promises no compatibility before 1.0, so the compiler version stays pinned and upgrades are
their own change.
