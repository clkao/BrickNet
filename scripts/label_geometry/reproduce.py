"""Read the BrickNet v1 labels and show the socket positions of 79393 and 78522.
Writes two-part LDraw files for 79393 on plate 3031. Python 3.10 or later, standard library only.
Usage: python3 reproduce.py LABELS_JSON_XZ NEW_OUTPUT_DIR
"""
import hashlib
import json
import lzma
import sys
from pathlib import Path

PIN = "e9e4ef30813a94fa166bba9e407c9434df57b950ee74ab938583b9c28d8417db"
raw = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(raw).hexdigest() != PIN:
    raise SystemExit("Different labels.json.xz. Check the version first.")
data = json.loads(lzma.decompress(raw))

tile = [row[:3] for row in data["79393.dat"]["hole"]["hole"]]
print("79393 sockets:", tile)
assert tile == [[10, 8, -51], [30, 8, -30], [51, 8, -10]]
print("Offset from the middle socket:", [(x - 30, z + 30) for x, _, z in tile], "- studs are 20 LDU apart")

slope = data["78522.dat"]["hole"]["hole"]
odd = [row for row in slope if row[3] == 180]
print(f"78522: {len(slope)} sockets, {len(odd)} of them at pitch 180:", odd)

out = Path(sys.argv[2])
out.mkdir()
# Plate 3031 (4 x 4) has a stud at (10, 0, -10). Its top is y = 0 and the tile is 8 LDU high.
for i, (x, y, z) in enumerate(tile):
    stud = (round(x, -1), round(z, -1))
    pos = (stud[0] - x, -y, stud[1] - z)
    text = "0 FILE pair.ldr\n1 71 20 0 -20 1 0 0 0 1 0 0 0 1 3031.dat\n"
    text += f"1 15 {pos[0]} {pos[1]} {pos[2]} 1 0 0 0 1 0 0 0 1 79393.dat\n0 NOFILE\n"
    (out / f"79393-socket-{i}.mpd").write_text(text)
    print(f"Joined by socket {i}: tile at {pos}")
