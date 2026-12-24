#!/usr/bin/env python3
"""Drives the built binary in a real terminal (tmux) and checks screen, output and exit code.
Usage: tests/e2e.py [path/to/bite [test name...]]"""
import os, re, shlex, subprocess, sys, tempfile, time

BITE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "./bite")
SOCK = f"bite-e2e-{os.getpid()}"
TMP = os.path.realpath(tempfile.mkdtemp())
fails = 0

def tmux(*a, **k):
    return subprocess.run(["tmux", "-L", SOCK, "-f", "/dev/null", *a], capture_output=True, text=True, **k).stdout

def screen(): return tmux("capture-pane", "-p", "-t", "t")

def until(pred, what, limit=6.0):
    end = time.time() + limit
    while time.time() < end:
        s = screen()
        if pred(s): return s
        time.sleep(0.03)
    raise AssertionError(f"timed out waiting for {what}; screen was:\n{screen()}")

class Shell:
    made = 0
    def __init__(self, cols=80, rows=16):
        # A server of its own: reusing a socket races the old server's exit.
        global SOCK
        tmux("kill-server"); Shell.made += 1; SOCK = f"bite-e2e-{os.getpid()}-{Shell.made}"
        tmux("new-session", "-d", "-s", "t", "-x", str(cols), "-y", str(rows), "env PS1='$ ' bash --norc --noprofile")
        until(lambda s: "$" in s, "prompt")
    def run(self, src, args=""): self.go(f"{BITE} {args} < <({src})")
    def run_in(self, folder, args=""): self.go(f"cd {shlex.quote(folder)}; {BITE} {args}")  # standard input stays the terminal
    def go(self, cmd):
        self.out = os.path.join(TMP, "out"); self.rc = os.path.join(TMP, "rc")
        for f in (self.out, self.rc):
            if os.path.exists(f): os.remove(f)
        sc = os.path.join(TMP, "go.sh")
        open(sc, "w").write(f"echo above\n{cmd} > {self.out}\necho $? > {self.rc}.tmp; mv {self.rc}.tmp {self.rc}\n")
        tmux("send-keys", "-t", "t", f"clear; bash {sc}", "Enter")
    def keys(self, *k): tmux("send-keys", "-t", "t", *k)
    def text(self, s): tmux("send-keys", "-t", "t", "-l", s)
    def end(self, limit=6.0):
        t = time.time() + limit
        while time.time() < t:
            if os.path.exists(self.rc): return int(open(self.rc).read()), open(self.out, "rb").read()
            time.sleep(0.02)
        raise AssertionError("did not exit; screen was:\n" + screen())

tests = []
def test(f): tests.append(f); return f
def eq(a, b): assert a == b, f"{a!r} != {b!r}"

@test
def picks_the_best_match_with_enter():
    s = Shell(); s.run("printf 'apple\\nbanana\\ncherry\\n'"); until(lambda x: "3/3" in x, "count")
    s.text("ban"); until(lambda x: "1/3" in x, "filter"); s.keys("Enter"); eq(s.end(), (0, b"banana\n"))

@test
def escape_and_ctrl_c_exit_130_and_print_nothing():
    for k in ("Escape", "C-c", "C-g"):
        s = Shell(); s.run("seq 3"); until(lambda x: "3/3" in x, "count"); s.keys(k); eq(s.end(), (130, b""))

@test
def enter_with_no_match_exits_1():
    s = Shell(); s.run("seq 3"); until(lambda x: "3/3" in x, "count"); s.text("zz"); until(lambda x: "0/3" in x, "none")
    s.keys("Enter"); eq(s.end(), (1, b""))

@test
def query_editing_keys():
    s = Shell(); s.run("printf 'foo bar\\n'", "--print-query"); until(lambda x: "1/1" in x, "count")
    s.text("one two"); s.keys("C-w"); s.text("x"); s.keys("C-a"); s.text("A"); s.keys("C-e", "C-h", "Left", "DC"); s.text("Z")
    until(lambda x: "> AoneZ" in x, "edited query"); s.keys("C-u"); s.keys("Enter"); eq(s.end(), (0, b"\nfoo bar\n"))

