#include "InkMate/report_time.h"
using reportTime::nextDelay;
static_assert(nextDelay("Thu, 31 Dec 2026 08:14:14 GMT",300000)==46000);
static_assert(nextDelay("Thu, 31 Dec 2026 08:15:00 GMT",300000)==300000);
static_assert(nextDelay("Thu, 31 Dec 2026 08:29:59 GMT",300000)==1000);
static_assert(nextDelay("Thu, 31 Dec 2026 08:44:59 GMT",300000)==1000);
static_assert(nextDelay("Thu, 31 Dec 2026 08:59:30 GMT",300000)==30000);
static_assert(nextDelay("Thu, 31 Dec 2026 15:59:59 GMT",300000)==1000);
static_assert(nextDelay("Thu, 31 Dec 2026 23:59:59 GMT",300000)==1000);
static_assert(nextDelay("Thu, 31 Dec 2026 08:61:14 GMT",300000)==300000);
static_assert(nextDelay("Thu, 31 Dec 2026 08:xx:14 GMT",300000)==300000);
static_assert(nextDelay("",300000)==300000);
