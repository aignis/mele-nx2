#pragma once
#include <stdint.h>
#include <stddef.h>
typedef struct {int unused;} PadState;
enum {HidNpadStyleSet_NpadStandard=1,HidNpadButton_Plus=2};
static inline void consoleInit(void*p){(void)p;}
static inline void consoleUpdate(void*p){(void)p;}
static inline void consoleExit(void*p){(void)p;}
static inline void padConfigureInput(int n,int style){(void)n;(void)style;}
static inline void padInitializeDefault(PadState*p){(void)p;}
static inline void padUpdate(PadState*p){(void)p;}
static inline uint64_t padGetButtonsDown(PadState*p){(void)p;return 0;}
static inline int appletMainLoop(void){return 1;}
