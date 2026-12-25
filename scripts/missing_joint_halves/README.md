# Parts with a missing joint half

37 parts in catalog v1 have no label for a hinge or fixed joint, although the
part that belongs there carries the other half. `parse_ldr` does not connect
them. Checked against BrickNet 0.1.1 at 23ddd7b1b8759d4c0b20b2a920beef4f8129f82d.
SHA-256 of `src/bricknet/_data/v1/labels.json.xz`:
e9e4ef30813a94fa166bba9e407c9434df57b950ee74ab938583b9c28d8417db.

## Files

- `full-list.tsv` — every case the search produced, not only the 37 parts.
- `figures/` — drawings of five of the cases.
- `render_pair.py` — the program that draws them. It needs a path to an LDraw
  library and has no dependencies. It prints its arguments when it is called
  with none.

## full-list.tsv

Columns: class, status, in the patch, part, joint, partner, rows added, source
or reason. The `status` column states the conclusion in words. 39 rows are
marked `in the patch = yes`. They cover 37 parts and 55 connector rows; in a
change to `labels.json.xz`, 54 of those are new and the row for 10177b replaces
its `hinge 3`.

The classes of the 37 parts:

- A: no part in v1 carries the `in` side of this subtype (3 parts).
- B: the partner carries the half and this part has none (28 parts).
- C: a half is at the right place with another subtype (2 parts).
- D: one row of a pair is present and the second is missing (2 parts).
- E: a variant lost the labels of the part it contains (2 parts).

Rows marked F are turntables and hinge pairs where neither part has a half, so
they need a new subtype. Rows marked G, `not a gap` and `read by hand` are
cases that the search raised and that were then set aside; the status column
says why.

## Method

The rule: in a complete LDraw assembly, a joint half has no partner, and
another part is at that place.

The rule was tested against 339 pairs that join correctly today. One half was
hidden in each. The rule found the partner in 337 of the 339. The median
position error was 0.000 LDU, and 337 were within 2 LDU. The rule also named
19 wrong parts, in 18 pairs, so it gives candidates and not answers.

On the real labels the rule gave 49 candidates. Each was read by hand, and
about 19 were real. The 54 named pairs that do not join were also read. A row
is in the list as `proven` only when LDraw gives the position, in an assembly
or a `!HELP` line, or when the part has the same geometry as a part that
already carries the half.

Only LDraw files (CC BY 4.0) and the geometry in them were used. No other
connector library was used.

## Limits

- No physical copy of any part was checked.
- The search covers parts that LDraw names together. Other parts can have the
  same gap.
- The published graph files and the trained models were not converted or
  tested.
