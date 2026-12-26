# Wiring and first setup: Arduino Mega (master) + ESP32 DevKit V1 (slave)

The **Mega** runs the feeder on its own: sensors, NFC reader, auger, bowl and OLED. It keeps working if WiFi is down.
The **ESP32** is the WiFi side: web page, event log, clock. It talks to the Mega over one serial link.

Almost everything connects through the **controller PCB** (`output/pcb_v9`, 153 × 56 mm): the ESP32
and the A4988 plug into female headers on it, power comes in on screw terminals along its top edge, and every sensor
and Mega cable plugs into the one row of male headers along its bottom edge. The tables below give the board connector
for each wire.

```
                 12 V 2 A adapter
                        |
                   rocker switch
                        |
                 PCB J1 "12V IN"  ----+---> A4988 VMOT (+ C1 100 uF on the PCB)
                                      |
             J2 -> MP1584 #1 IN       J4 -> MP1584 #2 IN       J11 -> MP1584 #3 IN
                  |                        |                         |
             #1 OUT 5 V -> PCB J9     #2 OUT 5 V -> Mega 5V pin  #3 OUT 5 V -> PCB J3
                  |                   (wired direct, not          |
             ESP32 VIN only            through the PCB)          HX711 x2, PN532, OLED, VL53L0X,
                                                                 A4988 VDD (+ C2 100 uF)

   Mega TX1 (18) --[R1 2.2k]--+--> ESP32 GPIO16 (RX2)      ESP32 GPIO17 (TX2) ---> Mega RX1 (19)
                              |
                      [R2 2.2k + R3 2.2k]
                              |
                             GND                            All GNDs joined.
```

## Power

Three **MP1584EN fixed 5 V** buck modules, one per load, so a motor or sensor glitch can't reset the ESP32 or the Mega.

| From | To | Notes |
|---|---|---|
| 12 V jack, through the rocker switch | PCB **J1** (12V IN) | The PCB feeds A4988 **VMOT** (with C1, 100 µF) and the three 12 V outputs J2, J4, J11. |
| PCB **J2** / **J4** / **J11** | MP1584 #1 / #2 / #3 **IN+ / IN−** | Check the IN/OUT and +/− markings on each module: reversed 12 V destroys it. |
| MP1584 #1 **OUT** | PCB **J9** (ESP32 5V) | Feeds only the ESP32 VIN. |
| MP1584 #2 **OUT** | Mega **5V** and **GND** pins (wired direct) | The Mega gets 5 V on its 5V pin, **not** 12 V on VIN. |
| MP1584 #3 **OUT** | PCB **J3** (DEVICES 5V) | HX711 ×2, PN532, OLED, VL53L0X and A4988 VDD, all through the PCB (C2, 100 µF). |
| GND | everything | One common ground: every terminal's − pad is GND. |

**Measure every MP1584 before connecting it:** power it from 12 V alone, its output must read **4.9–5.1 V**.
Feeding the Mega's 5V pin bypasses its regulator, so more than 5.5 V there kills the Mega.
**Don't plug the Mega's USB in while 12 V is on and MP1584 #2 is connected** (two 5 V sources): unplug the Mega 5V wire
to program it, or program with the 12 V off.

## Arduino Mega 2560 pins

| Mega pin | Goes to | Notes |
|---|---|---|
| 22 | HX711 #1 (platform, 10 kg cell) **DT** | Mega pins 22–25 → PCB **J5** → J10 (platform) and J13 (bowl). |
| 23 | HX711 #1 **SCK** | |
| 24 | HX711 #2 (bowl, 1 kg cell) **DT** | |
| 25 | HX711 #2 **SCK** | |
| 26 | A4988 **STEP** | Mega pins 28, 26, 27 → PCB **J14** → the A4988 socket. |
| 27 | A4988 **DIR** | Wrong direction? Set `AUGER_INVERT = true` or swap one coil pair. |
| 28 | A4988 **EN** | LOW = motor on. The firmware turns it off between meals. |
| 29 | VL53L0X **XSHUT** | Optional, not on the PCB: leave it unconnected (the sensor runs with XSHUT open). |
| 16 (TX2) | PN532 **RXD** (the pin marked SCL/RXD) | NFC reader, HSU (serial) mode, 115200 baud. Mega pins 16–21 → PCB **J6**; the reader plugs into **J7**. |
| 17 (RX2) | PN532 **TXD** (the pin marked SDA/TXD) | |
| 18 (TX1) | R1 2.2 kΩ, then ESP32 **GPIO16**; R2 + R3 (2 × 2.2 kΩ) from GPIO16 to GND | 5 V to 3.3 V divider, on the PCB (3.33 V at the ESP32). |
| 19 (RX1) | ESP32 **GPIO17** | Direct. The Mega reads 3.3 V as HIGH. |
| 20 (SDA) | OLED **SDA**, VL53L0X **SDA** | I2C. OLED address 0x3C, VL53L0X 0x29. Both plug into PCB **J8** (two sets of SCL/SDA/5V/GND). |
| 21 (SCL) | OLED **SCL**, VL53L0X **SCL** | |
| 5V | MP1584 #2 OUT+ (direct wire) | Not VIN. |
| GND | MP1584 #2 OUT− and common ground | |

