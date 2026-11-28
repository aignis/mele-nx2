// First-AV observer only. No mapping, recovery, allocation, or exception suppression.
#pragma once
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <cstdint>
namespace T852 {
static volatile LONG seen=0;
struct Line {
 char data[8192]; unsigned n=0;
 void str(const char* s){while(*s && n<sizeof(data)-1)data[n++]=*s++;}
 void hex(unsigned long long x){str("0x");bool started=false;for(int i=60;i>=0;i-=4){unsigned v=(x>>i)&15;if(v || started || i==0){if(n<sizeof(data)-1)data[n++]="0123456789abcdef"[v];started=true;}}}
 void val(const char* key,unsigned long long x){str(key);hex(x);str(" ");}
 void flush(){DWORD written=0;WriteFile(GetStdHandle(STD_ERROR_HANDLE),data,n,&written,nullptr);}
};
static LONG CALLBACK first_av(EXCEPTION_POINTERS* e) {
 if(e->ExceptionRecord->ExceptionCode!=EXCEPTION_ACCESS_VIOLATION || InterlockedCompareExchange(&seen,1,0))return EXCEPTION_CONTINUE_SEARCH;
 auto* c=e->ContextRecord;auto* r=e->ExceptionRecord;
 Line l{};l.str("T852_FIRST_AV ");l.val("code=",r->ExceptionCode);l.val("parameters=",r->NumberParameters);
 if(r->NumberParameters>=2) {
  auto kind=r->ExceptionInformation[0];auto dest=r->ExceptionInformation[1];
  l.str(kind==0?"access=read ":kind==1?"access=write ":kind==8?"access=execute ":"access=unknown ");l.val("access_kind=",kind);l.val("destination=",dest);
  MEMORY_BASIC_INFORMATION m{};
  if(VirtualQuery(reinterpret_cast<void*>(dest),&m,sizeof(m))) {
   l.val("BaseAddress=",reinterpret_cast<uintptr_t>(m.BaseAddress));l.val("RegionSize=",m.RegionSize);l.val("AllocationBase=",reinterpret_cast<uintptr_t>(m.AllocationBase));l.val("State=",m.State);l.val("Type=",m.Type);l.val("Protect=",m.Protect);l.val("AllocationProtect=",m.AllocationProtect);
  } else l.val("VirtualQuery_error=",GetLastError());
 }
 HMODULE module{};char path[1024]{};
 if(GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,reinterpret_cast<LPCSTR>(c->Rip),&module))GetModuleFileNameA(module,path,sizeof(path));
 l.val("RIP=",c->Rip);l.val("module_base=",reinterpret_cast<uintptr_t>(module));if(module)l.val("RIP_RVA=",c->Rip-reinterpret_cast<uintptr_t>(module));l.str("module=");l.str(path);l.str("\nT852_REGS ");
 l.val("RAX=",c->Rax);l.val("RBX=",c->Rbx);l.val("RCX=",c->Rcx);l.val("RDX=",c->Rdx);l.val("RSI=",c->Rsi);l.val("RDI=",c->Rdi);l.val("RBP=",c->Rbp);l.val("RSP=",c->Rsp);l.val("R8=",c->R8);l.val("R9=",c->R9);l.val("R10=",c->R10);l.val("R11=",c->R11);l.val("R12=",c->R12);l.val("R13=",c->R13);l.val("R14=",c->R14);l.val("R15=",c->R15);l.val("EFLAGS=",c->EFlags);l.str("\n");l.flush();
 return EXCEPTION_CONTINUE_SEARCH;
}
static void install() {
 Line l{};l.str("T852_VEH ");l.str(AddVectoredExceptionHandler(1,first_av)?"installed\n":"FAILED\n");l.flush();
}
}
