#include <signal.h>
#include <ucontext.h>
#include <execinfo.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdlib>
static void crash_info(int sig,siginfo_t* si,void* context){
 auto* u=static_cast<ucontext_t*>(context);auto pc=u->uc_mcontext.gregs[REG_RIP];Dl_info d{};dladdr(reinterpret_cast<void*>(pc),&d);
 dprintf(2,"T2103_SIGNAL sig=%d addr=%p PC=%llx base=%p offset=%llx RAX=%llx RDI=%llx RSI=%llx RDX=%llx RCX=%llx RBX=%llx\n",sig,si->si_addr,(unsigned long long)pc,d.dli_fbase,(unsigned long long)(pc-(uintptr_t)d.dli_fbase),(unsigned long long)u->uc_mcontext.gregs[REG_RAX],(unsigned long long)u->uc_mcontext.gregs[REG_RDI],(unsigned long long)u->uc_mcontext.gregs[REG_RSI],(unsigned long long)u->uc_mcontext.gregs[REG_RDX],(unsigned long long)u->uc_mcontext.gregs[REG_RCX],(unsigned long long)u->uc_mcontext.gregs[REG_RBX]);
 void* frames[40];int n=backtrace(frames,40);backtrace_symbols_fd(frames,n,2);
 int f=open("/proc/self/maps",O_RDONLY);char b[8192];ssize_t z;while((z=read(f,b,sizeof b))>0)write(2,b,z);close(f);_exit(128+sig);
}
static void install_crash(){struct sigaction a{};a.sa_sigaction=crash_info;a.sa_flags=SA_SIGINFO;sigemptyset(&a.sa_mask);sigaction(SIGSEGV,&a,nullptr);sigaction(SIGBUS,&a,nullptr);sigaction(SIGTRAP,&a,nullptr);}
#undef assert
#define assert(expr) (std::fprintf(stderr,"T2103_OP %s\n",#expr), (expr)?void():std::abort())
