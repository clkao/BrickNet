# How we check BrickNet labels against LDraw geometry

BrickNet gives each part a list of connector positions. LDraw gives the shape of the same part. A stud has a radius of 6 LDU, so a correct label has a wall about 6 LDU from its centre.

## The check

For each upright stud or socket label:

1. Expand the LDraw file and its subfiles into triangles.
2. Cut the part with a horizontal plane 2 LDU inside the stud or socket. The cut gives the walls as line segments.
3. Measure the distance from the labelled centre to the nearest wall. We call this the clearance.
4. Mark the label if the clearance is less than 5.5 LDU. Correct labels give 5.8 to 6.3, because LDraw circles are polygons.
5. Look at each marked part in a picture before you call it an error.

| Label | Clearance |
| --- | --- |
| 79393, outer sockets at 51 | 4.9 |
| 79393 at the corrected 50 | 5.9 |
| 78522, extra sockets | 1.9 |
| 6086, studs on the head | 4.7 |
| 27507, all five sockets | 6.0 to 6.3 |

With `--missing`, the script also goes through the 20 LDU grid under a thin part. It lists the places that have room for a stud and no label. This found 3477.

A separate comparison looks for prints whose labels differ from the plain part. This found the prints of 78522.

## Run

```bash
python3 check_labels.py labels.json.xz /path/to/ldraw --missing 79393 78522 6086 27507 3477
python3 reproduce.py labels.json.xz ../pairs-79393
```

## What we learned

Our first check compared labels only with each other: do all studs and sockets of a part fit one 20 LDU grid? It found 79393 and marked 6086, but it has two faults. It marks correct parts that have a free shape, such as an extension wire (58118), and it cannot see a wrong or missing label that is on the grid. The geometry check has neither fault.

## Limits

- It finds candidates, not errors. Window frames such as 57894 are marked because their studs have holes or cuts. 6086 has two more sockets, under its arms, at 5.4. We have not judged these.
- Room for a stud does not prove that the part holds it. The two new places on 3477 are a question, not a proved error. We ask because 27507 has labels at the same places.
- It checks upright studs and sockets only. It does not check height, angled connectors, clips, bars, axles, hinges or fixed connectors.
- An LDraw file can also be wrong or incomplete.
- Coverage: 4,086 of 4,092 plain parts (44,058 sockets and 80,527 studs). 138 parts have at least one clearance under 5.5. `candidates.csv` lists them. We have confirmed three of them (79393, 78522 and 6086). The others are not judged. Many are assemblies with wheels or signals, window frames, and studs with cuts. In all 373 tiles, 79393 is the only one with a socket too close to a wall.
