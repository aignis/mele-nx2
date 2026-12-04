extern "C" uint64_t candidate_budget(GuestContext*,uint64_t);
static void observe(const Route&r,const LiftHleCall&call,bool entering){printf("OBSERVE site=%llx entering=%u return=%llx\n",(unsigned long long)r.site,entering,(unsigned long long)(entering?0:call.result.value));}
static uint64_t emitted_dispatches,executed_guest;
static void checkpoint(Executor&e,GuestContext&c){
 printf("COUNT dispatched=%llu guest=%llu\n",(unsigned long long)emitted_dispatches,(unsigned long long)executed_guest);
 printf("CHECK quota=%u consumed=%u callbacks=%u depth=%u skipped=%u",e.quota,1024-e.quota,e.callback_depth,e.hle_depth,e.skipped_hle);
#define REG(n) printf(" " #n "=%llx",(unsigned long long)c.n)
 REG(rip);REG(rsp);REG(rbp);REG(rax);REG(rbx);REG(rcx);REG(rdx);REG(rsi);REG(rdi);REG(r8);REG(r9);REG(r10);REG(r11);REG(r12);REG(r13);REG(r14);REG(r15);REG(cf);REG(pf);REG(af);REG(zf);REG(sf);REG(of);
#undef REG
 puts("");printf("STACK ");for(uint64_t p=0x2fae000;p<0x2fb0000;p++)printf("%02x",guest[p]);puts("");
}
