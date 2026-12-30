#pragma once
struct WifiProfile { const char *ssid, *password; };
#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "example.h"
#endif
constexpr uint32_t intervalMs = 300000;
