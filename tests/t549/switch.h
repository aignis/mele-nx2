#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef uint32_t Result;
typedef int32_t s32;
typedef uint32_t HidNpadIdType;
typedef uint32_t HidNpadStyleTag;
#define R_SUCCEEDED(r) ((r) == 0)
#define R_FAILED(r) ((r) != 0)
enum { HidNpadStyleTag_NpadFullKey=1, HidNpadStyleTag_NpadHandheld=2,
 HidNpadStyleTag_NpadJoyDual=4, HidNpadStyleTag_NpadJoyLeft=8,
 HidNpadStyleTag_NpadJoyRight=16, HidNpadStyleTag_NpadGc=32 };
enum { HidVibrationDeviceType_Unknown=0, HidVibrationDeviceType_LinearResonantActuator=1,
 HidVibrationDeviceType_GcErm=2 };
typedef enum { HidVibrationGcErmCommand_Stop=0, HidVibrationGcErmCommand_Start=1,
 HidVibrationGcErmCommand_StopHard=2 } HidVibrationGcErmCommand;
typedef union { uint32_t type_value; } HidVibrationDeviceHandle;
typedef struct { uint32_t type, position; } HidVibrationDeviceInfo;
typedef struct { float amp_low, freq_low, amp_high, freq_high; } HidVibrationValue;
Result hidInitializeVibrationDevices(HidVibrationDeviceHandle*,s32,HidNpadIdType,HidNpadStyleTag);
Result hidGetVibrationDeviceInfo(HidVibrationDeviceHandle,HidVibrationDeviceInfo*);
Result hidIsVibrationDeviceMounted(HidVibrationDeviceHandle,bool*);
Result hidSendVibrationValue(HidVibrationDeviceHandle,const HidVibrationValue*);
Result hidSendVibrationGcErmCommand(HidVibrationDeviceHandle,HidVibrationGcErmCommand);
