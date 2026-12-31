#pragma once
#include <Arduino.h>

constexpr size_t imageBytes = 800 * 480 / 8;
enum class Screen { Startup, Wifi, Service, Ready, Offline, Retry, Listening, Artwork };
void setupDisplay();
void showStage(Screen stage);
void showRecording(bool active);
void showArtwork(const uint8_t *image);
