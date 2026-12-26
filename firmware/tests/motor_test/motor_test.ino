/*
  Motor test - Arduino Mega + A4988 + NEMA 17 (same pins as mega_master).

  Turns the motor 1 turn forward, waits, 1 turn back, waits, and repeats.
  Open Serial Monitor at 115200 to see what it is doing.
  Serial commands: s = stop (motor off), g = go again, f = faster, l = slower.

  Before running: set Vref = 0.64 V with the motor unplugged, then power off, plug the motor in, power on.
  Upload mega_master again when the test is done.
*/
const uint8_t PIN_STEP = 26, PIN_DIR = 27, PIN_EN = 28;   // EN is active LOW
const long STEPS_PER_REV = 200L * 8;                      // 1.8 deg motor, 1/8 microstep (MS1 + MS2 HIGH on the PCB)

unsigned int stepDelayUs = 600;     // half period: 600 us -> about 0.5 turn per second
bool running = true;

void turn(long steps, bool forward) {
  digitalWrite(PIN_DIR, forward ? HIGH : LOW);
  delayMicroseconds(5);
  for (long i = 0; i < steps && running; i++) {
    digitalWrite(PIN_STEP, HIGH); delayMicroseconds(stepDelayUs);
    digitalWrite(PIN_STEP, LOW);  delayMicroseconds(stepDelayUs);
    if ((i & 63) == 0) readSerial();
  }
}

void readSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 's') { running = false; digitalWrite(PIN_EN, HIGH); Serial.println(F("stopped, motor off")); }
    if (c == 'g') { running = true; digitalWrite(PIN_EN, LOW); Serial.println(F("go")); }
    if (c == 'f' && stepDelayUs > 150) { stepDelayUs -= 100; Serial.print(F("faster, delay us = ")); Serial.println(stepDelayUs); }
    if (c == 'l' && stepDelayUs < 3000) { stepDelayUs += 100; Serial.print(F("slower, delay us = ")); Serial.println(stepDelayUs); }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_STEP, OUTPUT); pinMode(PIN_DIR, OUTPUT); pinMode(PIN_EN, OUTPUT);
  digitalWrite(PIN_STEP, LOW);
  digitalWrite(PIN_EN, LOW);                                // driver on
  Serial.println(F("Motor test: 1 turn forward, 1 turn back. s = stop, g = go, f = faster, l = slower"));
}

void loop() {
  readSerial();
  if (!running) return;
  Serial.println(F("forward 1 turn")); turn(STEPS_PER_REV, true);  delay(1000);
  Serial.println(F("back 1 turn"));    turn(STEPS_PER_REV, false); delay(1000);
}
