# Contributing

## Checks

You need Blood 0.0.20, Clang 16 or newer, tmux, git and Python 3.

```sh
blood pkg fetch             # once, after cloning
blood check && blood test   # while you work
./check.sh                  # everything; must pass before a change lands
```

`check.sh` also drives the built program in a real terminal, through tmux. To run only some of those
tests, name them: `tests/e2e.py ./bite query_editing_keys`.

A bug fix should come with a test that fails without it. For anything large, open an issue first, so
you don't build something that doesn't fit.

## Layout

| File | Holds |
|---|---|
| `main.blood` | flags, `--filter`, exit codes |
| `run.blood` | the loop: keyboard and input together, scoring in short turns |
| `files.blood` | listing files when nothing is piped in |
| `picker.blood` | the state and what keys do; no terminal, so tests drive it directly |
| `view.blood` | drawing; candidate text is treated as hostile |
| `preview.blood` | filling in the command, layout, coloured output |
| `engine.blood` | the matcher, taken from Blood; avoid edits |
| `shell/` | shortcuts for bash and zsh |
| `tests/`, `bench/` | terminal tests and speed measurements |

[AGENTS.md](AGENTS.md) has the rules the code keeps to. They apply to people as well as coding agents.

## Releases

Set the version in `main.blood` and `package.blood`, then push a tag such as `v0.1.0`. GitHub builds
the downloads, runs the terminal tests on them and publishes them only if every one passes.

## Security

If a file name or other input can run a command, or send control codes to the terminal, please report
it privately through the repository's Security tab instead of a public issue.
