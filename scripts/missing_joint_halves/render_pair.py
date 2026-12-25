#!/usr/bin/env python3
"""Orthographic line-and-shade renderer for LDraw files, with no dependencies.

Draws one or more LDraw parts in one picture, each with its own flat colour and
placement, and writes SVG. Used to illustrate a joint between two parts.

usage: render_pair.py --lib DIR --out OUT.svg [--view AZ,EL] [--width PX]
                      [--marker X,Y,Z,LABEL ...] [--legend COLOUR=TEXT ...]
                      ITEM [ITEM ...]

ITEM is NAME.dat[:COLOUR][@x,y,z,a,b,c,d,e,f,g,h,i]
  COLOUR is a key of PALETTE or #rrggbb, with an optional /ALPHA (0..1).
  The 12 numbers are an LDraw placement: offset x y z, then the 3x3 matrix.
"""
import math
import os
import re
import sys

PALETTE = {
    "grey": "#c3c7cc",
    "amber": "#e6a23c",
    "blue": "#5b8dd6",
    "green": "#5aa469",
    "red": "#cf5b5b",
    "dark": "#8a8f96",
}

IDENT = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)

FONT_SIZE = 21


def mat_mul(a, b):
    out = []
    for r in range(3):
        for c in range(3):
            out.append(sum(a[r * 3 + k] * b[k * 3 + c] for k in range(3)))
    return tuple(out)


def apply(m, t, p):
    x, y, z = p
    return (
        m[0] * x + m[1] * y + m[2] * z + t[0],
        m[3] * x + m[4] * y + m[5] * z + t[1],
        m[6] * x + m[7] * y + m[8] * z + t[2],
    )


class Library:
    """Resolves and parses LDraw files, with a cache."""

    def __init__(self, root):
        self.root = root
        self.cache = {}
        self.index = {}
        for sub in ("parts", "p", "parts/s", "p/48", "p/8", "models"):
            d = os.path.join(root, sub)
            if not os.path.isdir(d):
                continue
            for name in os.listdir(d):
                key = name.lower()
                self.index.setdefault(key, os.path.join(d, name))
                self.index.setdefault(sub.lower() + "/" + key, os.path.join(d, name))

    def path(self, name):
        key = name.lower().replace("\\", "/")
        if key in self.index:
            return self.index[key]
        return self.index.get(os.path.basename(key))

    def lines(self, name):
        p = self.path(name)
        if p is None:
            return None
        if p not in self.cache:
            with open(p, errors="replace") as fh:
                self.cache[p] = fh.read().splitlines()
        return self.cache[p]


def collect(lib, name, mat, off, faces, edges, depth=0, missing=None):
    """Walks an LDraw file and collects world-space faces and edge lines."""
    rows = lib.lines(name)
    if rows is None:
        if missing is not None:
            missing.add(name)
        return
    if depth > 24:
        return
    for line in rows:
        w = line.split()
        if not w:
            continue
        if w[0] == "1" and len(w) >= 15:
            try:
                nums = [float(v) for v in w[2:14]]
            except ValueError:
                continue
            sub_t = apply(mat, off, (nums[0], nums[1], nums[2]))
            sub_m = mat_mul(mat, tuple(nums[3:12]))
            collect(lib, " ".join(w[14:]), sub_m, sub_t, faces, edges, depth + 1, missing)
        elif w[0] in ("3", "4"):
            n = 3 if w[0] == "3" else 4
            try:
                nums = [float(v) for v in w[2 : 2 + n * 3]]
            except (ValueError, IndexError):
                continue
            if len(nums) < n * 3:
                continue
            faces.append([apply(mat, off, tuple(nums[i * 3 : i * 3 + 3])) for i in range(n)])
        elif w[0] == "2":
            try:
                nums = [float(v) for v in w[2:8]]
            except ValueError:
                continue
            if len(nums) < 6:
                continue
            edges.append([apply(mat, off, tuple(nums[0:3])), apply(mat, off, tuple(nums[3:6]))])