## PN532 NFC reader

The reader reads 13.56 MHz tags: NTAG213/215/216, MIFARE Classic and Ultralight, and the FM1108 key tags.
It can't read 125 kHz tags or implanted pet microchips.

- **Set both mode switches to OFF (0 0)**, which selects HSU (serial) mode. Change the switches only with the power off.
- Use the 4-pin header: GND, VCC (5 V), TXD → Mega 17, RXD → Mega 16, through PCB **J7** (labelled 5V G TX RX). Solder the wires or a right-angle header on the
  **underside**. The board's parts side faces up, toward the cat.
- Mounting: the board lies flat under the front of the bowl shelf, in `nfc_holder`. Two `nfc_clips` hold opposite corners.
  Two **M3 × 16** screws go up through each clip and the holder into the bosses on top of the shelf.
  The holder leaves 5 mm above the board for the mode switch (4.5 mm tall), so set the switches before fitting it.
  Fit it before the shelf goes into the cabinet. The wires leave through the notch at the back of the holder and run to the bay.
- The boot message and `STATUS` show `"nfc":"ok"` when the Mega can talk to the reader. If it says `missing`, check the switches and swap TXD/RXD.

## HX711 and load cells

Each 4-wire cell goes to its HX711 the same way: **red E+, black E−, white A−, green A+**.
If a reading goes down when you add weight, swap A− and A+ (white and green).

- Platform: 10 kg cell → HX711 #1 → PCB **J10** (5V G CK DT) → Mega 22/23.
- Bowl: 1 kg cell → HX711 #2 → PCB **J13** (CK DT G 5V) → Mega 24/25.

## A4988 stepper driver

