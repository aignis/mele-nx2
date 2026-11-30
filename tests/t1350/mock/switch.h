#pragma once
#include <stdint.h>
typedef uint32_t Result;typedef uint32_t u32;typedef enum {PcvModuleId_CpuBus,PcvModuleId_GPU,PcvModuleId_EMC}PcvModuleId;typedef enum {PcvModule_CpuBus,PcvModule_GPU,PcvModule_EMC}PcvModule;typedef struct {unsigned id;}ClkrstSession;
typedef enum {ApmCpuBoostMode_Normal=0,ApmCpuBoostMode_FastLoad=1,ApmCpuBoostMode_Type2=2}ApmCpuBoostMode;
enum {AppletOperationMode_Console=1};
#define R_SUCCEEDED(x) ((x)==0)
#define R_FAILED(x) ((x)!=0)
uint64_t armGetSystemTick(void);uint64_t armTicksToNs(uint64_t);Result clkrstInitialize(void);void clkrstExit(void);Result clkrstOpenSession(ClkrstSession*,PcvModuleId,unsigned);Result clkrstGetClockRate(ClkrstSession*,u32*);void clkrstCloseSession(ClkrstSession*);Result pcvInitialize(void);void pcvExit(void);Result pcvGetClockRate(PcvModule,u32*);Result appletInitialize(void);Result appletSetCpuBoostMode(ApmCpuBoostMode);unsigned appletGetOperationMode(void);
