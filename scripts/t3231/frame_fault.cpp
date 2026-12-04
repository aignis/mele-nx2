#include <cstdio>
#include <cstring>
#include <cstdlib>
extern "C" FILE* __real_fopen(const char*,const char*);
extern "C" FILE* __wrap_fopen(const char* path,const char* mode){if(getenv("T3231_FRAME_FULL")&&strstr(path,"frame-cpu-waits.jsonl"))return __real_fopen("/dev/full","w");return __real_fopen(path,mode);}
