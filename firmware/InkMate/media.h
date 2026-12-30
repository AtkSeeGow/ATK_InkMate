#pragma once
#include <Arduino.h>
struct Media { char image[49], audio[49]; };
inline void copyId(char (&out)[49], const String &id) {
  if (id.length() > 48) return;
  for (char c : id) if (!isalnum((unsigned char)c) && c != '-' && c != '_') return;
  id.toCharArray(out,49);
}
void playMedia(const Media &job);
struct Clip { uint8_t *data; size_t bytes; };
constexpr size_t maxClipBytes = 24000 * 2 * 15;
void setupAudio();
bool startCapture(Clip &clip);
bool readCapture(Clip &clip);
void stopCapture();
