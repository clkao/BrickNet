"""Draws the cases with a depth buffer. No dependencies.

usage: python3 draw_cases.py LDRAW_DIR OUT_DIR [CASE ...]
Grey: the part with the missing connector. Amber: its partner. Red: the axis of the missing joint.
"""
import math, os, struct, sys, zlib
from cases import CASES, I, mul

GREY, AMBER, RED = (196, 201, 207), (240, 166, 50), (215, 30, 40)
W, H, SS = 640, 480, 2


def move(m, t, p):
    return tuple(m[3 * r] * p[0] + m[3 * r + 1] * p[1] + m[3 * r + 2] * p[2] + t[r] for r in range(3))


class Library:
    def __init__(self, root):
        self.files, self.cache = {}, {}
        for prefix, folder in (("", "parts"), ("", "p"), ("s/", "parts/s"), ("48/", "p/48"), ("8/", "p/8")):
            path = os.path.join(root, folder)
            for name in os.listdir(path) if os.path.isdir(path) else []:
                self.files.setdefault(prefix + name.lower(), os.path.join(path, name))

    def shape(self, name):
        """(faces, edges) of a file, with its subfiles."""
        key = name.lower().replace("\\", "/")
        if key not in self.cache:
            faces, edges = [], []
            with open(self.files[key], errors="replace") as f:  # a missing file is an error
                for line in f:
                    w = line.split()
                    if not w or w[0] not in "1234":
                        continue
                    if w[0] == "1":
                        v = [float(x) for x in w[2:14]]
                        sub_faces, sub_edges = self.shape(" ".join(w[14:]))
                        faces += [[move(v[3:], v[:3], p) for p in s] for s in sub_faces]
                        edges += [[move(v[3:], v[:3], p) for p in s] for s in sub_edges]
                    else:
                        n = int(w[0])
                        v = [float(x) for x in w[2:2 + 3 * n]]
                        p = [tuple(v[3 * i:3 * i + 3]) for i in range(n)]
                        if n == 2:
                            edges.append(p)
                        else:
                            faces.append(p[:3])
                            if n == 4:
                                faces.append([p[0], p[2], p[3]])
            self.cache[key] = faces, edges
        return self.cache[key]


def draw(library, case, out):
    name, parts, partners, axes, (az, el) = case
    a, e = math.radians(az), math.radians(el)
    view = mul((1, 0, 0, 0, math.cos(e), -math.sin(e), 0, math.sin(e), math.cos(e)),
               (math.cos(a), 0, math.sin(a), 0, 1, 0, -math.sin(a), 0, math.cos(a)))
    faces, edges = [], []
    for part, t, m, colour in [(parts[0], (0, 0, 0), I, GREY)] + [(p, t, m, AMBER) for p, t, m in partners]:
        f, s = library.shape(part + ".dat")
        full, shift = mul(view, m), move(view, (0, 0, 0), t)
        faces += [([move(full, shift, p) for p in x], colour) for x in f]
        edges += [([move(full, shift, p) for p in x], colour) for x in s]
    lines = [[move(view, (0, 0, 0), tuple(p[i] + s * h * d[i] for i in range(3))) for s in (-1, 1)] for p, d, h in axes]
    points = [p for f, _ in faces for p in f] + [p for l in lines for p in l]
    x0, x1 = min(p[0] for p in points), max(p[0] for p in points)
    y0, y1 = min(p[1] for p in points), max(p[1] for p in points)
    w, h = W * SS, H * SS
    scale = .92 * min(w / (x1 - x0), h / (y1 - y0))
    screen = lambda p: ((p[0] - (x0 + x1) / 2) * scale + w / 2, (p[1] - (y0 + y1) / 2) * scale + h / 2, p[2] * scale)
    depth, image = [1e18] * (w * h), bytearray(b"\xff" * (w * h * 3))

    for tri, colour in faces:
        (ax, ay, az_), (bx, by, bz), (cx, cy, cz) = (screen(p) for p in tri)
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-6:
            continue
        dzdx = ((bz - az_) * (cy - ay) - (cz - az_) * (by - ay)) / area
        dzdy = ((cz - az_) * (bx - ax) - (bz - az_) * (cx - ax)) / area
        n = math.sqrt(dzdx * dzdx + dzdy * dzdy + 1)
        light = .45 + .55 * max(0, (.35 * dzdx + .55 * dzdy + .76) / n)  # light from the upper left, at the viewer
        rgb = bytes(min(255, int(c * light)) for c in colour)
        for y in range(max(0, math.ceil(min(ay, by, cy))), min(h - 1, math.floor(max(ay, by, cy))) + 1):
            xs = []
            for (px, py), (qx, qy) in (((ax, ay), (bx, by)), ((bx, by), (cx, cy)), ((cx, cy), (ax, ay))):
                if py != qy and min(py, qy) <= y <= max(py, qy):
                    xs.append(px + (y - py) * (qx - px) / (qy - py))
            if not xs:
                continue
            left, right = max(0, math.ceil(min(xs) - .01)), min(w - 1, math.floor(max(xs) + .01))
            z, i = az_ + (left - ax) * dzdx + (y - ay) * dzdy, y * w + left
            for i in range(i, i + right - left + 1):
                if z < depth[i]:
                    depth[i] = z
                    image[3 * i:3 * i + 3] = rgb
                z += dzdx

    def line(p, q, rgb, radius, bias):
        (ax, ay, az_), (bx, by, bz) = screen(p), screen(q)
        steps = max(1, int(max(abs(bx - ax), abs(by - ay))))
        for k in range(steps + 1):
            f = k / steps
            x, y, z = round(ax + f * (bx - ax)), round(ay + f * (by - ay)), az_ + f * (bz - az_)
            for dy in range(-radius, radius + 1):
                for dx in range(-radius, radius + 1):
                    if 0 <= x + dx < w and 0 <= y + dy < h and dx * dx + dy * dy <= radius * radius + 1:
                        i = (y + dy) * w + x + dx
                        if bias is None or z - bias < depth[i]:
                            image[3 * i:3 * i + 3] = rgb

    for (p, q), colour in edges:
        line(p, q, bytes(int(c * .3) for c in colour), 0, .6 * scale)
    for p, q in lines:
        line(p, q, bytes(RED), 3, None)

    rows = []
    for y in range(0, h, SS):
        row = bytearray(b"\0")
        for x in range(0, w, SS):
            at = [3 * ((y + j) * w + x + i) for j in range(SS) for i in range(SS)]
            row += bytes(sum(image[k + c] for k in at) // (SS * SS) for c in range(3))
        rows.append(bytes(row))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(os.path.join(out, name + ".png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    os.makedirs(sys.argv[2], exist_ok=True)
    library = Library(sys.argv[1])
    for case in CASES:
        if len(sys.argv) == 3 or case[0] in sys.argv[3:]:
            draw(library, case, sys.argv[2])
            print(case[0], flush=True)
