# Missing hinge and fixed connectors on 37 parts

Evidence for BrickNet 0.1.1 at 23ddd7b1b8759d4c0b20b2a920beef4f8129f82d.
SHA-256 of `labels.json.xz`: e9e4ef30813a94fa166bba9e407c9434df57b950ee74ab938583b9c28d8417db

## Files

- `cases.py`: the 37 parts in 26 groups, each with a partner and a pose that fits.
- `check_cases.py`: runs `parse_ldr` on each pair. At this commit 2 of 41 pairs are connected. With the fix, all 41 are.
  The 2 pairs are 30027c and 30027d with 4488. They connect by a clip, and do not have the hinge that 30027b has.
- `draw_cases.py`: draws `figures/` from the LDraw library.
- `full-list.tsv`: all cases of the search, with the reason for each. Its 55 rows for the 37 parts are the 54 new rows and the corrected row on 10177b.

## Method

The search looked for a joint half with no partner, where another part is at that place. It used 1,701 LDraw files of assembled parts, 108 pairs that LDraw names together, and 192 positions in LDraw comments.

As a test, one half was hidden in each of 339 pairs that connect today. The rule found 337 of them. It also named 19 wrong parts, so each candidate was checked by hand. A part is in the list only if LDraw gives the position, or if the geometry gives it.

- 60594: LDraw gives no correct position. The slots stop at z = 0 and the pane tabs have radius 4, so the hinge is at z = 4. On 60598 the slots stop at z = -11 and LDraw gives z = -15, which is the same relation.
- 6580b: the tyre 6579 overlaps the wheel by 1.12 LDU. On 6580a, which already has the label, it is 1.11 LDU.
- 30171b: the visor 2447b is clear only when it is raised by 20 to 70 degrees.
- 64390: the pane 30046 is clear only when it is closed.

## Found, but not in the fix

- 23 prints of 76382, such as 76382p0023, have only one of its connectors. The neck and the hands are missing.
- 314d and 3324d both have `hinge 19 on`, and 3149d has no hinge. One side must be `in`.
- Turntables such as 18938 with 18939, 2855 with 2856, and 3403 with 3404 have no hinge label on either part.

## Limits

No physical parts were checked. Parts that LDraw does not name together can have the same problem. The published graphs and models were not converted or tested.

The drawings are made from the LDraw Parts Library, CC BY 4.0, https://www.ldraw.org
