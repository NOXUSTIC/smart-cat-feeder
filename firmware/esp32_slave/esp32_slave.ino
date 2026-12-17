/*
  Smart Cat Feeder - ESP32 DevKit V1 (SLAVE)
  ==========================================
  WiFi side of the feeder. The Arduino Mega does all the feeding; this board:
    - shows a web page (http://catfeeder.local or the IP on the serial monitor): live status, the event log,
      manual feed, tare / calibrate, and the cat list (add / edit / delete)
    - keeps the last 60 events (fed, ate, skip, unknown tag ...) with the time they happened
    - sends the Mega the local day number from NTP, so "fed today" resets at midnight
    - falls back to its own network "CatFeeder" if your WiFi can't be reached

  Board: "ESP32 Dev Module" (esp32 core 3.x). No extra libraries.
  Setup: copy secrets.example.h to secrets.h and fill it in.
  Link: Serial2, RX2 = GPIO16 (from Mega TX1 18 through the PCB divider: 2.2k in series, 2 x 2.2k to GND = 3.3 V), TX2 = GPIO17 (to Mega RX1 19), 115200.
*/
#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <time.h>
#include "secrets.h"

const int PIN_MEGA_RX = 16, PIN_MEGA_TX = 17, PIN_LED = 2;
HardwareSerial &MEGA = Serial2;
WebServer server(80);

String lastStatus = "{}";
String lastCats = "{\"t\":\"cats\",\"cats\":[]}";
String lastUnknownTag = "";
const int LOG_N = 60;
String logLines[LOG_N];
int logHead = 0, logCount = 0;
bool apMode = false;
uint32_t lastDaySentMs = 0, lastPollMs = 0;

// ------------------------------------------------------------------ helpers
long daysFromCivil(int y, unsigned m, unsigned d) {       // Howard Hinnant's algorithm
  y -= m <= 2;
  const long era = (y >= 0 ? y : y - 399) / 400;
  const unsigned yoe = (unsigned)(y - era * 400);
  const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
  const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097L + (long)doe - 719468L;
}

String nowText() {
  struct tm t;
  if (!getLocalTime(&t, 0)) return String("t+") + String(millis() / 1000) + "s";
  char b[24];
  strftime(b, sizeof b, "%Y-%m-%d %H:%M:%S", &t);
  return String(b);
}

void sendDay() {
  struct tm t;
  if (!getLocalTime(&t, 0)) return;
  long day = daysFromCivil(t.tm_year + 1900, t.tm_mon + 1, t.tm_mday);
  long sec = t.tm_hour * 3600L + t.tm_min * 60L + t.tm_sec;
  MEGA.printf("DAY %ld %ld\n", day, sec);
  lastDaySentMs = millis();
}

void addLog(const String &line) {
  String rec = "{\"time\":\"" + nowText() + "\",\"ev\":" + line + "}";
  logLines[logHead] = rec;
  logHead = (logHead + 1) % LOG_N;
  if (logCount < LOG_N) logCount++;
}

// one JSON object per line from the Mega
String megaBuf;
void pollMega() {
  while (MEGA.available()) {
    char c = MEGA.read();
    if (c == '\r') continue;
    if (c != '\n') { if (megaBuf.length() < 600) megaBuf += c; continue; }
    String line = megaBuf; megaBuf = "";
    line.trim();
    if (!line.startsWith("{") || !line.endsWith("}")) continue;
    Serial.println(line);
    if (line.indexOf("\"t\":\"status\"") > 0) { lastStatus = line; continue; }
    if (line.indexOf("\"t\":\"cats\"") > 0) { lastCats = line; continue; }
    if (line.indexOf("\"t\":\"unknown_tag\"") > 0) {
      int a = line.indexOf("\"tag\":\"");
      int b = a > 0 ? line.indexOf('"', a + 7) : -1;
      if (b > a && b - (a + 7) <= 14) lastUnknownTag = line.substring(a + 7, b);
    }
    if (line.indexOf("\"t\":\"boot\"") > 0) { sendDay(); MEGA.print("CATS\n"); }
    addLog(line);
  }
}

bool authed() {
  if (strlen(WEB_PASS) == 0) return true;
  if (server.authenticate(WEB_USER, WEB_PASS)) return true;
  server.requestAuthentication();
  return false;
}

