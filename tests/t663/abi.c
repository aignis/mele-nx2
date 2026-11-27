#include <switch.h>
#include <stddef.h>
#include "ouncevk_channel_tap.h"
_Static_assert(sizeof(NvNotification)==16,"notification size");
_Static_assert(offsetof(NvNotification,info32)==8,"class offset");
_Static_assert(offsetof(NvNotification,status)==14,"status offset");
_Static_assert(sizeof(NvError)==128,"raw error size");
_Static_assert(NvNotificationType_FifoErrorMmuErrFlt==31,"mmu class");
_Static_assert(NvNotificationType_GrErrorSwNotify==13,"gr class");
_Static_assert(sizeof(((LoChannelError*)0)->errorInfo)==sizeof(NvError),"raw copy");
