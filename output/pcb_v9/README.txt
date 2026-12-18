SMART CAT FEEDER v9 - CONTROLLER PCB (single layer), rev D
============================================================

Board 153 x 56 mm, 1.6 mm FR-4, copper on the BOTTOM only, parts on top. Rev D only changes the
outline (rev C was 145 x 60): the 4 x M3 holes are exactly where they were (135 x 50 mm apart, now
5.75 mm from the left edge, 12.25 mm from the right, 3 mm from the top and bottom), so the board fits
the 4 standoffs already printed in cabinet_lower, with M3 x 10 brass standoffs as before. To make room
at the top edge the screw terminals sit 1.4 mm lower; the tracks along the top and bottom edges moved
in with the edges. The board is linked to a full KiCad schematic.
Checks: schematic ERC 0 errors / 0 warnings; board DRC with schematic parity 0 violations,
0 unconnected pads, 0 footprint errors (board and schematic match part for part, pin for pin).

Layout (rev C, kept in rev D):
  TOP EDGE    = power. All six screw terminals in one row (2-pin 5.08 mm, openings facing out).
  BOTTOM EDGE = signals. Every other connector in one straight row, left to right:
                NFC | MEGA D16-21 | I2C (OLED + ToF) | HX711 PLATFORM | MEGA D22-25 | HX711 BOWL |
                MEGA D26-28 | MOTOR
  The two load cells have separate 4-pin headers. The A4988 is turned 180 degrees (VMOT top-left).
  One wire link, W1, carries 5 V over the four motor traces (normal on a single-layer board).

