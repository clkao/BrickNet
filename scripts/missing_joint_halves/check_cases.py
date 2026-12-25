"""Puts each part and its partner at a pose that fits, and counts the components of parse_ldr.

usage: python3 check_cases.py    (with bricknet installed)
1 component: the two parts are connected. 2 components: they are not.
"""
from bricknet.graph import parse_ldr
from cases import CASES, I

line = lambda part, t, m: "1 4 " + " ".join("%.6g" % v for v in tuple(t) + tuple(m)) + f" {part}.dat"
total = joined = 0
for name, parts, partners, _, _ in CASES:
    for part in parts:
        for partner, t, m in partners:
            n = len(parse_ldr(line(part, (0, 0, 0), I) + "\n" + line(partner, t, m)).components)
            total, joined = total + 1, joined + (n == 1)
            print(f"{part:10} {partner:8} {n}")
print(f"{joined} of {total} pairs are connected")
