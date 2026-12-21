"""Run with the pinned BrickNet .cvx.obj files in a directory."""

import argparse
import hashlib
import math
from pathlib import Path

inventory = {
    "973p30.cvx.obj": "30048feeb1d8800c0bfa1f09608c284cb2782d2f476e0055116e8d22b48fb759",
    "47115.cvx.obj": "a58c68dd4405c4710aba56ef7f34854318203f118d31de5c0f41fbd68c145ce4",
    "6161.cvx.obj": "89793da90564d93225be0d08938c26ebb5d9c0b7638e523293a7bc7422842382",
}


def bodies(bn, p):
    name = p + ".cvx.obj"
    b = (bn / name).read_bytes()
    if hashlib.sha256(b).hexdigest() != inventory[name]:
        raise ValueError(f"Unexpected file hash for {name}. Check the BrickNet version.")
    v = []
    objects = []
    for line in b.decode().splitlines():
        t = line.split()
        if not t or t[0] == "#":
            continue
        if t[0] == "v":
            v.append(tuple(map(float, t[1:])))
        elif t[0] == "o":
            objects.append(set())
        elif t[0] == "f":
            for n in map(int, t[1:]):
                if n == 0:
                    raise ValueError("OBJ index must be nonzero")
                objects[-1].add(v[n - 1 if n > 0 else n])
        else:
            raise ValueError(t)
    return objects


# Closest projected point of each convex piece in the XZ plane. Its distance
# is a lower bound on the distance to the corresponding 3D piece.
def bound(vertices, center):
    x, y, z = center
    pts = sorted(set((a - x, c - z) for a, b, c in vertices))

    def chain(seq):
        hull = []
        for p in seq:
            while len(hull) > 1:
                a, b = hull[-2:]
                if (b[0] - a[0]) * (p[1] - a[1]) > (b[1] - a[1]) * (p[0] - a[0]):
                    break
                hull.pop()
            hull.append(p)
        return hull

    if len(pts) == 1:
        return math.hypot(*pts[0])
    hull = chain(pts)[:-1] + chain(reversed(pts))[:-1]
    edges = list(zip(hull, hull[1:] + [hull[0]]))
    if len(hull) > 2 and all(a * d - b * c >= 0 for (a, b), (c, d) in edges):
        return 0.0
    dist = math.inf
    for (a, b), (c, d) in edges:
        dx, dz = c - a, d - b
        t = max(0, min(1, -(a * dx + b * dz) / (dx * dx + dz * dz)))
        dist = min(dist, math.hypot(a + t * dx, b + t * dz))
    return dist


assert bound([(0, 0, 0), (2, 0, 0), (0, 0, 2)], (0.5, 0, 0.5)) == 0
assert bound([(1, 0, -5), (1, 0, 5)], (0, 0, 0)) == 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cvx", type=Path, help="Directory with 973p30, 47115 and 6161 .cvx.obj files")
    args = parser.parse_args()
    torso = max(math.dist(v, (0, 0, 0)) for g in bodies(args.cvx, "973p30") for v in g)
    for p in ("47115", "6161"):
        groups = bodies(args.cvx, p)
        r = min(bound(g, (200, 4, -200)) for g in groups)
        print(
            p,
            "lower bound on material radius",
            r,
            "torso radius",
            torso,
            "gap at least",
            r - torso,
            "LDU",
        )


if __name__ == "__main__":
    main()
