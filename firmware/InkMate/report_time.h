#pragma once
#include <stdint.h>
#include <string_view>

namespace reportTime {
constexpr int pairValue(std::string_view s) {
  return s[0] >= '0' && s[0] <= '9' && s[1] >= '0' && s[1] <= '9'
    ? (s[0]-'0')*10 + s[1]-'0' : -1;
}

// Node sends an HTTP Date in GMT. Five-minute boundaries coincide in Taipei.
constexpr uint32_t nextDelay(std::string_view date, uint32_t fallback) {
  if (date.size()!=29 || date.substr(25)!=" GMT" || date[19]!=':' || date[22]!=':')
    return fallback;
  const int hour=pairValue(date.substr(17,2));
  const int minute=pairValue(date.substr(20,2));
  const int second=pairValue(date.substr(23,2));
  if (hour<0 || hour>23 || minute<0 || minute>59 || second<0 || second>59)
    return fallback;
  // Schedule from receipt, rounding up so the station has crossed the boundary.
  return fallback - ((minute*60U+second)*1000U % fallback);
}
}