@test
def multi_keeps_marking_order():
    s = Shell(); s.run("seq 5", "-m --reverse"); until(lambda x: "5/5" in x, "count")
    s.keys("Down", "Down", "Tab", "Up", "Up", "BTab"); until(lambda x: "(2)" in x, "two marks"); s.keys("Enter")
    eq(s.end(), (0, b"3\n2\n"))

@test
def marks_survive_a_new_query():
    s = Shell(); s.run("seq 20", "-m --reverse"); until(lambda x: "20/20" in x, "count")
    s.keys("Tab"); s.text("17"); until(lambda x: "1/20 (1)" in x, "filter"); s.keys("Tab", "Enter"); eq(s.end(), (0, b"1\n17\n"))

@test
def height_leaves_the_shell_as_it_was():
    s = Shell(); s.run("seq 100", "--height 6"); x = until(lambda x: "100/100" in x, "count")
    assert "above" in x, "what was above should stay visible:\n" + x
    s.keys("Enter"); eq(s.end(), (0, b"1\n")); time.sleep(.2); x = screen()
    assert "100/100" not in x and "above" in x and x.rstrip().endswith("$"), "picker rows left behind:\n" + x

@test
def height_at_the_bottom_of_the_screen():
    s = Shell(); s.keys("seq 40", "Enter"); time.sleep(.2)
    sc = "seq 100 | " + BITE + " --height 40% > /dev/null"; s.text(sc); s.keys("Enter")
    until(lambda x: "100/100" in x, "count"); s.keys("Escape"); time.sleep(.3); x = screen()
    assert "100/100" not in x and "40" in x, "bad cleanup:\n" + x

@test
def usable_while_input_is_still_arriving():
    s = Shell(); s.run("(seq 50; sleep 30; echo late)"); until(lambda x: "50/50 …" in x, "partial count")
    s.text("49"); until(lambda x: "1/50" in x, "filter mid-stream"); s.keys("Enter"); eq(s.end(3)[1], b"49\n")

@test
def endless_input_does_not_block_typing():
    s = Shell(); s.run("yes needle-in-hay"); until(lambda x: "…" in x, "stream"); time.sleep(1)
    s.text("nih"); until(lambda x: "> nih" in x, "typing", 4); s.keys("Escape"); eq(s.end(5)[0], 130)

@test
def late_lines_join_the_current_query():
    s = Shell(); s.run("(echo aa1; sleep 1; echo aa2; echo zz)"); s.text("aa"); until(lambda x: "2/3" in x, "late match"); s.keys("Escape"); s.end()

@test
def hostile_text_never_reaches_the_terminal():
    s = Shell(); s.run(r"printf 'a\033[31mred\033]0;pwned\007\nbad\377utf\na\tb\n\n'"); x = until(lambda x: "4/4" in x, "count")
    assert "␛[31mred" in x, x
    s.text("bad"); until(lambda x: "1/4" in x, "filter"); s.keys("Enter"); eq(s.end(), (0, b"bad\xffutf\n"))
    assert "pwned" not in tmux("display-message", "-p", "-t", "t", "#{pane_title}")

@test
def wide_characters_and_emoji():
    s = Shell(40, 10); s.run("printf '日本語テスト日本語テスト日本語テスト日本語テスト\\n👩‍👩‍👧 family\\ncafé\\n'"); until(lambda x: "3/3" in x, "count")
    s.text("café"); until(lambda x: "1/3" in x, "accent"); s.keys("Enter"); eq(s.end(), (0, "café\n".encode()))

@test
def long_lines_scroll_to_the_match():
    s = Shell(); s.run("python3 -c \"print('x'*300+'needle'+'y'*300)\""); until(lambda x: "1/1" in x, "count")
    s.text("needle"); until(lambda x: re.search(r"··x+needley*··", x), "match in view"); s.keys("Escape"); s.end()

