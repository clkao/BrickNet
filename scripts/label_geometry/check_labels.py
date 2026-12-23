"""Compare the upright stud and socket labels of BrickNet v1 with LDraw geometry.

For each label, cut the part with a horizontal plane 2 LDU inside the stud or
socket and measure the distance from the labelled centre to the nearest wall.
A stud has a radius of 6 LDU, so a correct label gives about 6. Less than 5.5
means that the wall is too close: the label is off centre, or in a wall.

Usage: python3 check_labels.py LABELS_JSON_XZ LDRAW_DIR [--missing] [PART ...]
LDRAW_DIR has parts/ and p/. Without PART it checks all parts except prints and stickers.
--missing also lists free stud positions under a part that have no label.
Python 3.10 or later, standard library only. The LDraw studs have 12 or 16 sides, so
a correct result is 5.8 to 6.3. This finds candidates. Look at each one before a change.
"""
import json
import lzma
import math
import re
import sys
from collections import Counter
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

args = [a for a in sys.argv[1:] if a != "--missing"]
MISSING = "--missing" in sys.argv
LABELS = json.loads(lzma.decompress(Path(args[0]).read_bytes()))
ROOT = Path(args[1])


def find(name):
    name = name.lower().replace("\\", "/")
    return next((q for q in (ROOT / "parts" / name, ROOT / "p" / name) if q.exists()), None)


@lru_cache(4000)
def triangles(name):
    out, file = [], find(name)
    if file is None:
        raise FileNotFoundError(name)
    for line in file.read_text(errors="replace").splitlines():
        t = line.split()
        if len(t) > 14 and t[0] == "1":
            v = list(map(float, t[2:14]))
            for tri in triangles(" ".join(t[14:])):
                out.append(tuple(tuple(v[i] + sum(v[3 + 3 * i + j] * a[j] for j in range(3)) for i in range(3)) for a in tri))
        elif t and t[0] in "34" and len(t) > 10:
            v = list(map(float, t[2 : 2 + 3 * int(t[0])]))
            p = [tuple(v[i : i + 3]) for i in range(0, len(v), 3)]
            out += [(p[0], p[1], p[2])] + ([(p[0], p[2], p[3])] if len(p) == 4 else [])
    return out


def section(tris, y):
    out = []
    for tri in tris:
        hit = []
        for a, b in zip(tri, tri[1:] + tri[:1]):
            if (a[1] - y) * (b[1] - y) < 0:
                t = (y - a[1]) / (b[1] - a[1])
                hit.append((a[0] + t * (b[0] - a[0]), a[2] + t * (b[2] - a[2])))
        if len(hit) == 2:
            out.append(hit)
    return out


def clearance(x, z, walls):
    best = math.inf
    for (ax, az), (bx, bz) in walls:
        dx, dz = bx - ax, bz - az
        n = dx * dx + dz * dz
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / n)) if n else 0
        best = min(best, math.hypot(ax + t * dx - x, az + t * dz - z))
    return best


def inside(x, z, walls):
    x, z = x + 0.0013, z + 0.0017
    return sum((a[1] > z) != (b[1] > z) and a[0] + (z - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) > x for a, b in walls) % 2 == 1


def check(part):
    tris, cut, rows = triangles(part), {}, []
    for kind in ("hole", "stud"):
        for row in LABELS[part].get(kind, {}).get(kind, []):
            if min(abs(row[3]) % 360, abs(abs(row[3]) - 180)) > 0.01:
                continue  # sideways or angled
            y = round(row[1] - 2.013, 3)
            if y not in cut:
                cut[y] = section(tris, y)
            rows.append((kind, row[:4], round(clearance(row[0], row[2], cut[y]), 2)))
    free = []
    if MISSING and rows:
        holes = [r[1] for r in rows if r[0] == "hole"]
        low = max((h[1] for h in holes), default=None)
        if low is not None:
            # The grid of most labels, then every place on it that is under the part.
            gx = Counter(round(h[0] % 20, 2) for h in holes).most_common(1)[0][0]
            gz = Counter(round(h[2] % 20, 2) for h in holes).most_common(1)[0][0]
            walls = section(tris, round(low - 2.013, 3))
            top = section(tris, round(min(p[1] for t in tris for p in t) + 0.513, 3)) if low <= 8 else []
            xs = [p[0] for w in walls for p in w]
            zs = [p[1] for w in walls for p in w]
            if xs and top:
                for i in range(math.floor(min(xs) / 20) - 1, math.ceil(max(xs) / 20) + 1):
                    for j in range(math.floor(min(zs) / 20) - 1, math.ceil(max(zs) / 20) + 1):
                        x, z = i * 20 + gx, j * 20 + gz
                        near = any(math.hypot(h[0] - x, h[2] - z) < 6 for h in holes)
                        if not near and inside(x, z, top) and not inside(x, z, walls):
                            c = clearance(x, z, walls)
                            if 5.8 <= c <= 6.6:
                                free.append((x, low, z, round(c, 2)))
    return rows, free


def safe(part):
    try:
        return part, find(part).read_text(errors="replace").splitlines()[0][2:].strip(), *check(part)
    except Exception as error:
        return part, f"NOT CHECKED: {error!r}", [], []


if __name__ == "__main__":
    names = [p if p.endswith(".dat") else p + ".dat" for p in args[2:]]
    if not names:
        names = [p for p in LABELS if find(p) and not re.search(r"[pd][0-9a-z]{2,}\.dat$", p)]
        names = [p for p in names if any(k in LABELS[p] for k in ("hole", "stud"))]
    with Pool(3) as pool:
        results = pool.map(safe, names, chunksize=4)
    total = Counter(k for _, _, rows, _ in results for k, _, _ in rows)
    print(f"{len(names)} parts, {total['hole']} sockets, {total['stud']} studs")
    for part, title, rows, free in results:
        bad = [r for r in rows if r[2] < 5.5]
        if title.startswith("NOT CHECKED"):
            print(part, title)
        if bad or args[2:]:
            print(part, title, f"- {len(bad)} of {len(rows)} labels closer than 5.5 LDU to a wall")
            for kind, row, c in rows if args[2:] else bad:
                print("   ", kind, row[:3], "clearance", c, "<--" if c < 5.5 else "")
        for x, y, z, c in free:
            print(part, title, "- no label at", (x, y, z), "clearance", c)
