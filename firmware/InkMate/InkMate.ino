#include <WiFi.h>
#include <HTTPClient.h>
#include "settings.h"
#include "media.h"
#include "display.h"
#include "report_time.h"

struct Button {
  uint8_t pin;
  const char *event;
  bool raw = false, stable = false;
  uint32_t changed = 0;

  bool pressed(uint32_t now) {
    bool down = digitalRead(pin) == LOW;
    if (raw != down) {
      raw = down;
      changed = now;
    }
    if (stable == raw || now - changed < 25) return false;
    stable = raw;
    return stable;
  }
};
Button buttons[] = {{4,"lever_up"}, {5,"lever_press"}, {6,"lever_down"}};
QueueHandle_t events, mediaJobs, uploads;
const char *timerEvent = "timer";

void connectNetwork() {
  showStage(Screen::Wifi);
  static unsigned next = 0;
  for (unsigned i = 0; i < 3; ++i) {
    const WifiProfile &net = networks[next++ % 3];
    if (!net.ssid[0]) continue;
    WiFi.disconnect();
    delay(100);
    WiFi.begin(net.ssid, net.password);
    for (int j = 0; j < 100 && !WiFi.isConnected(); ++j) delay(100);
    if (WiFi.isConnected()) return;
  }
  Serial.println("No Wi-Fi connection. Check secrets.h");
  showStage(Screen::Offline);
  delay(5000);
}

bool postEvent(const char *event, const char *id, const char *device, Clip clip, uint32_t *nextDelay) {
  WiFiClient socket;
  HTTPClient http;
  if (!http.begin(socket, String(apiBase) + (clip.data ? "/voice" : "/events"))) return false;
  http.setConnectTimeout(1500);
  http.setTimeout(2500);
  const char *headers[] = {"X-InkMate-Image","X-InkMate-Audio","Date"};
  http.collectHeaders(headers, 3);
  char body[224];
  snprintf(body,sizeof body,
    R"({"device_id":"%s","event":"%s","event_id":"%s","firmware_version":"0.2.1","wifi_rssi":%d})",
    device,event,id,(int)WiFi.RSSI());
  int code;
  if (clip.data) {
    http.addHeader("Content-Type","application/octet-stream");
    http.addHeader("X-Device-Id", device);
    http.addHeader("X-Event-Id", id);
    code = http.POST(clip.data,clip.bytes);
  } else {
    http.addHeader("Content-Type","application/json");
    code = http.POST(String(body));
  }
  Serial.printf("%s %s HTTP %d\n",id,event,code);
  Media job{};
  if (code == 200) {
    copyId(job.image,http.header(headers[0]));
    copyId(job.audio,http.header(headers[1]));
    if ((job.image[0] || job.audio[0]) && !xQueueSend(mediaJobs,&job,0))
      Serial.println("Media queue full");
  }
  if (nextDelay && code >= 200 && code < 300)
    *nextDelay = reportTime::nextDelay(http.header("Date").c_str(),intervalMs);
  http.end();
  return code >= 200 && code < 300;
}

void uploadTask(void *) {
  char device[20], id[32];
  snprintf(device,sizeof device,"%012llx",ESP.getEfuseMac());
  Clip clip;
  for (;;) {
    if (!xQueueReceive(uploads,&clip,portMAX_DELAY)) continue;
    snprintf(id,sizeof id,"mic-%08lx-%08lx",(unsigned long)esp_random(),(unsigned long)millis());
    bool sent = false;
    for (int i = 0; i < 3 && !sent; ++i) {
      if (i) delay(500*i);
      sent = WiFi.isConnected() && postEvent("voice",id,device,clip,nullptr);
    }
    if (!sent) Serial.println("Voice upload failed, discarding clip");
    free(clip.data);
  }
}

void reportTask(void *) {
  char device[20];
  snprintf(device,sizeof device,"%012llx",ESP.getEfuseMac());
  uint32_t boot = esp_random(), seq = 0;
  uint32_t last = millis(), waitMs = 0;
  for (;;) {
    if (!WiFi.isConnected()) {
      connectNetwork();
      if (WiFi.isConnected())
        showStage(millis() - last >= waitMs ? Screen::Service : Screen::Ready);
      continue;
    }
    const char *event;
    if (millis() - last >= waitMs) {
      event = timerEvent;
    } else if (!xQueueReceive(events,&event,pdMS_TO_TICKS(50))) continue;
    char id[32];
    snprintf(id,sizeof id,"%08lx-%lu",(unsigned long)boot,(unsigned long)++seq);
    bool sent = false;
    for (int attempt = 0; attempt < 3; ++attempt) {
      if (attempt) delay(250 * attempt);
      if (postEvent(event,id,device,{},event == timerEvent ? &waitMs : nullptr)) {
        if (event == timerEvent) {
          last = millis();
          Serial.printf("Next timer in %lu ms\n",(unsigned long)waitMs);
        }
        showStage(Screen::Ready);
        sent = true;
        break;
      }
    }
    if (!sent) {
      Serial.printf("Giving up %s, switching Wi-Fi\n",id);
      showStage(Screen::Retry);
      WiFi.disconnect();
      delay(100);
      // Recheck the API after reconnecting, even if no input is pending.
      waitMs = 0;
      delay(5000);
    }
  }
}

void playTask(void *) {
  Media job;
  for (;;) if (xQueueReceive(mediaJobs,&job,portMAX_DELAY)) playMedia(job);
}

void setup() {
  Serial.begin(115200);
  setupDisplay();
  setupAudio();
  for (auto &b : buttons) pinMode(b.pin,INPUT_PULLUP);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(false);
  events = xQueueCreate(32,sizeof(const char *));
  mediaJobs = xQueueCreate(8,sizeof(Media));
  uploads = xQueueCreate(2,sizeof(Clip));
  if (!events || !mediaJobs || !uploads ||
      xTaskCreate(uploadTask,"upload",8192,nullptr,2,nullptr) != pdPASS ||
      xTaskCreate(reportTask,"report",8192,nullptr,2,nullptr) != pdPASS ||
      xTaskCreate(playTask,"media",12288,nullptr,1,nullptr) != pdPASS) abort();
}

void enqueueEvent(const char *event) {
  if (!xQueueSend(events,&event,0)) Serial.println("Input queue full");
}

void loop() {
  static uint32_t pressedAt;
  static bool held = false, longPress = false;
  static Clip clip{};
  uint32_t now = millis();
  for (auto &b : buttons) {
    if (!b.pressed(now)) continue;
    enqueueEvent(b.event);
    if (b.pin == 5) {
      pressedAt = now;
      held = true;
      longPress = false;
    }
  }
  if (held && !buttons[1].stable) {
    held = false;
    if (!longPress) enqueueEvent("lever_short");
  }
  if (held && !longPress && now - pressedAt >= 600) {
    longPress = true;
    bool started = startCapture(clip);
    if (started) showRecording(true);
    Serial.println(started ? "Recording" : "Microphone unavailable");
  }
  if (clip.data) {
    bool ok = readCapture(clip);
    if (!held || !ok || clip.bytes >= maxClipBytes || now - pressedAt >= 15600) {
      stopCapture();
      showRecording(false);
      Serial.printf("Recorded %u bytes\n",(unsigned)clip.bytes);
      if (!ok || !clip.bytes || !xQueueSend(uploads,&clip,0)) {
        Serial.println("Discarded recording");
        free(clip.data);
      }
      clip = {};
    }
  }
  delay(5);
}