@test
def scrolls_past_the_ranked_window():
    s = Shell(); s.run("seq 5000", "--reverse"); until(lambda x: "5000/5000" in x, "count")
    for _ in range(130): s.keys("NPage")
    s.keys("Enter"); rc, out = s.end(); assert int(out) > 1100, out

@test
def resize_redraws():
    s = Shell(80, 16); s.run("seq 100"); until(lambda x: "100/100" in x, "count")
    tmux("resize-window", "-t", "t", "-x", "50", "-y", "10"); until(lambda x: len(x.rstrip("\n").split("\n")) <= 10 and "100/100" in x, "refit")
    s.keys("Enter"); eq(s.end(), (0, b"1\n"))

@test
def tiny_terminals_do_not_crash():
    for c, r in ((5, 2), (10, 3), (3, 1)):
        s = Shell(c, r); s.run("seq 100"); time.sleep(.5); s.text("1"); s.keys("Enter"); eq(s.end()[0], 0)

@test
def select_1_and_exit_0():
    s = Shell(); s.run("seq 20", "-1 -q 17"); eq(s.end(), (0, b"17\n")); s.run("seq 20", "-0 -q zz"); eq(s.end(), (1, b""))

@test
def read0_keeps_newlines():
    s = Shell(); s.run(r"printf 'one\ntwo\0three\0'", "--read0 --print0"); until(lambda x: "one␊two" in x, "symbol"); s.text("two"); s.keys("Enter"); eq(s.end(), (0, b"one\ntwo\0"))

@test
def toggling_sort():
    s = Shell(); s.run("printf 'a-long-foo\\nfoo\\n'", "--reverse"); s.text("foo"); until(lambda x: "2/2" in x, "count")
    s.keys("C-r"); until(lambda x: "-S" in x, "unsorted"); s.keys("Enter"); eq(s.end(), (0, b"a-long-foo\n"))

@test
def empty_input():
    s = Shell(); s.run("true"); until(lambda x: "0/0" in x, "count"); s.keys("Enter"); eq(s.end(), (1, b""))

@test
def pasted_text_lands_in_the_query():
    s = Shell(); s.run("seq 3", "--print-query"); until(lambda x: "3/3" in x, "count")
    tmux("set-buffer", "hello\nworld"); tmux("paste-buffer", "-p", "-t", "t"); until(lambda x: "> hello world" in x, "paste"); s.keys("Enter"); eq(s.end(), (1, b"hello world\n"))

FILES = os.path.join(TMP, "files"); os.makedirs(FILES, exist_ok=True)
for n, c in {"a b.txt": "alpha file\n", "it's $(touch pwned).txt": "tricky file\n", "long.txt": "".join(f"line {i}\n" for i in range(1, 200)),
             "colour.txt": "\x1b[31mred\x1b[0m plain\x1b]0;evil\x07 end\n"}.items(): open(os.path.join(FILES, n), "w").write(c)
def procs(tag): return subprocess.run(["pgrep", "-f", tag], capture_output=True, text=True).stdout.split()

@test
def preview_follows_the_cursor():
    s = Shell(90, 14); s.run(f"ls {FILES}", f"--reverse --preview 'cat {FILES}/{{}}'"); until(lambda x: "alpha file" in x and "│" in x, "first preview")
    s.text("colour"); x = until(lambda x: "red plain end" in x, "second preview"); assert "alpha" not in x, x
    s.keys("Enter"); eq(s.end(), (0, b"colour.txt\n"))

@test
def preview_quotes_hostile_names():
    s = Shell(90, 14); s.run(f"ls {FILES}", f"--preview 'cd {FILES}; cat {{}}' -q touch"); until(lambda x: "tricky file" in x, "preview"); s.keys("Escape"); s.end()
    assert not os.path.exists(os.path.join(FILES, "pwned")), "a file name ran as a command"

