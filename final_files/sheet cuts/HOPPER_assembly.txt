ACRYLIC HOPPER v8 - LASER CUT
=============================
Material: 3 mm CLEAR CAST acrylic (not extruded - cast cuts cleaner and cements better). Kerf 0.12 mm.
Sheets: 1 x 900x600 mm.  Red = cut, blue = engrave (labels, FULL line).
Re-run with your kerf / bed:  python tools/laser_hopper.py --kerf 0.1 --sheet 900x600
Fits the printed v8 cabinet + roof. Outline = cabinet plan (200 x 200, 45-deg corners), 150 mm tall,
about 2.3 L.

PARTS
  W1 wall front                       166.0 x  150.0  qty 1
  W2 wall front-right corner           24.0 x  150.0  qty 1
  W3 wall right side                  171.0 x  150.0  qty 1
  W4 wall back-right corner            17.0 x  150.0  qty 1
  W5 wall back                        176.0 x  150.0  qty 1
  W6 wall back-left corner             17.0 x  150.0  qty 1
  W7 wall left side                   171.0 x  150.0  qty 1
  W8 wall front-left corner            24.0 x  150.0  qty 1
  F1 funnel front                     163.5 x  191.4  qty 1
  F2 funnel front-right corner         54.6 x  195.6  qty 1
  F3 funnel right                     169.8 x  150.0  qty 1
  F4 funnel back-right corner          59.6 x  137.7  qty 1
  F5 funnel back                      173.5 x  125.3  qty 1
  F6 funnel back-left corner           59.6 x  137.7  qty 1
  F7 funnel left                      169.8 x  150.0  qty 1
  F8 funnel front-left corner          54.6 x  195.6  qty 1
  N1 neck long wall                    46.0 x   12.0  qty 2
  N2 neck short wall                   28.0 x   12.0  qty 2
  L1 hopper lid                       200.0 x  200.0  qty 1
  L2 lid locating plate               193.2 x  193.2  qty 1
  L3 handle layer                      60.0 x   17.0  qty 3
  + hopper_adapter.stl (print 1, PETG, upright, no supports)

FUNNEL FACES (deg from horizontal): F1 41, F2 40, F3 56, F4 65, F5 86, F6 65, F7 56, F8 40
Corner seams: 38-60 deg. The front is the shallowest part, the same as the printed hopper.

ASSEMBLY (acrylic cement, e.g. Weld-On 3 / 4 or Tensol 12; peel the film only at the joints)
 1. Walls: stand W1..W8 round the octagon on a flat sheet, labels OUTSIDE and at the bottom. The panels are
    as wide as the outside edges, so their outside corners meet and a small V is left inside each corner.
    Tape them round, cement every corner, then fill the inside Vs with thick cement (e.g. Weld-On 16).
 2. Neck: cement the two N2 between the two N1 -> 28 x 40 inside, 34 x 46 outside, 12 mm tall.
 3. Funnel: tape F1..F8 together on their INSIDE faces (labels up) along the slanted edges (F1, F2, F3 ...
    round the outlet), fold them up so the small ends form the 28 x 40 opening, sit it on the neck and
    cement every seam (thick cement fills the small V gaps). Check the neck sits square under the opening.
 4. Lower the funnel into the walls: its top edge meets the walls 139 mm above the bottom edge
    and the neck's bottom ends 2 mm above the wall bottom (it stands on the adapter plate).
    Cement all round.
 5. Lid: cement L2 centred under L1. Cement the 3 L3 layers face to face (a 9 mm fin), push its two
    tabs into the two slots in the middle of L1 (they stop on L2) and cement from underneath and round.
 6. Cure 48 h, wash with warm soapy water, and run a bead of FOOD-GRADE silicone along the inside funnel
    seams and wall corners so no food gets trapped.
 7. Print hopper_adapter.stl, drop it into the roof slot (it sits on the auger-tube riser), and set the
    hopper on the roof with its neck in the adapter socket. The printed hopper.stl is not needed.