// ------------------------------------------------------------------ web page
const char PAGE[] PROGMEM = R"HTML(<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Cat Feeder</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#f4f1ec;color:#222}
header{background:#d9734a;color:#fff;padding:12px 16px;font-size:20px;font-weight:600}
main{max-width:860px;margin:auto;padding:12px}
section{background:#fff;border-radius:10px;padding:12px 14px;margin:10px 0;box-shadow:0 1px 3px #0002}
h2{font-size:16px;margin:0 0 8px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px}
.k{font-size:12px;color:#777}.v{font-size:20px;font-weight:600}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:5px;border-bottom:1px solid #eee;text-align:left}
input{padding:6px;width:90px}button{padding:6px 10px;margin:2px;border:0;border-radius:6px;background:#4a6fa5;color:#fff;cursor:pointer}
button.d{background:#b04a3a}#log{max-height:320px;overflow:auto;font-size:13px}
.note{font-size:12px;color:#777}
</style></head><body><header>Smart Cat Feeder</header><main>
<section><h2>Now</h2><div class="grid" id="st"></div></section>
<section><h2>Actions</h2>
Feed <input id="fg" type="number" value="10" min="1" max="40"> g <button onclick="cmd('FEED '+v('fg'))">Feed now</button><br>
<button onclick="cmd('TARE BOWL')">Tare bowl (empty)</button>
<button onclick="cmd('TARE PLAT')">Tare platform (empty)</button><br>
Calibrate: put a known weight on, then
<select id="cs"><option>BOWL</option><option>PLAT</option></select>
<input id="cw" type="number" value="200"> g <button onclick="cmd('CAL '+v('cs')+' '+v('cw'))">Calibrate</button>
</section>
<section><h2>Cats</h2><table id="cats"></table>
<p class="note">Tag = the NFC tag ID (8 or 14 characters) shown for an unknown tag. g/kg = food per kg of cat per meal.
Amounts are guidelines only: set them with your vet.</p>
Tag <input id="ct" style="width:150px"> Name <input id="cn"> g/kg <input id="cg" value="4.0">
max/day <input id="cm" value="60"> gap min <input id="cp" value="120">
<button onclick="saveCat()">Save cat</button></section>
<section><h2>Log</h2><div id="log"></div></section>
</main><script>
const v=id=>document.getElementById(id).value.trim();
async function cmd(c){await fetch('/api/cmd',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:'c='+encodeURIComponent(c)});setTimeout(load,800);}
function saveCat(){const g=Math.round(parseFloat(v('cg'))*10);
 cmd(['SETCAT',v('ct'),v('cn').replace(/\s+/g,'_'),g,v('cm'),v('cp')].join(' '));}
function cell(tr,t){const td=document.createElement('td');td.textContent=t;tr.appendChild(td);return td;}
async function load(){
 const s=await (await fetch('/api/status')).json();
 const st=document.getElementById('st');st.innerHTML='';
 const m=s.mega||{};
 [['State',m.state],['Distance',m.dist_mm+' mm'],['Platform',m.plat_g+' g'],['Bowl',m.bowl_g+' g'],
  ['ToF / OLED / NFC',(m.tof||'?')+' / '+(m.oled||'?')+' / '+(m.nfc||'?')],['WiFi',s.wifi],['Time',s.time]].forEach(([k,x])=>{
  const d=document.createElement('div');d.innerHTML='<div class="k"></div><div class="v"></div>';
  d.children[0].textContent=k;d.children[1].textContent=x===undefined?'-':x;st.appendChild(d);});
 if(s.unknown_tag&&!v('ct'))document.getElementById('ct').value=s.unknown_tag;
 const c=await (await fetch('/api/cats')).json();const t=document.getElementById('cats');t.innerHTML='';
 const h=t.insertRow();['Tag','Name','g/kg','Max/day','Gap','Last kg','Today',''].forEach(x=>cell(h,x));
 (c.cats||[]).forEach(k=>{const r=t.insertRow();[k.tag,k.name,k.g_per_kg,k.max_daily_g+' g',k.min_gap_min+' min',
  k.last_kg,k.fed_today_g+' g'].forEach(x=>cell(r,x));const b=document.createElement('button');b.className='d';
  b.textContent='Delete';b.onclick=()=>{if(confirm('Delete '+k.name+'?'))cmd('DELCAT '+k.tag)};cell(r,'').appendChild(b);});
 const l=await (await fetch('/api/log')).json();const lg=document.getElementById('log');lg.innerHTML='';
 l.reverse().forEach(e=>{const d=document.createElement('div');const ev=e.ev||{};let txt=e.time+'  '+ev.t;
  if(ev.name)txt+='  '+ev.name;if(ev.served_g!==undefined)txt+='  served '+ev.served_g+' g';
  if(ev.eaten_g!==undefined)txt+='  ate '+ev.eaten_g+' g';if(ev.cat_kg!==undefined)txt+='  cat '+ev.cat_kg+' kg';
  if(ev.result&&ev.result!=='ok')txt+='  ('+ev.result+')';if(ev.why)txt+='  ('+ev.why+')';
  if(ev.t==='unknown_tag')txt+='  '+ev.tag;if(ev.msg)txt+='  '+ev.msg;d.textContent=txt;lg.appendChild(d);});
}
load();setInterval(load,3000);
</script></body></html>)HTML";

void handleRoot() { if (!authed()) return; server.send_P(200, "text/html", PAGE); }

void handleStatus() {
  if (!authed()) return;
  String wifi = apMode ? String("AP CatFeeder ") + WiFi.softAPIP().toString()
                       : WiFi.isConnected() ? WiFi.localIP().toString() + " (" + WiFi.RSSI() + " dBm)" : String("down");
  String j = "{\"mega\":" + lastStatus + ",\"wifi\":\"" + wifi + "\",\"time\":\"" + nowText() +
             "\",\"unknown_tag\":\"" + lastUnknownTag + "\"}";
  server.send(200, "application/json", j);
}

void handleCats() {
  if (!authed()) return;
  server.send(200, "application/json", lastCats);
}

void handleLog() {
  if (!authed()) return;
  String j = "[";
  for (int i = 0; i < logCount; i++) {
    int k = (logHead - logCount + i + LOG_N) % LOG_N;
    if (i) j += ",";
    j += logLines[k];
  }
  j += "]";
  server.send(200, "application/json", j);
}

// Only these commands are passed to the Mega; anything else is refused.
bool allowed(const String &c) {
  static const char *ok[] = {"PING", "STATUS", "CATS", "FEED ", "TARE ", "CAL ", "SETCAT ", "DELCAT "};
  for (const char *p : ok) if (c.startsWith(p) || c == String(p)) return true;
  return false;
}

void handleCmd() {
  if (!authed()) return;
  String c = server.arg("c");
  c.trim();
  for (size_t i = 0; i < c.length(); i++) if (c[i] < 32 || c[i] > 126) { server.send(400, "text/plain", "bad characters"); return; }
  if (c.length() == 0 || c.length() > 90 || !allowed(c)) { server.send(400, "text/plain", "command not allowed"); return; }
  MEGA.print(c); MEGA.print('\n');
  addLog("{\"t\":\"web_cmd\",\"msg\":\"" + c + "\"}");
  server.send(200, "text/plain", "sent");
}

// ------------------------------------------------------------------ setup / loop
void startWifi() {
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("catfeeder");
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  uint32_t t0 = millis();
  while (!WiFi.isConnected() && millis() - t0 < 20000) { delay(250); digitalWrite(PIN_LED, !digitalRead(PIN_LED)); }
  if (WiFi.isConnected()) {
    Serial.printf("WiFi OK: http://%s  (or http://catfeeder.local)\n", WiFi.localIP().toString().c_str());
    configTzTime(TZ_INFO, "pool.ntp.org", "time.nist.gov");
  } else {
    apMode = true;
    WiFi.mode(WIFI_AP);
    WiFi.softAP("CatFeeder", AP_PASS);
    Serial.printf("WiFi failed - own network \"CatFeeder\": http://%s\n", WiFi.softAPIP().toString().c_str());
  }
  digitalWrite(PIN_LED, WiFi.isConnected() || apMode ? HIGH : LOW);
}

void setup() {
  Serial.begin(115200);
  MEGA.begin(115200, SERIAL_8N1, PIN_MEGA_RX, PIN_MEGA_TX);
  pinMode(PIN_LED, OUTPUT);
  startWifi();
  if (MDNS.begin("catfeeder")) MDNS.addService("http", "tcp", 80);
  server.on("/", handleRoot);
  server.on("/api/status", handleStatus);
  server.on("/api/cats", handleCats);
  server.on("/api/log", handleLog);
  server.on("/api/cmd", HTTP_POST, handleCmd);
  server.begin();
  MEGA.print("CATS\nSTATUS\n");
}

void loop() {
  server.handleClient();
  pollMega();
  uint32_t now = millis();
  if (!apMode && WiFi.isConnected() && (now - lastDaySentMs > 600000UL || lastDaySentMs == 0)) sendDay();
  if (now - lastPollMs > 30000UL) { lastPollMs = now; MEGA.print("CATS\n"); }
  if (!apMode && !WiFi.isConnected()) {               // drop-out: the WiFi stack reconnects on its own
    digitalWrite(PIN_LED, (now / 500) % 2);
  }
}
