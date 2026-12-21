"""Read BrickNet v1 labels and write the fixed joins as two-part LDraw files.
Run with Python 3.10 or later. Uses only the standard library.
"""

import argparse
import hashlib
import json
import lzma
import math
from pathlib import Path

PIN = "e9e4ef30813a94fa166bba9e407c9434df57b950ee74ab938583b9c28d8417db"


def frame(row):
    pitch, roll, yaw = map(math.radians, row[3:])
    cx, cz, cy = map(math.cos, (pitch, roll, yaw))
    sx, sz, sy = map(math.sin, (pitch, roll, yaw))
    return (
        (cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx),
        (cx * sz, cx * cz, -sx),
        (-sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx),
    )


def pose(a, b):
    # BrickNet data.py frames and graph.py fixed edge A @ inverse(B).
    ra, rb = frame(a), frame(b)
    rot = [[sum(x * y for x, y in zip(u, v)) for v in rb] for u in ra]
    pos = [a[i] - sum(x * y for x, y in zip(row, b[:3])) for i, row in enumerate(rot)]
    return " ".join(format(round(x, 10) or 0, ".10g") for x in pos + sum(rot, []))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--labels",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "src/bricknet/_data/v1/labels.json.xz",
        help="BrickNet v1 label file (default: this checkout)",
    )
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    raw = args.labels.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise SystemExit("This study uses a different labels.json.xz. Check the version first.")
    data = json.loads(lzma.decompress(raw))
    changes = json.loads(Path(__file__).with_name("review.json").read_text())
    if args.out.exists():
        parser.error("Specify a new output directory.")
    args.out.mkdir(exist_ok=False)
    count = 0
    for part, change in changes.items():
        old = data[part + ".dat"]["fixed"]["1"]["on"]
        if old != change["original"]:
            raise ValueError(part)
        for host in ["973p30", "973pw2", "973pw5", "973pw6"] if part == "30133" else ["973p30"]:
            for i, a in enumerate(data[host + ".dat"]["fixed"]["1"]["in"]):
                for label, rows in [
                    ("original", old),
                    ("candidate", change["candidate"]),
                ]:
                    for j, b in enumerate(rows):
                        dest = args.out / f"{host}-{part}-{i}-{j}-{label}.mpd"
                        dest.write_text(
                            "0 FILE pair.ldr\n"
                            f"1 1 0 0 0 1 0 0 0 1 0 0 0 1 {host}.dat\n"
                            f"1 15 {pose(a, b)} {part}.dat\n0 NOFILE\n"
                        )
                        count += 1
    print(f"Wrote {count} two-part files. No input files changed.")


if __name__ == "__main__":
    main()
