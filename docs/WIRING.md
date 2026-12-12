# Wiring and first setup: Arduino Mega (master) + ESP32 DevKit V1 (slave)

The **Mega** runs the feeder on its own: sensors, NFC reader, auger, bowl and OLED. It keeps working if WiFi is down.
The **ESP32** is the WiFi side: web page, event log, clock. It talks to the Mega over one serial link.

```
                 12 V 2 A adapter
                        |
                   rocker switch
           +------------+-------------+----------------+
           |            |             |                |
     A4988 VMOT    LM2596 IN     Mega VIN          (100 uF across
     (+100 uF)     set to 5.0 V   (on-board 5 V     VMOT/GND, at
           |            |          regulator)       the A4988)
           |         5 V bus --> ESP32 VIN, HX711 x2, PN532, OLED, VL53L0X, A4988 VDD
           |
      NEMA 17 (auger)

   Mega TX1 (18) --[1k]--+--> ESP32 GPIO16 (RX2)        ESP32 GPIO17 (TX2) ---> Mega RX1 (19)
                         |
                       [2k]
                         |
                        GND                              All GNDs joined.
```

## Power

| From | To | Notes |
|---|---|---|
| 12 V jack, through the rocker switch | A4988 **VMOT**, LM2596 **IN+**, Mega **VIN** | Put a 100 µF (25 V or more) capacitor across VMOT and GND, close to the A4988. |
| LM2596 **OUT+** (5.0 V) | 5 V bus | **Set it to 5.0 V with a multimeter before connecting anything.** |
| 5 V bus | ESP32 **VIN**, both HX711 **VCC**, PN532 **VCC**, OLED **VCC**, VL53L0X **VIN**, A4988 **VDD** | |
| GND | everything | One common ground: adapter, LM2596, Mega, ESP32, A4988, every sensor. |

The Mega is fed from 12 V on VIN, not from the 5 V bus. Its own regulator only has to power the Mega, and you can plug its USB cable in while the 12 V is on.

## Arduino Mega 2560 pins

| Mega pin | Goes to | Notes |
|---|---|---|
| 22 | HX711 #1 (platform, 10 kg cell) **DT** | |
| 23 | HX711 #1 **SCK** | |
| 24 | HX711 #2 (bowl, 1 kg cell) **DT** | |
| 25 | HX711 #2 **SCK** | |
| 26 | A4988 **STEP** | |
| 27 | A4988 **DIR** | Wrong direction? Set `AUGER_INVERT = true` or swap one coil pair. |
| 28 | A4988 **EN** | LOW = motor on. The firmware turns it off between meals. |
| 29 | VL53L0X **XSHUT** | Optional. Leave unconnected if your module has no XSHUT pin. |
| 16 (TX2) | PN532 **RXD** (the pin marked SCL/RXD) | NFC reader, HSU (serial) mode, 115200 baud. |
| 17 (RX2) | PN532 **TXD** (the pin marked SDA/TXD) | |
| 18 (TX1) | 1 kΩ, then ESP32 **GPIO16**. 2 kΩ from GPIO16 to GND | 5 V to 3.3 V divider. **Don't skip it.** |
| 19 (RX1) | ESP32 **GPIO17** | Direct. The Mega reads 3.3 V as HIGH. |
| 20 (SDA) | OLED **SDA**, VL53L0X **SDA** | I2C. OLED address 0x3C, VL53L0X 0x29. |
| 21 (SCL) | OLED **SCL**, VL53L0X **SCL** | |
| VIN | 12 V after the switch | |
| GND | common ground | |

## PN532 NFC reader

The reader reads 13.56 MHz tags: NTAG213/215/216, MIFARE Classic and Ultralight, and the FM1108 key tags.
It can't read 125 kHz tags or implanted pet microchips.

- **Set both mode switches to OFF (0 0)**, which selects HSU (serial) mode. Change the switches only with the power off.
- Use the 4-pin header: GND, VCC (5 V bus), TXD → Mega 17, RXD → Mega 16. Solder the wires or a right-angle header on the
  **underside**. The board's parts side faces up, toward the cat.
- Mounting: the board lies flat under the front of the bowl shelf, in `nfc_holder`. Two `nfc_clips` hold opposite corners.
  Two **M3 × 12** screws go up through each clip and the holder into the bosses on top of the shelf.
  Fit it before the shelf goes into the cabinet. The wires leave through the notch at the back of the holder and run to the bay.
- The boot message and `STATUS` show `"nfc":"ok"` when the Mega can talk to the reader. If it says `missing`, check the switches and swap TXD/RXD.

## HX711 and load cells

Each 4-wire cell goes to its HX711 the same way: **red E+, black E−, white A−, green A+**.
If a reading goes down when you add weight, swap A− and A+ (white and green).

- Platform: 10 kg cell → HX711 #1 → Mega 22/23.
- Bowl: 1 kg cell → HX711 #2 → Mega 24/25.

## A4988 stepper driver

