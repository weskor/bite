# bite

An interactive fuzzy picker for the terminal, written in [Blood](https://github.com/anomalyco/blood).
Pipe lines in, type, press Enter, get your choice on standard output. With nothing piped in, it
offers the files under the current directory.

```sh
git branch --format='%(refname:short)' | bite | xargs git switch
vim "$(bite --preview 'cat {}')"
```

Flags, keys, query syntax and exit codes follow `fzf` where both have them. Run `bite --help` for
the list.

> Blood is early pre-alpha and so is this. Fine for your own shell; don't depend on it elsewhere.

## Build

Needs Clang 16 or newer and [Blood](https://github.com/anomalyco/blood#get-started) 0.0.20.

```sh
blood build -o bite && install -m 755 bite ~/.local/bin/
```

Then, for Ctrl-R history, Ctrl-T paths and Alt-C directories, source `shell/bite.bash` or
`shell/bite.zsh` from your shell's startup file. The zsh file has not been run yet.

The bash file also has `p`: pick a project or git worktree and go there, with its branch, changes and
last commits beside the list. `p name` goes straight there when only one matches. It looks in
`~/workspace`; set `BITE_PROJECTS` to other folders, separated by colons. To get `p` and keep the keys
you have, use `BITE_KEYS=0 source shell/bite.bash`.

## Colours

By default everything uses your terminal's own palette, and the current row is a tint of its
background, so `bite` changes with your theme. Override parts with `--color`, using `fzf`'s names:
`--color 'hl:#ff8800,pointer:blue'`. `NO_COLOR` or `--color bw` turns colours off.

## Speed

Median time from a keypress to settled results, typing `config` over 1,000,000 paths (79 MB), 2-core
2.8 GHz Xeon VM, `fzf` 0.76.0:

| | c | o | n | f | i | g |
|---|---|---|---|---|---|---|
| fzf | 159 ms | 322 ms | 300 ms | 217 ms | 135 ms | 78 ms |
| bite | 58 ms | 70 ms | 83 ms | 50 ms | 38 ms | 30 ms |

One-shot `--filter` runs are 4 to 5 times faster at about half the memory. Reproduce with
`bench/keys.py`. The matching engine behind these numbers is Blood's own (`apps/bfzf`).

## Different from fzf

- Accents count: `cafe` does not find `café` yet.
- Ranking differs: on 200 random queries both found the same lines every time and agreed on the
  first result 150 times.
- `--color` ignores theme parts `bite` does not draw, such as `gutter`, and has no text attributes.
- `--preview` fills in `{}`, `{+}` and `{q}`; fields such as `{1}` are refused for now. The pane
  shows colours but not images, and does not wrap. Ctrl-/ hides it without any `--bind`.
- With nothing piped in it lists what `fzf` lists by default: hidden files too, links followed,
  `.git` and `node_modules` left out. `FZF_DEFAULT_COMMAND`, `--walker` and `--walker-skip` are not
  read.
- `--walker-root DIR` lists files even when standard input is not a terminal, where `fzf` would read
  standard input. In a script, say `bite --walker-root . -f QUERY`.
- `--limit N` is an addition: `--filter` prints only the best N.
- Not there yet: `--bind`, `--nth`, `--ansi`.

## Design

| File | Holds |
|---|---|
| `main.blood` | flags, `--filter`, exit codes |
| `run.blood` | the loop: keyboard and input together, scoring in short turns |
| `files.blood` | listing files when nothing is piped in |
| `picker.blood` | the state and what keys do; no terminal, so tests drive it directly |
| `view.blood` | drawing; candidate text is treated as hostile |
| `preview.blood` | filling in the command, layout, coloured output |
| `engine.blood` | the matcher, vendored from Blood |

`./check.sh` runs everything. MIT licensed; see `THIRD_PARTY_NOTICES.md`.