FILES
  cat_feeder_v9.kicad_pro        KiCad 10 project - open THIS in KiCad (schematic + board together)
  cat_feeder_v9.kicad_sch        schematic (A3, one sheet), linked to the board
  cat_feeder_v9.kicad_pcb        board
  schematic.pdf / schematic.png  the schematic for printing / the report
  cat_feeder.pretty/             project footprints (the board's own single-sided copies, ESP32, A4988)
  cat_feeder.kicad_sym           project symbols (ESP32 DevKit V1, A4988)
  fp-lib-table, sym-lib-table    point KiCad at the two project libraries
  erc.rpt, drc.rpt               the check reports
  gerber/                        Gerbers + drill for a PCB shop: B_Cu, B_Mask, F_Silkscreen, Edge_Cuts, .drl
  gerber_cat_feeder_v9.zip       the same, zipped - upload this to the shop
  toner_transfer_B_Cu_1to1.pdf   for etching at home: print at 100 % (NO "fit to page"), black = copper.
                                 It is drawn as seen from the top: do NOT mirror it for the bottom layer.
                                 Check the printout: the board outline must measure exactly 153 x 56 mm.
  placement_top.pdf              part outlines and labels, for placing parts / as a sticker on top
  images/                        3D renders (top, bottom, angled)

Tell the shop: single-sided (1 copper layer, bottom), 1.6 mm, 1 oz copper, HASL, green mask on the
bottom, white silkscreen on top. Holes: 0.8 / 1.0 / 1.3 mm, 3.2 mm for the M3 holes.

POWER ENTRY - one row of six 2-pin screw terminals, top edge, left to right
  J9   ESP32 5V     <- MP1584 #1 OUT   (feeds ESP32 VIN only)
  J3   DEVICES 5V   <- MP1584 #3 OUT   (A4988 logic, HX711 x 2, PN532, OLED, VL53L0X)
  J1   12V IN       <- 12 V supply     (A4988 motor supply + C1)
  J2   12V>BUCK#1   -> MP1584 #1 IN
  J4   12V>BUCK#2   -> MP1584 #2 IN
  J11  12V>BUCK#3   -> MP1584 #3 IN
  + and - are printed under every pad. All grounds are common.
  MP1584 #2 OUT is wired STRAIGHT to the Arduino Mega 5V pin + GND (not through this board).
  The Mega gets 5 V on its 5V pin, NOT 12 V on VIN.
  The 5 V supplies are 3 x MP1584EN FIXED 5 V buck modules (12 V in, about 2 A each).
  !! Before connecting each module, power it from 12 V alone and MEASURE its output: it must read
     4.9 - 5.1 V. Some "fixed" boards ship adjustable or with an unset solder jumper. Feeding the
     Mega's 5V pin bypasses its regulator: more than 5.5 V there kills the Mega.
  !! Check the IN / OUT and + / - markings on each module - reversed 12 V destroys it.
  !! Do not plug the Mega's USB and the 12 V supply in at the same time while MP1584 #2 is
     connected to the Mega (two 5 V sources fighting). Unplug the Mega 5V wire to program it,
     or program with 12 V off.
  Drawer: the Mega sits 10 mm further back on the v9 drawer tray than before, leaving a 13 mm
  wiring gap between the terminal openings and the Mega. The three MP1584 modules go on foam tape
  on their three marked spots on the tray, to the right of the Mega.

SIGNAL CONNECTORS - bottom edge, one row (every pin labelled; Dupont male-female, male end into the Mega)
  J7   NFC PN532 (HSU mode)  5V G TX RX
  J6   MEGA D16-21           16 17 18 19 20 21   (NFC serial, ESP32 serial, I2C SDA/SCL)
  J8   I2C: OLED + ToF       CL CL DA DA 5V 5V G G   - a shared bus: plug the OLED into one
                             SCL / SDA / 5V / GND pin each and the VL53L0X into the other
  J10  HX711 PLATFORM        5V G CK DT          (CK = SCK = Mega D23, DT = Mega D22)
  J5   MEGA D22-25           22 23 24 25
  J13  HX711 BOWL            CK DT G 5V          (CK = SCK = Mega D25, DT = Mega D24)
  J14  MEGA D26-28           28 26 27            (A4988 EN, STEP, DIR)
  J12  MOTOR (JST-XH 4)      1B 1A 2A 2B         (coil 1 = 1A/1B, coil 2 = 2A/2B)

ASSEMBLY ORDER
  1. Wire link W1 (a bent piece of tinned wire or a 0 ohm resistor, 12.7 mm). 2. Resistors R1 R2 R3 (2.2 k, any way round) - R2 and R3 sit under the ESP32.
  3. Female headers: ESP32 2 x 15 (see below), A4988 2 x 8. 4. Male headers J5 J6 J7 J8 J10 J13 J14,
     JST-XH J12.
  5. The six screw terminals (openings toward the board edge). 6. C1, C2 (stripe = minus; + marked).
  7. Check with a meter: 12V-GND, each 5V-GND: no short. Then plug in the ESP32 (USB end to the left)
     and the A4988 TURNED ROUND: VMOT pin at the top-left, EN at the bottom-left - match the pin
     labels printed next to the sockets (VM G 2B 2A 1A 1B VD G on top, EN M1 M2 M3 RS SL ST DR below).

ESP32 ROW SPACING
  Most ESP32 DevKit V1 30-pin boards have 25.4 mm (1.0 in) between the rows: use the two marked rows.
  Some clones are 22.86 mm (0.9 in): solder the top socket into the "alt row" holes instead.
  Measure yours before soldering.

UNCONNECTED ON PURPOSE
  A4988 GND next to VDD (joined on the module), MS3 (internal pull-down; MS1 + MS2 high = 1/8 step),
  VL53L0X XSHUT and PN532 RST (not needed), unused ESP32 pins.

SCHEMATIC AND BOARD ARE LINKED
  Every footprint carries the ID of its schematic symbol, with the same reference, value and footprint,
  and every pad has the net of its schematic pin. KiCad's Design Rules Checker with "Test for parity
  between PCB and schematic" shows 0 problems. Net names on the schematic labels are the same as on the board (e.g. D18_TX1).
  W1 is drawn as a 0 R link between +5V_DEV_IN (J3, NFC) and +5V_DEV (everything else on the 5 V devices rail).
  To rebuild both from the scripts (KiCad's Python):
    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/pcb_v9.py
    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/sch_v9.py

PARTS ON THE BOARD
  U1   ESP32 DevKit V1 30-pin            in 2 x 15 female headers
  U2   A4988 driver module               in 2 x 8 female headers (+ heatsink)
  R1-R3  2.2 kOhm 1/4 W                  serial divider 5 V -> 3.3 V (R1 series, R2 + R3 to GND)
  C1   100 uF 25 V                       A4988 motor supply (12 V)
  C2   100 uF 25 V                       devices 5 V (MP1584 #3)
  J1 J2 J3 J4 J9 J11   6 x 2-pin screw terminal, 5.08 mm pitch (blue KF301 / Phoenix MKDS type)
  J5 J7 J10 J13  1 x 4 male header   J6 1 x 6   J8 1 x 8   J14 1 x 3
  W1   wire link 12.7 mm (tinned wire or 0 ohm resistor)
  J12  JST-XH 4-pin vertical (B4B-XH-A)
  Off-board: 3 x MP1584EN fixed 5 V modules, 2 x HX711, PN532, OLED, VL53L0X, Arduino Mega.

Source: tools/pcb_v9.py (run with KiCad's Python). Regenerate, then DRC / export with kicad-cli.