def view_matrix(az_deg, el_deg):
    a = math.radians(az_deg)
    e = math.radians(el_deg)
    ry = (math.cos(a), 0.0, math.sin(a), 0.0, 1.0, 0.0, -math.sin(a), 0.0, math.cos(a))
    rx = (1.0, 0.0, 0.0, 0.0, math.cos(e), -math.sin(e), 0.0, math.sin(e), math.cos(e))
    return mat_mul(rx, ry)


def to_view(m, p):
    x, y, z = p
    return (
        m[0] * x + m[1] * y + m[2] * z,
        m[3] * x + m[4] * y + m[5] * z,
        m[6] * x + m[7] * y + m[8] * z,
    )


def shade(hex_colour, factor):
    r = int(hex_colour[1:3], 16)
    g = int(hex_colour[3:5], 16)
    b = int(hex_colour[5:7], 16)
    f = max(0.0, min(1.0, factor))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


def parse_item(text):
    place = IDENT
    off = (0.0, 0.0, 0.0)
    colour = "grey"
    alpha = 1.0
    body = text
    if "@" in body:
        body, nums_text = body.split("@", 1)
        nums = [float(v) for v in re.split(r"[ ,]+", nums_text.strip()) if v]
        if len(nums) != 12:
            raise SystemExit("a placement needs 12 numbers: %r" % text)
        off = tuple(nums[0:3])
        place = tuple(nums[3:12])
    if ":" in body:
        body, colour = body.split(":", 1)
        if "/" in colour:
            colour, alpha_text = colour.split("/", 1)
            alpha = float(alpha_text)
    colour = PALETTE.get(colour, colour)
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        raise SystemExit("unknown colour: %r" % colour)
    return body, place, off, colour, alpha


