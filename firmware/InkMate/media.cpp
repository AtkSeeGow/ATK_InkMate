#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <ESP_I2S.h>
#include "settings.h"
#include "media.h"
#include "src/waveshare/es8311.h"
#include "src/waveshare/EPD_3in97.h"

#include <atomic>
static I2SClass output;
static std::atomic<bool> recording{false};
static SemaphoreHandle_t speakerLock;
static bool ready;
static bool initAudio() {
  speakerLock = xSemaphoreCreateMutex();
  if (!speakerLock) return false;
  pinMode(39,OUTPUT);
  digitalWrite(39,LOW);
  if (!Wire.begin(41,42)) return false;
  auto codec = es8311_create(I2C_NUM_0,ES8311_ADDRRES_0);
  es8311_clock_config_t clk{};
  clk.mclk_from_mclk_pin = true;
  clk.mclk_frequency = 24000 * 256;
  clk.sample_frequency = 24000;
  if (!codec || es8311_init(codec,&clk,ES8311_RESOLUTION_16,ES8311_RESOLUTION_16) != ESP_OK ||
      es8311_voice_volume_set(codec,55,nullptr) != ESP_OK ||
      es8311_microphone_config(codec,false) != ESP_OK ||
      es8311_microphone_gain_set(codec,ES8311_MIC_GAIN_18DB) != ESP_OK) return false;
  output.setPins(14,47,48,21,13);
  return output.begin(I2S_MODE_STD,24000,I2S_DATA_BIT_WIDTH_16BIT,
                      I2S_SLOT_MODE_MONO,I2S_STD_SLOT_LEFT) &&
         i2s_channel_disable(output.rxChan()) == ESP_OK;
}

void setupAudio() {
  ready = initAudio();
  if (!ready) Serial.println("Audio initialization failed");
}

bool startCapture(Clip &clip) {
  if (!ready) return false;
  clip = {(uint8_t *)ps_malloc(maxClipBytes),0};
  if (!clip.data) return false;
  recording = true;
  xSemaphoreTake(speakerLock,portMAX_DELAY);
  digitalWrite(39,LOW);
  xSemaphoreGive(speakerLock);
  if (i2s_channel_enable(output.rxChan()) != ESP_OK) {
    recording = false;
    free(clip.data);
    clip = {};
    return false;
  }
  // Discard queued DMA blocks from the previous press.
  size_t n;
  while (i2s_channel_read(output.rxChan(),clip.data,1024,&n,0) == ESP_OK && n) {}
  return true;
}

bool readCapture(Clip &clip) {
  size_t n = 0;
  size_t count = min((size_t)1024,maxClipBytes-clip.bytes);
  esp_err_t status = i2s_channel_read(output.rxChan(),clip.data+clip.bytes,count,&n,0);
  clip.bytes += n;
  return status == ESP_OK || status == ESP_ERR_TIMEOUT;
}

void stopCapture() {
  i2s_channel_disable(output.rxChan());
  recording = false;
}

static size_t download(const String &path, uint8_t *buffer, size_t limit) {
  WiFiClient client;
  HTTPClient http;
  if (!http.begin(client,String(apiBase) + path)) return 0;
  http.setConnectTimeout(2000);
  http.setTimeout(5000);
  size_t received = 0;
  if (http.GET() == 200) {
    int length = http.getSize();
    if (length > 0 && (size_t)length <= limit) {
      auto &stream = http.getStream();
      stream.setTimeout(5000);
      if (stream.readBytes(buffer,length) == (size_t)length) received = length;
    }
  }
  http.end();
  return received;
}

void playMedia(const Media &job) {
  static String displayed, played;
  constexpr size_t capacity = 24000 * 2 * 30;
  static uint8_t *buffer = (uint8_t *)ps_malloc(capacity);
  if (!buffer) {
    Serial.println("PSRAM allocation failed");
    return;
  }
  if (job.image[0] && displayed != job.image) {
    constexpr size_t bytes = 800 * 480 / 8;
    if (download(String("/image/")+job.image,buffer,bytes) == bytes) {
      DEV_Module_Init();
      EPD_3IN97_Init();
      EPD_3IN97_Display(buffer);
      EPD_3IN97_Sleep();
      displayed = job.image;
    } else Serial.println("Invalid image or download failed");
  }
  if (job.audio[0] && played != job.audio) {
    size_t bytes = download(String("/audio/")+job.audio,buffer,capacity);
    if (!bytes || bytes % 2) {
      Serial.println("Invalid audio or download failed");
      return;
    }
    if (!ready) return;
    while (recording) delay(10);
    xSemaphoreTake(speakerLock,portMAX_DELAY);
    if (!recording) digitalWrite(39,HIGH);
    xSemaphoreGive(speakerLock);
    size_t offset = 0;
    while (offset < bytes && !recording) {
      size_t n = output.write(buffer+offset,min((size_t)960,bytes-offset));
      if (!n) break;
      offset += n;
    }
    if (offset == bytes) played = job.audio;
    delay(150);
    digitalWrite(39,LOW);
  }
}
