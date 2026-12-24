# Roadmap

The goal is a picker that can replace `fzf` for daily use. Items are not promises, and their order may
change.

## Next

- [ ] Rank by use: recent and frequent choices first
- [ ] `--expect`, and `--bind` for the common actions
- [ ] `--nth`, `--with-nth`, `--delimiter`
- [ ] `BITE_DEFAULT_OPTS`

## Later

- [ ] Preview: wrap, start line (`+N`), wake on output instead of polling every 8 ms
- [ ] Accent folding: `cafe` finds `café`
- [ ] `--ansi`
- [ ] Reuse the last result set when a query only grows
- [ ] Ranking review: where the first result differs from `fzf`, decide who is right
- [ ] Pass the relevant parts of `fzf`'s own test suite
- [ ] Try it on macOS and arm64
- [ ] `p` for zsh; bindings for fish

## Blood versions

Blood promises no compatibility before 1.0, so `bite` stays on one compiler version. Moving to a newer
one is always a change of its own.