@test
def preview_scrolls_and_hides():
    s = Shell(90, 14); s.run(f"ls {FILES}", f"--preview 'cat {FILES}/{{}}' -q long"); until(lambda x: "line 1\n" in x and "┃" in x, "preview and thumb")
    s.keys("S-Down", "S-Down"); until(lambda x: "line 1\n" not in x and "line 2\n" not in x and "line 3\n" in x, "scroll")
    s.keys("C-_"); until(lambda x: "│" not in x, "hidden"); s.keys("C-_"); until(lambda x: "│" in x and "line" in x, "back"); s.keys("Escape"); s.end()

@test
def preview_shows_output_as_it_comes_and_dies_on_exit():
    tag = f"slp{os.getpid()}"
    s = Shell(90, 14); s.run("seq 3", f"--preview 'echo now {{}}; sh -c \"sleep 60; : {tag}\"; echo never'"); until(lambda x: "now 1" in x, "partial output")
    assert procs(tag); s.keys("Up"); until(lambda x: "now 2" in x, "next"); time.sleep(.1)
    n = len(procs(tag)); s.keys("Escape"); eq(s.end()[0], 130); time.sleep(.2); eq(procs(tag), []); assert n <= 3, f"{n} processes: expected bite and one preview (two shells)"

@test
def endless_preview_does_not_block():
    s = Shell(90, 14); s.run("seq 30", "--preview 'yes {}'"); until(lambda x: "│" in x and "30/30" in x, "start"); time.sleep(.5)
    s.text("17"); until(lambda x: "1/30" in x and "> 17" in x, "typing"); s.keys("Enter"); eq(s.end(), (0, b"17\n"))

@test
def preview_cannot_steal_the_keyboard():
    s = Shell(90, 14); s.run("seq 3", "--preview 'cat /dev/tty; cat; echo done'"); until(lambda x: "done" in x, "preview ends"); s.text("2"); until(lambda x: "> 2" in x, "typing"); s.keys("Enter"); eq(s.end(), (0, b"2\n"))

@test
def preview_in_a_short_inline_picker():
    s = Shell(90, 20); s.run("seq 9", "--height 8 --preview 'echo p{}' --preview-window up,2"); until(lambda x: "p1" in x and "9/9" in x, "preview"); s.keys("Enter"); eq(s.end(), (0, b"1\n"))
    time.sleep(.2); assert "p1" not in screen()

@test
def the_divider_shows_the_position_and_covers_no_text():
    s = Shell(60, 16); s.run(f"ls {FILES}", f"--preview 'cat {FILES}/{{}}' --preview-window up,5 -q long")
    x = until(lambda x: "─ 1/199 ─" in x, "line numbers on the divider"); assert "line 1\n" in x, x
    s.keys("S-Down"); until(lambda x: "─ 2/199 ─" in x, "scrolled"); s.keys("Escape"); s.end()

@test
def colours_follow_the_theme_unless_asked():
    def ansi(): return tmux("capture-pane", "-N", "-e", "-p", "-t", "t")
    os.environ["COLORTERM"] = "truecolor"
    s = Shell(); s.run("seq 30"); s.text("7"); until(lambda x: "3/30" in x, "filter"); a = ansi()
    assert re.search(r"\x1b\[[0-9;]*31m", a) and "38;2;" not in a, repr(a)
    s.keys("Escape"); s.end(); s.run("seq 30", "--color hl:#00ff88,bg+:#102030"); s.text("7"); until(lambda x: "3/30" in x, "filter"); a = ansi()
    assert "38;2;0;255;136" in a and "48;2;16;32;48" in a, repr(a); s.keys("Escape"); s.end()
    r = subprocess.run([BITE, "--color", "hl:pink"], stdin=subprocess.DEVNULL, capture_output=True, text=True); eq(r.returncode, 2); assert "hl:pink" in r.stderr

@test
def field_placeholders_are_refused_clearly():
    r = subprocess.run([BITE, "--preview", "cat {1}"], stdin=subprocess.DEVNULL, capture_output=True, text=True); eq(r.returncode, 2); assert "{1}" in r.stderr

