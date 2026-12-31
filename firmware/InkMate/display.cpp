#include "display.h"
#include "screens.h"
#include "src/waveshare/EPD_3in97.h"
#include <miniz.h>

namespace {
TaskHandle_t worker;
SemaphoreHandle_t lock;
Screen stage = Screen::Startup;
bool listening;
uint8_t *artwork, *frame;
uint32_t revision;

template<size_t N>
bool unpack(const uint8_t (&page)[N]) {
  return tinfl_decompress_mem_to_mem(frame,imageBytes,page,N,0) == imageBytes;
}

bool render(Screen screen) {
  switch (screen) {
    case Screen::Startup: return unpack(pageStartup);
    case Screen::Wifi: return unpack(pageWifi);
    case Screen::Service: return unpack(pageService);
    case Screen::Ready: return unpack(pageReady);
    case Screen::Offline: return unpack(pageOffline);
    case Screen::Retry: return unpack(pageRetry);
    case Screen::Listening: return unpack(pageListening);
    case Screen::Artwork: return true;
  }
  return false;
}

// Only this task touches the panel. Coalesce changes during a slow refresh.
void displayTask(void *) {
  DEV_Module_Init();
  Screen previous = Screen::Artwork;
  uint32_t shown = 0;
  for (;;) {
    ulTaskNotifyTake(pdTRUE,portMAX_DELAY);
    xSemaphoreTake(lock,portMAX_DELAY);
    Screen screen = listening ? Screen::Listening : stage;
    uint32_t version = revision;
    bool changed = screen != previous || (screen == Screen::Artwork && shown != version);
    if (changed && screen == Screen::Artwork) memcpy(frame,artwork,imageBytes);
    xSemaphoreGive(lock);
    if (!changed) continue;
    if (!render(screen)) {
      Serial.println("Invalid local screen");
      continue;
    }
    if (screen == Screen::Artwork) {
      EPD_3IN97_Init();
      EPD_3IN97_Display(frame);
    } else {
      EPD_3IN97_Init_Fast();
      EPD_3IN97_Display_Fast(frame);
    }
    EPD_3IN97_Sleep();
    previous = screen;
    shown = version;
  }
}
}

void setupDisplay() {
  artwork = (uint8_t *)ps_malloc(imageBytes);
  frame = (uint8_t *)ps_malloc(imageBytes);
  lock = xSemaphoreCreateMutex();
  if (!artwork || !frame || !lock ||
      xTaskCreate(displayTask,"display",16384,nullptr,1,&worker) != pdPASS) {
    Serial.println("Display unavailable");
    return;
  }
  xTaskNotifyGive(worker);
}

void showStage(Screen next) {
  if (!worker) return;
  xSemaphoreTake(lock,portMAX_DELAY);
  // Keep the last downloaded picture visible across reconnects.
  if (stage != Screen::Artwork) stage = next;
  xSemaphoreGive(lock);
  xTaskNotifyGive(worker);
}

void showRecording(bool active) {
  if (!worker) return;
  xSemaphoreTake(lock,portMAX_DELAY);
  listening = active;
  xSemaphoreGive(lock);
  xTaskNotifyGive(worker);
}

void showArtwork(const uint8_t *image) {
  if (!worker) return;
  xSemaphoreTake(lock,portMAX_DELAY);
  memcpy(artwork,image,imageBytes);
  ++revision;
  stage = Screen::Artwork;
  xSemaphoreGive(lock);
  xTaskNotifyGive(worker);
}