def main(argv):
    lib_root = None
    out_path = None
    az, el = 35.0, -25.0
    width = 1100
    markers = []
    legend = []
    items = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--lib":
            lib_root = argv[i + 1]
            i += 2
        elif a == "--out":
            out_path = argv[i + 1]
            i += 2
        elif a == "--view":
            az, el = [float(v) for v in argv[i + 1].split(",")]
            i += 2
        elif a == "--width":
            width = int(argv[i + 1])
            i += 2
        elif a == "--legend":
            key, _, text = argv[i + 1].partition("=")
            legend.append((PALETTE.get(key.strip(), key.strip()), text.strip()))
            i += 2
        elif a == "--marker":
            parts = argv[i + 1].split(",")
            markers.append(((float(parts[0]), float(parts[1]), float(parts[2])), ",".join(parts[3:])))
            i += 2
        else:
            items.append(a)
            i += 1
    if not lib_root or not out_path or not items:
        raise SystemExit(__doc__)

    lib = Library(lib_root)
    vm = view_matrix(az, el)
    drawables = []
    missing = set()

    for text in items:
        name, place, off, colour, alpha = parse_item(text)
        faces, edges = [], []
        collect(lib, name, place, off, faces, edges, missing=missing)
        for face in faces:
            pts = [to_view(vm, p) for p in face]
            ax = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
            bx = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
            nz = ax[0] * bx[1] - ax[1] * bx[0]
            nx = ax[1] * bx[2] - ax[2] * bx[1]
            ny = ax[2] * bx[0] - ax[0] * bx[2]
            length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            lit = abs(nz) / length
            fill = shade(colour, 0.55 + 0.45 * lit)
            depth = sum(p[2] for p in pts) / len(pts)
            drawables.append((depth, "f", pts, fill, alpha))
        for seg in edges:
            pts = [to_view(vm, p) for p in seg]
            depth = (pts[0][2] + pts[1][2]) / 2.0 - 0.35
            drawables.append((depth, "e", pts, shade(colour, 0.40), alpha))

    if missing:
        sys.stderr.write("missing files: %s\n" % ", ".join(sorted(missing)))
    if not drawables:
        raise SystemExit("nothing to draw")

    xs = [p[0] for d in drawables for p in d[2]]
    ys = [p[1] for d in drawables for p in d[2]]
    for point, _label in markers:
        v = to_view(vm, point)
        xs.append(v[0])
        ys.append(v[1])
    pad = 0.04 * max(max(xs) - min(xs), max(ys) - min(ys), 1.0) + 6
    min_x, min_y = min(xs) - pad, min(ys) - pad
    span_x, span_y = (max(xs) - min_x + pad), (max(ys) - min_y + pad)
    # Keep a margin in pixels on each side, so that a marker label has room
    # outside the model.
    side = 0
    if markers:
        side = int(0.52 * FONT_SIZE * max(len(label) for _p, label in markers)) + 46
    scale = width / span_x
    canvas_w = width + 2 * side
    legend_h = (len(legend) * (FONT_SIZE + 9) + 18) if legend else 0
    height = int(span_y * scale) + legend_h

    drawables.sort(key=lambda d: -d[0])

    def sx(p):
        return side + (p[0] - min_x) * scale

    def sy(p):
        return (p[1] - min_y) * scale

    out = []
    out.append(
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
        % (canvas_w, height, canvas_w, height)
    )
    out.append('<rect width="%d" height="%d" fill="#ffffff"/>' % (canvas_w, height))
    for depth, kind, pts, colour, alpha in drawables:
        op = "" if alpha >= 1.0 else ' fill-opacity="%.2f"' % alpha
        if kind == "f":
            d = " ".join("%.2f,%.2f" % (sx(p), sy(p)) for p in pts)
            out.append('<polygon points="%s" fill="%s"%s/>' % (d, colour, op))
        else:
            op = "" if alpha >= 1.0 else ' stroke-opacity="%.2f"' % alpha
            out.append(
                '<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="0.7"%s/>'
                % (sx(pts[0]), sy(pts[0]), sx(pts[1]), sy(pts[1]), colour, op)
            )
    for point, label in markers:
        v = to_view(vm, point)
        cx, cy = sx(v), sy(v)
        # The label goes to the nearer side of the picture, away from the model.
        left = cx < canvas_w / 2.0
        out.append(
            '<circle cx="%.2f" cy="%.2f" r="9" fill="none" stroke="#d1343a" stroke-width="3"/>' % (cx, cy)
        )
        if not label:
            continue
        text_w = 0.52 * FONT_SIZE * len(label)
        if left:
            tip, end = cx - 11, side - 10
            anchor, tx = "end", end - 8
            rect_x = tx - text_w
        else:
            tip, end = cx + 11, canvas_w - side + 10
            anchor, tx = "start", end + 8
            rect_x = tx
        out.append(
            '<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="#d1343a" stroke-width="2"/>'
            % (tip, cy, end, cy)
        )
        out.append(
            '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="#ffffff" fill-opacity="0.88"/>'
            % (rect_x - 4, cy - FONT_SIZE * 0.8, text_w + 8, FONT_SIZE * 1.4)
        )
        out.append(
            '<text x="%.2f" y="%.2f" font-family="DejaVu Sans, sans-serif" font-size="%d" '
            'fill="#d1343a" text-anchor="%s">%s</text>' % (tx, cy + FONT_SIZE * 0.35, FONT_SIZE, anchor, label)
        )
    if legend:
        base = height - legend_h + 4
        for n, (colour, text) in enumerate(legend):
            row_y = base + n * (FONT_SIZE + 9)
            out.append(
                '<rect x="%.2f" y="%.2f" width="30" height="%d" fill="%s" stroke="%s" '
                'stroke-width="1"/>' % (side, row_y, FONT_SIZE, colour, shade(colour, 0.55))
            )
            out.append(
                '<text x="%.2f" y="%.2f" font-family="DejaVu Sans, sans-serif" font-size="%d" '
                'fill="#3b4147">%s</text>' % (side + 40, row_y + FONT_SIZE * 0.82, FONT_SIZE, text)
            )
    out.append("</svg>")

    with open(out_path, "w") as fh:
        fh.write("\n".join(out))
    sys.stderr.write("%s: %d items, %dx%d\n" % (out_path, len(drawables), canvas_w, height))


if __name__ == "__main__":
    main(sys.argv[1:])