TREE = os.path.join(TMP, "tree")
for d in (".git", ".hid", "node_modules", "sub/deep", "sub/node_modules", "empty", "shut"): os.makedirs(os.path.join(TREE, d))
for f in ("a.txt", ".dot", ".git/x", ".hid/h", "node_modules/n", "sub/deep/b", "sub/node_modules/n", "sp ace", "two\nlines", "shut/x"): open(os.path.join(TREE, f), "w").close()
open(os.path.join(TREE, ".gitignore"), "w").write("a.txt\n")
try: open(os.fsencode(TREE) + b"/bad\xff", "w").close(); ODD = [b"bad\xff"]
except OSError: ODD = []  # macOS takes only UTF-8 names
for to, at in (("sub", "link"), ("..", "sub/up"), (".", "self"), ("/nonexistent", "broken"), ("a.txt", "flink")): os.symlink(to, os.path.join(TREE, at))
os.chmod(os.path.join(TREE, "shut"), 0)
LISTED = sorted([b".dot", b".gitignore", b".hid/h", b"a.txt", b"broken", b"flink", b"link/deep/b", b"sp ace", b"sub/deep/b", b"two\nlines"] + ODD + ([b"shut/x"] if os.getuid() == 0 else []))

@test
def without_input_it_lists_the_files_here():
    s = Shell(); s.run_in(TREE, "-f '' --print0"); rc, out = s.end(); eq(rc, 0); eq(sorted(out.split(b"\0")[:-1]), LISTED)

@test
def without_input_it_picks_a_file():
    s = Shell(); s.run_in(TREE); until(lambda x: f"{len(LISTED)}/{len(LISTED)}" in x and "…" not in x, "count"); s.text("subdeep"); until(lambda x: f"1/{len(LISTED)}" in x, "filter")
    s.keys("Enter"); eq(s.end(), (0, b"sub/deep/b\n")); s.run_in(TREE, "-1 -q lines"); eq(s.end(), (0, b"two\nlines\n"))
    s.run_in(os.path.join(TREE, "empty")); until(lambda x: "0/0" in x, "empty"); s.keys("Escape"); eq(s.end(), (130, b""))

def direct(folder, *a, **k):
    r = subprocess.run([BITE, *a], cwd=folder, capture_output=True, timeout=5, **k); return r.returncode, r.stdout, r.stderr

@test
def walker_root_lists_files_without_waiting_for_input():
    never, w = os.pipe()  # an input that stays open and silent, as an editor or an agent may leave it
    def under(*a): rc, out, _ = direct(TREE, "-f", "", "--print0", *a, stdin=never); return rc, sorted(out.split(b"\0")[:-1])
    try:
        for dot in (".", "./", ".//."): eq(under("--walker-root", dot), (0, LISTED))
        for one in ("sub", "sub/", "./sub"): eq(under("--walker-root=" + one), (0, [b"sub/deep/b"]))
        eq(under("--walker-root", "sub", ".hid", "a.txt", "+i"), (0, [b".hid/h", b"a.txt", b"sub/deep/b"]))
        eq(under("--walker-root", TREE + "/sub"), (0, [os.fsencode(TREE) + b"/sub/deep/b"])); eq(under("--walker-root", "missing"), (1, []))
    finally: os.close(never); os.close(w)
    s = Shell(cols=200); s.run("echo piped", f"--walker-root {TREE}/sub"); until(lambda x: "1/1" in x and "deep/b" in x, "files, not input"); s.keys("Escape"); s.end()

@test
def limit_prints_the_first_lines_of_the_full_answer():
    lines = "".join(f"{i} {'x' * (i % 7)} item\n" for i in range(5000)).encode()
    for more in ([], ["--no-sort"], ["--tac"], ["--scheme", "history"], ["--print-query"]):
        for q in ("1", "", "tem 2"):
            full = direct(TMP, "-f", q, *more, input=lines)[1].splitlines(True); head = "--print-query" in more
            for n in (1, 10, 1024, 1500, 9999): eq(direct(TMP, "-f", q, "--limit", str(n), *more, input=lines)[:2], (0, b"".join(full[:n + head])))
    eq(direct(TMP, "-f", "zz", "--limit", "3", input=lines)[:2], (1, b""))
    for bad in (["--limit", "0", "-f", "a"], ["--limit", "x", "-f", "a"], ["--limit", "3"], ["--walker-root="]): rc, out, err = direct(TMP, *bad, input=b""); eq((rc, out), (2, b"")); assert bad[0].rstrip("=").encode() in err, err