| A4988 pin | Connect |
|---|---|
| MS1, MS2 | 5 V (1/8 microstep, which the firmware expects), wired on the PCB. MS3 is left open: the module's pull-down holds it low. |
| RESET ↔ SLEEP | Joined on the PCB. |
| 1A 1B 2A 2B | The NEMA 17's two coils, through PCB **J12** (JST-XH, labelled 1B 1A 2A 2B). Find a coil pair with a multimeter: about 2–4 Ω between them. |
| VMOT / GND | 12 V / GND, on the PCB (C1 100 µF next to it). |
| VDD / GND | 5 V devices rail (MP1584 #3) / GND, on the PCB |

**Set the current limit before you run the motor.** Read the sense resistors on the board (R100 = 0.1 Ω, R068 = 0.068 Ω), then:
`Vref = current × 8 × R`. For about 0.8 A: **0.64 V** with R100, **0.44 V** with R068.
Measure between the trim pot and GND, with 12 V on and the motor disconnected. The A4988 sits in female headers on the
PCB, turned round: **VMOT at the top-left** - match the pin labels printed next to the socket. Never plug or unplug the motor while VMOT is on.

## ESP32 DevKit V1 (30-pin)

| ESP32 pin | Goes to |
|---|---|
| VIN | MP1584 #1 only (PCB J9) |
| GND | common ground |
| GPIO16 (RX2) | middle of the divider (Mega TX1 → R1 2.2 kΩ → **here** → R2 + R3 4.4 kΩ → GND), on the PCB |
| GPIO17 (TX2) | Mega RX1 (19) |
| GPIO2 | on-board blue LED: blinks while WiFi connects, steady when connected |

## Where things sit in the bay

The electronics bay is 195 × 135 mm. The Mega's USB-B port and the ESP32's micro-USB both face slots in the **left wall**,
so both boards can be programmed with the lid on.

| Part | Mounting |
|---|---|
| Mega 2560 | Front left, 6 printed standoffs, M3 × 8 screws |
| Controller PCB (ESP32 + A4988 in female headers) | Behind the Mega, 4 printed standoffs, M3 × 8 screws. Screw terminals toward the back wall, signal headers toward the Mega, ESP32 USB end at the left wall. Fit it before the Mega. |
| PN532 NFC | Not in the bay: under the front of the bowl shelf (`nfc_holder` + `nfc_clips`). |
| HX711 ×2 | Right side, on standoffs: platform board beside the GX16 socket, bowl board in front of the 12 V jack |
| MP1584EN ×3 | Front right, on foam tape on the floor |

Tallest part: the A4988 heatsink, about 8 mm under the lid. If you plug Dupont wires into the top of the Mega's headers,
bend them flat straight away (about 5 mm to the lid), or solder the wires to the header pins under the Mega instead.

## Software

1. Arduino IDE, **Mega**: board "Arduino Mega or Mega 2560". Libraries (Library Manager): **VL53L0X** by Pololu, **Adafruit PN532**, **Adafruit SSD1306**, **Adafruit GFX**. Upload `firmware/mega_master/mega_master.ino`.
2. **ESP32**: install the "esp32 by Espressif" boards package (3.x). Board "ESP32 Dev Module". No extra libraries.
   Copy `firmware/esp32_slave/secrets.example.h` to `secrets.h` in the same folder and fill in your WiFi, a web password and your time zone. `secrets.h` is git-ignored.
   Upload `firmware/esp32_slave/esp32_slave.ino`.
3. The address, for example `http://192.168.1.50`, appears on the feeder's own screen while it is idle. `http://catfeeder.local` also works on most computers and phones.
   The ESP32 only uses the WiFi in `secrets.h` (2.4 GHz). It has no network of its own and keeps trying until it is connected; the feeder keeps feeding meanwhile.

Both boards print the same JSON events on USB at 115200, so you can test the Mega alone from its serial monitor.

## First-time setup (web page or Mega serial monitor)

1. **Tare**: empty the bowl and the platform, then press *Tare bowl* and *Tare platform*, or send `TARE BOWL` and `TARE PLAT`.
2. **Calibrate the bowl**: put a known weight in the bowl (for example a 200 g bag of rice you weighed on a kitchen scale), then send `CAL BOWL 200`.
3. **Calibrate the platform**: put something heavier on the platform (for example a 2000 g water bottle), then send `CAL PLAT 2000`.
   Calibration is saved in EEPROM. The bowl and platform are re-zeroed at every boot, so start with both empty.
4. **Test the auger**: *Feed now* 10 g, or `FEED 10`. Check that it turns the right way and that the bowl stops near 10 g.
5. **Add each cat**: the cat stands on the platform and touches its tag on the reader. Once it stands still, the feeder saves the tag and the weight and names it, for example `Cat_E580`. Press *Edit* on the web page to rename it, or send
   `SETCAT 04A1B2C3D4E580 Luna 60`, where 60 means overweight above 6.0 kg.
   **The amounts are guidelines only. Check them with your vet** for your food's calories and your cat's needs.
6. `DELCAT <tag>` removes a cat. `CATS` lists them. `STATUS` shows live readings.

## How a meal works

1. The VL53L0X sees something closer than 40 cm in front of the window, and the OLED wakes.
2. The feeder waits for the tag. Without a tag nothing is dispensed.
3. The platform weighs the cat from the moment it steps on (steady for 0.8 s is enough), so the weight is usually ready when the tag is touched. If not, it waits up to 3 s. The weight is saved and shown on the web page. If the cat won't stand still, the last saved weight is used.
4. Food per day comes from the weight, with the values in between interpolated:

   | Cat | 1 kg | 2 kg | 3 kg | 4 kg | 5 kg | 6 kg | Overweight |
   |---|---|---|---|---|---|---|---|
   | Per day | 13 g | 21 g | 29 g | 36 g | 42 g | 48 g | 36 g |

   It is split into 3 meals, released at 7:00, 13:00 and 19:00. A missed meal can be collected later the same day, at least 2 hours after the one before. If a serving runs over or under, the next one corrects it.
   The table, the hours and the overweight amount are constants under "feeding plan" in `mega_master.ino`.
5. The auger turns in half turns until the bowl gains the portion. If 4 half turns add no weight, it backs off to clear a jam. After 3 jams it stops and logs `no_food_or_jam`.
6. When the cat has been away more than 55 cm for 4 s, the feeder logs `ate` with the grams eaten.

"Fed today" resets at local midnight and survives a restart. The ESP32 gets the time from the internet (NTP) and sends `DAY` to the Mega. Without a clock the Mega counts 24-hour periods from boot and leaves 5 hours between meals.

The ESP32 saves each cat's weight, meals, food given and food eaten per day in its flash memory. The web page shows this daily log and offers it as a CSV file.