| A4988 pin | Connect |
|---|---|
| MS1, MS2 | 5 V (1/8 microstep, which the firmware expects). MS3 → GND. |
| RESET ↔ SLEEP | Jumper the two together. |
| 1A 1B 2A 2B | The NEMA 17's two coils (find a pair with a multimeter: about 2–4 Ω between them). |
| VMOT / GND | 12 V / GND, with the 100 µF capacitor. |
| VDD / GND | 5 V bus / GND |

**Set the current limit before you run the motor.** Read the sense resistors on the board (R100 = 0.1 Ω, R068 = 0.068 Ω), then:
`Vref = current × 8 × R`. For about 0.8 A: **0.64 V** with R100, **0.44 V** with R068.
Measure between the trim pot and GND, with 12 V on and the motor disconnected. Never plug or unplug the motor while VMOT is on.

## ESP32 DevKit V1 (30-pin)

| ESP32 pin | Goes to |
|---|---|
| VIN | 5 V bus |
| GND | common ground |
| GPIO16 (RX2) | middle of the divider (Mega TX1 → 1 kΩ → **here** → 2 kΩ → GND) |
| GPIO17 (TX2) | Mega RX1 (19) |
| GPIO2 | on-board blue LED: blinks while WiFi connects, steady when connected |

## Where things sit in the bay

The electronics bay is 195 × 135 mm. The Mega's USB-B port faces the left wall slot and the ESP32's micro-USB faces the back wall slot, so both can be programmed with the lid on.

| Part | Mounting |
|---|---|
| Mega 2560 | 6 printed standoffs, M3 screws |
| ESP32 DevKit V1 | `esp32_tray` + `esp32_clips` (pins point down into the tray) |
| PN532 NFC | Not in the bay: under the front of the bowl shelf (`nfc_holder` + `nfc_clips`). The bay space it used to take is free. |
| A4988 | Back right, near the motor cable |
| HX711 ×2 | Middle, platform and bowl |
| LM2596 | Front right |

## Software

1. Arduino IDE, **Mega**: board "Arduino Mega or Mega 2560". Libraries (Library Manager): **VL53L0X** by Pololu, **Adafruit PN532**, **Adafruit SSD1306**, **Adafruit GFX**. Upload `firmware/mega_master/mega_master.ino`.
2. **ESP32**: install the "esp32 by Espressif" boards package (3.x). Board "ESP32 Dev Module". No extra libraries.
   Copy `firmware/esp32_slave/secrets.example.h` to `secrets.h` in the same folder and fill in your WiFi, a web password and your time zone. `secrets.h` is git-ignored.
   Upload `firmware/esp32_slave/esp32_slave.ino`.
3. Open the ESP32's serial monitor (115200). It prints the address, for example `http://192.168.1.50`. `http://catfeeder.local` also works on most computers and phones.
   If it can't join your WiFi, it starts its own network **CatFeeder** (password `AP_PASS` from `secrets.h`). Join it and open `http://192.168.4.1`.

Both boards print the same JSON events on USB at 115200, so you can test the Mega alone from its serial monitor.

## First-time setup (web page or Mega serial monitor)

1. **Tare**: empty the bowl and the platform, then press *Tare bowl* and *Tare platform*, or send `TARE BOWL` and `TARE PLAT`.
2. **Calibrate the bowl**: put a known weight in the bowl (for example a 200 g bag of rice you weighed on a kitchen scale), then send `CAL BOWL 200`.
3. **Calibrate the platform**: put something heavier on the platform (for example a 2000 g water bottle), then send `CAL PLAT 2000`.
   Calibration is saved in EEPROM. The bowl and platform are re-zeroed at every boot, so start with both empty.
4. **Test the auger**: *Feed now* 10 g, or `FEED 10`. Check that it turns the right way and that the bowl stops near 10 g.
5. **Add each cat**: bring the cat's tag to the reader. The log shows `unknown_tag 04A1B2C3D4E580` (14 characters for NTAG tags, 8 for MIFARE Classic and key tags), and the web form fills the tag in for you. Then save the cat:
   `SETCAT 04A1B2C3D4E580 Luna 40 60 120`
   This means 4.0 g of food per kg of cat per meal, at most 60 g a day, and at least 120 minutes between meals.
   **Portion sizes are only placeholders. Set them with your vet** for your food's calories and your cat's needs. The firmware caps any single meal at 40 g.
6. `DELCAT <tag>` removes a cat. `CATS` lists them. `STATUS` shows live readings.

## How a meal works

1. The VL53L0X sees something closer than 40 cm in front of the window, and the OLED wakes.
2. The feeder waits up to 15 s for a known tag. With no tag or an unknown tag, nothing is dispensed.
3. The platform weighs the cat, waiting up to 8 s for 10 readings within 120 g of each other.
4. Portion = weight × g/kg, limited by the cat's daily maximum, the minimum gap since its last meal and the 40 g cap.
5. The auger turns in half turns until the bowl gains the portion. If 4 half turns add no weight, it backs off to clear a jam. After 3 jams it stops and logs `no_food_or_jam`.
6. When the cat has been away more than 55 cm for 8 s, the feeder logs `ate` with the grams eaten.

"Fed today" resets at local midnight. The ESP32 gets the time from the internet (NTP) and sends `DAY` to the Mega. Without WiFi the Mega counts 24-hour periods from boot.
