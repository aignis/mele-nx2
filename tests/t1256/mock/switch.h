#include <stdint.h>
typedef uint32_t Handle;typedef uint32_t Result;typedef uint64_t u64;
#define R_FAILED(x) ((x)!=0)
#define R_SUCCEEDED(x) ((x)==0)
#define InfoType_ThreadTickCount 25
#define TickCountInfo_Total UINT64_MAX
Result svcGetThreadId(u64 *,Handle);
Result svcGetInfo(u64 *,unsigned,Handle,u64);
u64 armGetSystemTickFreq(void);
