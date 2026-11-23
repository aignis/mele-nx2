// Single SD writer: stdout/stderr use one devoptab callback, never two writable opens.
#define u128 nx_u128
#include <switch.h>
#undef u128
#include <sys/iosupport.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cerrno>
#include "switch_diag.h"
static int log_fd=-1;
static Mutex log_mutex;
static void raw(const char* text,size_t n){
 if(log_fd>=0){size_t pos=0;while(pos<n){auto rc=write(log_fd,text+pos,n-pos);if(rc<0 && errno==EINTR)continue;if(rc<=0)break;pos+=size_t(rc);}if(fsync(log_fd)!=0)svcOutputDebugString("T8B_DIAG fsync failed\n",22);}
 else svcOutputDebugString(text,n);
}
extern "C" int lift_log_fd(){return log_fd;}
extern "C" void t8b_diag_mark(const char* text){mutexLock(&log_mutex);raw(text,std::strlen(text));raw("\n",1);mutexUnlock(&log_mutex);}
extern "C" void t8b_diag_printf(const char* fmt,...){char b[2048];va_list args;va_start(args,fmt);int n=vsnprintf(b,sizeof b,fmt,args);va_end(args);if(n<0)return;mutexLock(&log_mutex);raw(b,size_t(n)<sizeof b?size_t(n):sizeof b-1);mutexUnlock(&log_mutex);}
static ssize_t stream_write(struct _reent*,void*,const char* p,size_t n){mutexLock(&log_mutex);raw(p,n);mutexUnlock(&log_mutex);return ssize_t(n);}
static devoptab_t log_device={.name="t8b-diag",.write_r=stream_write};
extern "C" void t8b_diag_init(){
 // First operation in main; mkdir/open require no stdio or C++ allocation.
 mkdir("sdmc:/me1",0777);errno=0;log_fd=open("sdmc:/me1/t8b-replay-diag.log",O_WRONLY|O_CREAT|O_APPEND,0666);
 int first_error=log_fd<0?errno:0;
 if(log_fd<0)log_fd=open("sdmc:/t8b-replay-diag.log",O_WRONLY|O_CREAT|O_APPEND,0666);
 t8b_diag_mark("T8B_DIAG MAIN_ENTER single_writer no_freopen");
 t8b_diag_printf("T8B_DIAG fd=%d primary_open_errno=%d\n",log_fd,first_error);
 devoptab_list[STD_OUT]=&log_device;devoptab_list[STD_ERR]=&log_device;
 int a=setvbuf(stdout,nullptr,_IONBF,0),b=setvbuf(stderr,nullptr,_IONBF,0);
 t8b_diag_printf("T8B_DIAG stdio_routed setvbuf_out=%d setvbuf_err=%d\n",a,b);
 // Reproduce the old two-writer condition on a SEPARATE scratch file, never on the log.
 int first=open("sdmc:/me1/t8b-two-writers.probe",O_WRONLY|O_CREAT|O_APPEND,0666);
 errno=0;int second=first>=0?open("sdmc:/me1/t8b-two-writers.probe",O_WRONLY|O_APPEND):-1;
 int error=second<0?errno:0;Result result=fsdevGetLastResult();
 if(second>=0)close(second);if(first>=0)close(first);
 t8b_diag_printf("T8B_DIAG TWO_WRITERS first=%d second=%d errno=%d fs_result=0x%x\n",first,second,error,unsigned(result));
}
// Compiler probes on unchanged accepted Switch vk_instance.cpp adapter only. All other functions ignored.
#define TARGET(symbol,label) extern "C" char symbol[];
TARGET(_ZN6Vulkan8Instance12CreateDeviceEv,CreateDevice)
TARGET(_ZN6Vulkan8Instance15CreateAllocatorEv,VMA)
TARGET(_ZN6Vulkan8Instance22CollectImageFormatInfoEv,CollectImageFormatInfo)
TARGET(_ZNK6Vulkan8Instance18CollectToolingInfoEv,CollectToolingInfo)
TARGET(_ZN6Vulkan8Instance25CollectPhysicalMemoryInfoEv,CollectPhysicalMemoryInfo)
#undef TARGET
static void function_mark(void* function,bool entry){
 const char* label=nullptr;
#define TARGET(symbol,name) if(function==static_cast<void*>(symbol))label=#name;
 TARGET(_ZN6Vulkan8Instance12CreateDeviceEv,CreateDevice)
 TARGET(_ZN6Vulkan8Instance15CreateAllocatorEv,VMA)
 TARGET(_ZN6Vulkan8Instance22CollectImageFormatInfoEv,CollectImageFormatInfo)
 TARGET(_ZNK6Vulkan8Instance18CollectToolingInfoEv,CollectToolingInfo)
 TARGET(_ZN6Vulkan8Instance25CollectPhysicalMemoryInfoEv,CollectPhysicalMemoryInfo)
#undef TARGET
 if(label)t8b_diag_printf("T8B_DIAG %s %s\n",entry?"BEGIN":"END",label);
}
extern "C" void __cyg_profile_func_enter(void* f,void*){function_mark(f,true);}
extern "C" void __cyg_profile_func_exit(void* f,void*){function_mark(f,false);}
