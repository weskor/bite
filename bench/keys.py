#!/usr/bin/env python3
"""Keystroke-to-settled-results latency in a pseudo-terminal, tool against tool.
Usage: bench/keys.py INPUT WORD name=command ...
Types WORD a key at a time. For each key it times until the screen shows the final match count,
which it takes from `command --filter`. Needs `pip install pyte`."""
import os, pty, select, statistics as st, subprocess, sys, time, struct, fcntl, termios, pyte

inp, word, tools = sys.argv[1], sys.argv[2], [a.split("=", 1) for a in sys.argv[3:]]
total = sum(1 for _ in open(inp, "rb")); ROUNDS = 5

class Screen(pyte.Screen):
    """pyte has no "repeat the last character" (CSI n b), which bite draws with."""
    last = " "
    def draw(self, data): self.last = data[-1:] or self.last; super().draw(data)
    def repeat(self, n=1, **_): super().draw(self.last * (n or 1))
pyte.ByteStream.csi = {**pyte.ByteStream.csi, "b": "repeat"}
pyte.ByteStream.events = pyte.ByteStream.events | {"repeat"}

def run(cmd):
    counts = [int(subprocess.run(f"{cmd} --filter {word[:i+1]!r} < {inp} | wc -l", shell=True, capture_output=True, text=True).stdout) for i in range(len(word))]
    load, keys = [], [[] for _ in word]
    for _ in range(ROUNDS):
        pid, fd = pty.fork()
        if pid == 0:
            os.environ.update(TERM="xterm-256color"); os.environ.pop("FZF_DEFAULT_OPTS", None)
            os.execvp("sh", ["sh", "-c", f"exec {cmd} < {inp} > /dev/null"])
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        scr = Screen(80, 24); stream = pyte.ByteStream(scr)
        def wait(q, n):
            end = time.perf_counter() + 20
            while time.perf_counter() < end:
                if select.select([fd], [], [], .02)[0]:
                    d = os.read(fd, 65536); now = time.perf_counter(); stream.feed(d)
                    if b"\x1b[6n" in d: os.write(fd, b"\x1b[1;1R")
                    if b"\x1b[c" in d: os.write(fd, b"\x1b[?62c")
                    t = "\n".join(scr.display)
                    if f" {n}/{total} " in t and f"> {q}" in t and "%" not in t and "…" not in t: return now
            raise SystemExit(f"{cmd}: never showed {n}/{total} for {q!r}\n" + "\n".join(scr.display))
        t0 = time.perf_counter(); load.append(wait("", total) - t0); time.sleep(.3)
        for i, c in enumerate(word):
            t0 = time.perf_counter(); os.write(fd, c.encode()); keys[i].append(wait(word[:i+1], counts[i]) - t0); time.sleep(.15)
        os.write(fd, b"\x03"); 
        try:
            while os.read(fd, 65536): pass
        except OSError: pass
        os.waitpid(pid, 0); os.close(fd)
    return load, keys

print(f"{total} lines, word {word!r}, median of {ROUNDS} (ms)")
print(f"{'':10}{'load':>8}" + "".join(f"{'+'+c:>8}" for c in word))
for name, cmd in tools:
    load, keys = run(cmd)
    print(f"{name:10}{st.median(load)*1e3:8.0f}" + "".join(f"{st.median(k)*1e3:8.0f}" for k in keys))