@test
def p_goes_to_a_project_or_worktree():
    home = os.path.join(TMP, "ho me"); work = os.path.join(home, "workspace"); os.makedirs(os.path.join(work, "plain folder"))
    git = lambda d, *a: subprocess.run(["git", "-C", os.path.join(work, d), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
    for name in ("alpha", "it's"): os.mkdir(os.path.join(work, name)); git(name, "init", "-q", "-b", "trunk"); git(name, "commit", "-q", "--allow-empty", "-m", "first in " + name)
    git("alpha", "worktree", "add", "-q", os.path.join(home, "elsewhere", "side")); open(os.path.join(work, "alpha", "changed"), "w").close()
    os.utime(os.path.join(work, "plain folder"), (1, 1)); os.utime(os.path.join(work, "it's", ".git/logs/HEAD"), (2, 2)); os.utime(os.path.join(work, "alpha/.git/logs/HEAD"), (3, 3))
    rc = os.path.join(TMP, "rcfile"); bins = os.path.join(TMP, "bin"); os.mkdir(bins); os.symlink(BITE, os.path.join(bins, "bite"))
    open(rc, "w").write(f"PS1='$ '; HOME={shlex.quote(home)}; PATH={bins}:$PATH; bind -x '\"\\C-t\": echo old key'; BITE_KEYS=0 source {os.path.abspath('shell/bite.bash')}\n")
    s = Shell(cols=120); s.keys("C-l"); s.text(f"exec bash --noprofile --rcfile {rc}"); s.keys("Enter"); time.sleep(0.5)
    def go(cmd, *keys):
        s.text(f"clear; cd /; {cmd}"); s.keys("Enter")
        for wait, key in keys: until(lambda x: wait in x, wait); s.keys(key)
        if keys: until(lambda x: "project>" not in x, "the picker to close")  # Escape, then a letter, would be an Alt key
        s.text("echo \"rc=$? at=$PWD.\""); s.keys("Enter"); return re.search(r"rc=(\d+) at=(/.*)\.", until(lambda x: re.search(r"rc=\d+ at=/", x), "result")).groups()
    s.text("clear; __bite_projects"); s.keys("Enter"); x = until(lambda x: "plain folder" in x, "list")
    eq([l for l in x.splitlines() if l.startswith("~/")], ["~/elsewhere/side", "~/workspace/alpha", "~/workspace/it's", "~/workspace/plain folder"])
    eq(go("p alpha"), ("0", work + "/alpha")); eq(go("p", ("4/4", "alpha"), ("?? changed", "Enter")), ("0", work + "/alpha")); eq(go("p it\\'s"), ("0", work + "/it's")); eq(go("p plain"), ("0", work + "/plain folder"))
    eq(go("p", ("first in alpha", "Enter")), ("0", home + "/elsewhere/side")); eq(go("p", ("4/4", "Escape")), ("130", "/"))
    s.text("clear; BITE_PROJECTS=/nowhere p"); s.keys("Enter"); until(lambda x: "no projects in /nowhere" in x, "the reason")
    s.text("clear"); s.keys("Enter"); s.keys("C-t"); until(lambda x: "old key" in x, "the key that was there before")

if sys.argv[2:]: tests = [t for t in tests if t.__name__ in sys.argv[2:]]
try:
    for t in tests:
        try: t(); print("ok  ", t.__name__)
        except AssertionError as e: fails += 1; print("FAIL", t.__name__, "\n     ", str(e).replace("\n", "\n      "))
finally: tmux("kill-server")
print(f"{len(tests) - fails}/{len(tests)} passed"); sys.exit(1 if fails else 0)
