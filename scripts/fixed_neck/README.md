# BrickNet v1 fixed connector 1

Tested with BrickNet 0.1.1 at `23ddd7b1b8759d4c0b20b2a920beef4f8129f82d`.
The SHA-256 of `labels.json.xz` is `e9e4ef30813a94fa166bba9e407c9434df57b950ee74ab938583b9c28d8417db`.
The original connector values come from BrickNet. See BrickNet-LICENSE.txt.

## Reproduce

Run the commands from the repository root with Python 3.10 or later.
The first command reads the v1 labels from this checkout and writes 240 two-part examples to a new directory.
It uses only the Python standard library. It does not change the labels or run a collision test.
The optional second command needs the three corresponding convex OBJ files for 973p30, 47115 and 6161.

```bash
python3 scripts/fixed_neck/reproduce.py ../fixed-neck-examples
python3 scripts/fixed_neck/cutouts.py /path/to/cvx
```

The scripts check the input hashes. The first command writes two-part MPDs to a new directory.
Each name gives the torso, accessory, zero-based indices within the two fixed groups and the version.
The script uses the rotation convention of data.py and the fixed edge calculation in graph.py.
The second command measures a lower bound on the gap. It projects each convex piece onto XZ and measures the distance from the centre of the cutout to its projected hull. It then subtracts the radius of a sphere enclosing the torso.

## Findings

1. Compare 973pw2 and 30133 with LDraw OMR 6769-1, lines 1085 and 1086. Both transforms in that assembly are identical. The original labels give a sideways orientation and an offset of 0.15 LDU. All five bandana placements in this model match a candidate orientation.
2. Compare the two files for 973p30 and 6132. The original pose puts the beard through the torso. Our independent collision program measured 10 LDU of overlap using the BrickNet convex shapes. The candidate has no reported overlap. The same check flagged all original choices for 28 accessories on this torso. We measured overlaps above 1 LDU. We checked each accessory against the torso.
3. For 47115 and 6161, both fixed points coincide with the centre of the quarter-circle cutout in LDraw subpart 6161s03. The gap to 973p30 is at least 161 LDU. A collision check alone cannot establish contact.
4. Compare the two hose assemblies in this directory, `hose-helmet-4.mpd` and `hose-both-8.mpd`. In both, 6158 is upright. With the head at Y = −24, the hose overlaps helmet 3834. At Y = −28, all 21 pairs pass with visor 2447b. The visor attaches to the existing hinge on 6158. We have no independent assembly for this combination.

The file review.json lists the original and proposed `fixed/1/on` rows. Each row contains X, Y, Z in LDraw units and pitch, roll, yaw in degrees. An empty candidate list proposes removal of the row. These are test cases for review. Only 30133 has an exact assembly reference in our sample.
Removing rows could change the flat connector indices in saved graphs. A correction in a versioned catalogue or a mapping for existing graphs may be necessary.
