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
 t8b_diag_stack("main");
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

// Generated from the actual archive symbols, selecting only the requested functions.
#define T8B_PROBE(symbol,label) extern "C" char symbol[];
#include "diag_probes.inc"
#undef T8B_PROBE
static void function_mark(void* function,bool entry){
 const char* label=nullptr;
#define T8B_PROBE(symbol,name) if(function==static_cast<void*>(symbol))label=name;
#include "diag_probes.inc"
#undef T8B_PROBE
 if(label)t8b_diag_printf("T8B_DIAG %s %s\n",entry?"BEGIN":"END",label);
}
extern "C" void __cyg_profile_func_enter(void* f,void*){function_mark(f,true);}
extern "C" void __cyg_profile_func_exit(void* f,void*){function_mark(f,false);}

// Fatal paths must never take log_mutex, allocate, use FILE or format through libc.
struct FatalLine {
 char bytes[768];size_t length=0;
 void text(const char* p){while(*p && length<sizeof(bytes))bytes[length++]=*p++;}
 void hex(uint64_t value){const char* digits="0123456789abcdef";char tmp[16];unsigned n=0;do{tmp[n++]=digits[value&15];value>>=4;}while(value);text("0x");while(n && length<sizeof(bytes))bytes[length++]=tmp[--n];}
 void send(){text("\n");raw(bytes,length);}
};
static void stack_report(const char* symbol,uint64_t argument,const void* lr){
 uintptr_t sp;asm volatile("mov %0, sp":"=r"(sp));MemoryInfo mi{};u32 pi=0;
 Result result=svcQueryMemory(&mi,&pi,sp);
 FatalLine line;line.text("T8B_DIAG STACK symbol=");line.text(symbol);line.text(" arg=");line.hex(argument);
 line.text(" lr=");line.hex(uintptr_t(lr));line.text(" sp=");line.hex(sp);line.text(" query_result=");line.hex(result);
 if(R_SUCCEEDED(result)){line.text(" region_base=");line.hex(mi.addr);line.text(" region_size=");line.hex(mi.size);line.text(" state=");line.hex(mi.type);line.text(" perm=");line.hex(mi.perm);line.text(" sp_minus_base=");line.hex(sp-mi.addr);}
 line.send();
}
extern "C" void t8b_diag_stack(const char* label){stack_report(label,0,__builtin_return_address(0));}
extern "C" [[noreturn]] void __real_abort();
extern "C" int __real_raise(int);
extern "C" [[noreturn]] void __real__exit(int);
extern "C" [[noreturn]] void __real_diagAbortWithResult(Result);
extern "C" [[noreturn]] void __wrap_abort(){stack_report("abort",0,__builtin_return_address(0));__real_abort();}
extern "C" int __wrap_raise(int signal){stack_report("raise",uint64_t(signal),__builtin_return_address(0));int result=__real_raise(signal);stack_report("raise_return",uint64_t(result),__builtin_return_address(0));return result;}
extern "C" [[noreturn]] void __wrap__exit(int status){stack_report("_exit",uint64_t(status),__builtin_return_address(0));__real__exit(status);}
extern "C" [[noreturn]] void __wrap_diagAbortWithResult(Result result){stack_report("diagAbortWithResult",result,__builtin_return_address(0));__real_diagAbortWithResult(result);}
