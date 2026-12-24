#!/usr/bin/env python3
"""Writes made-up file paths, the same ones every time, as input for bench/keys.py.
Usage: bench/paths.py [COUNT] > paths.txt"""
import random, sys

random.seed(7)
W = """src lib config test main user auth cache index view model build docs api core util data net http
json parse render theme image asset node module package server client widget layout format convert
string number queue worker""".split()
for i in range(int(sys.argv[1]) if sys.argv[1:] else 1_000_000):
    dirs = [random.choice(W) + random.choice(["", "_" + random.choice(W), str(random.randint(1, 99))]) for _ in range(random.randint(4, 9))]
    print("/".join(dirs) + f"/{random.choice(W)}_{i}." + random.choice(["ts", "rs", "c", "md", "json"]))
