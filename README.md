<div align="center">

# bite

**A fast fuzzy picker for the terminal, written in [Blood](https://github.com/anomalyco/blood).**

[![check](https://github.com/weskor/bite/actions/workflows/check.yml/badge.svg)](https://github.com/weskor/bite/actions/workflows/check.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<img src="docs/screenshot.svg" alt="bite in a terminal: two matching files on the left, a preview of the selected one on the right" width="800">

</div>

Give `bite` a list, type a few letters, press Enter, and it prints what you chose. Without a list, it
offers the files in the current directory.

```sh
vim "$(bite --preview 'cat {}')"                                # choose a file, with a preview
git branch --format='%(refname:short)' | bite | xargs git switch  # choose a branch
```

- **Fast.** A million lines load in about 25 ms, and results keep up with your typing. [Numbers below](#speed).
- **Familiar.** Flags, keys, query syntax and exit codes follow [`fzf`](https://github.com/junegunn/fzf).
- **Matches your terminal.** It uses your terminal's own colours, so it changes with your theme.
- **Careful with odd names.** Your choice is printed byte for byte, and a strange file name cannot send
  control codes to your terminal.

> [!WARNING]
> Blood is early pre-alpha, and so is `bite`. It is fine for your own shell, but don't build on it yet.

## Install

Download `bite` for your computer and put it in `~/.local/bin`:

```sh
name=bite-linux-x86_64   # or bite-linux-arm64, or bite-macos-arm64
curl -fsSL "https://github.com/weskor/bite/releases/latest/download/$name.tar.gz" | tar -xz
mkdir -p ~/.local/bin && install -m 755 "$name/bite" ~/.local/bin/
```

`~/.local/bin` must be in your `PATH`. You need one of:

- **Linux** with glibc 2.34 or newer, such as Ubuntu 22.04, Debian 12 or Fedora 35, on x86-64 or arm64.
- **macOS 15** or newer, on Apple silicon.

Every [release](https://github.com/weskor/bite/releases) lists checksums in `SHA256SUMS`.

### Build it yourself

This needs Clang 16 or newer and [Blood](https://github.com/anomalyco/blood#get-started) **0.0.20**.
Other Blood versions may not build it.

```sh
git clone https://github.com/weskor/bite && cd bite
blood pkg fetch
blood build -o bite
```

## Use it in your shell

For the shell shortcuts, copy the file for your shell, from the folder you downloaded, and load it from
`~/.bashrc` or `~/.zshrc`:

```sh
mkdir -p ~/.local/share/bite && cp "$name/shell/bite.bash" ~/.local/share/bite/
echo 'source ~/.local/share/bite/bite.bash' >> ~/.bashrc
```

| Type | To | bash | zsh |
|---|---|---|---|
| Ctrl-R | search your history | yes | yes |
| Ctrl-T | insert file names | yes | yes |
| Alt-C | go to a directory | yes | yes |
| `p` | go to a project or git worktree | yes | no |

`p` shows each project's branch, changes and last commits beside the list. `p name` goes straight there
when only one matches. It looks in `~/workspace`; for other folders, set
`BITE_PROJECTS=~/code:~/work`.

To get `p` but keep the shortcuts you have, load the file with `BITE_KEYS=0 source ...`.

## Search

| Type | To find lines that |
|---|---|
| `src json` | match both words, in any order |
| `'exact` | contain exactly this |
| `^start` and `end$` | start or end with this |
| `!not` | do not contain this |
| `a \| b` | match either |

| Press | To |
|---|---|
| Enter / Esc | choose / leave |
| Up, Down, Ctrl-K, Ctrl-J | move |
| Tab, Shift-Tab | mark several, with `--multi` |
| Ctrl-R | switch between best match first and the original order |
| Shift-Up, Shift-Down | scroll the preview |
| Ctrl-/ | show or hide the preview |

`bite --help` lists every option. Colours can be changed with `fzf`'s names, as in
`--color 'hl:#ff8800,pointer:blue'`; `NO_COLOR` or `--color bw` turns them off.

### In scripts

`--filter` searches without opening anything, and `--limit` keeps only the best results:

```sh
bite --walker-root . --filter 'main test' --limit 5
```

The exit code is 0 when something was chosen, 1 when nothing matched, 2 for an error and 130 when you
leave without choosing.

## Speed

Time from pressing a key until the results settle, typing `config` over 1,000,000 paths (71 MB).
Median of 5, on a Ryzen 7 9800X3D with Linux, against `fzf` 0.75.0:

| | load | c | o | n | f | i | g |
|---|---|---|---|---|---|---|---|
| fzf | 937 ms | 11 ms | 29 ms | 25 ms | 10 ms | 13 ms | 15 ms |
| bite | 23 ms | 10 ms | 7 ms | 8 ms | 4 ms | 4 ms | 4 ms |

With `--filter`, three queries over the same paths took 27 to 36 ms, against 92 to 244 ms for `fzf`.

To measure it yourself (needs `pip install pyte`):

```sh
bench/paths.py > paths.txt
bench/keys.py paths.txt config fzf=fzf bite=./bite
```

The matching engine behind these numbers is Blood's own, from its `bfzf` example.

## Different from fzf

- **Not there yet:** `--bind`, `--nth`, `--ansi`, and fields such as `{1}` in `--preview`.
- **Order:** both find the same lines, but may rank them differently. On 200 random queries over 20,000
  paths, the first result was the same 103 times.
- **Accents count:** `cafe` does not find `café`.
- **Preview:** shows colours, but no images, and does not wrap long lines.
- **Listing files:** the same files as `fzf` by default, but `FZF_DEFAULT_COMMAND`, `--walker` and
  `--walker-skip` are not read. `--walker-root` lists files even when input is piped in.
- **`--color`** ignores the parts `bite` does not draw, and has no bold or underline.
- **`--limit`** is an addition.

## Contributing

Bug reports and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to run the
checks and how the code is laid out, and [ROADMAP.md](ROADMAP.md) lists what is planned.

## License

[MIT](LICENSE). `bite` includes code from Blood, also MIT; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
