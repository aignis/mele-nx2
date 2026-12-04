#include <assert.h>
#include "emitted_step.h"
#include "import_ingress.h"
#include "atexit_registry.h"
#include "guest_provider.h"
extern "C" {
#include "lift_hle_route.h"
}
extern "C" {
#include "lift_guest_arena.h"
#include "import_map.h"
void __real_host_shim_hit(const void*,uint64_t,LiftHleCall*);
void run_reference(uint8_t*,uint64_t*,const uint64_t*);
void _shim_unresolved_stub(){}
void _shim_scePthreadMutexattrInit(){}
void _shim_scePthreadMutexattrSettype(){}
void _shim_strncpy(){}
void _shim_scePthreadMutexInit(){}
void _shim_scePthreadMutexattrDestroy(){}
}
#include <assert.h>
#include <strings.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
static GuestContext *live;
[[noreturn]] static void stop(const char *reason,uint64_t pc);
[[noreturn]] void fail(uint64_t pc){stop("missing emitted PC",pc);}
static uint64_t frequency;static unsigned frequency_calls;
extern "C" uint64_t me1_heap_top(void);
extern "C" uint64_t lift_heap_top(void);
extern "C" int lift_heap_dispatch(const char*,const uint64_t*,uint64_t*);
static uint64_t heap_size(uint64_t p){uint64_t a[38]{},n=0;a[5]=p;assert(lift_heap_dispatch("malloc_usable_size",a,&n));return n;}
struct Allocation {uint64_t p,usable;unsigned kind,ordinal;bool live;};static Allocation allocations[65536];static size_t allocation_rows;
static Allocation*find_allocation(uint64_t p){for(size_t i=allocation_rows;i;i--)if(allocations[i-1].p==p&&allocations[i-1].live)return &allocations[i-1];return nullptr;}
static void record_allocation(uint64_t p,uint64_t usable,unsigned kind,unsigned ordinal){assert(p&&!find_allocation(p)&&allocation_rows<65536);allocations[allocation_rows++]={p,usable,kind,ordinal,true};}
static unsigned free_calls;static uint64_t free_stack,free_resume,free_result;static bool free_waiting;
static unsigned realloc_calls;static uint64_t realloc_stack,realloc_resume,realloc_result;static bool realloc_waiting;
static uint64_t case_stack,case_resume,case_result;static unsigned case_calls;static bool case_waiting;
static uint64_t malloc_pointer,malloc_stack,malloc_top;static unsigned malloc_calls;
static uint64_t wcs_stack;static size_t wcs_pending;static uint64_t wcs_result;static unsigned calls;static bool tracing_tail;static bool saw_tail;
static uint64_t attr=0x80010,desc=0x110000,name=0x80018;static constexpr uint64_t object=0x2645c80;static bool continuous;static uint64_t tail_rsp=0x80140;
static uint64_t word(uint64_t p){uint64_t x;memcpy(&x,guest+p,8);return x;}
extern "C" void __wrap_host_shim_hit(const void*shim,uint64_t site,LiftHleCall*frame){
 static const uint64_t pcs[]={0x1cf49a0,0x1cf4a20,0x1cf4a20,0x1cf4d80,0x1cf4a50,0x1cf4a10};
 static const uint64_t returns[]={0x2ca80,0x2ca8d,0x2ca97,0x2caa9,0x2cada,0x2cae5};
 auto a=frame->args;unsigned i=calls++;
 if(i>=6){uint64_t resume=word(a[7]);__real_host_shim_hit(shim,site,frame);printf("ACCREDITED_HLE site=%llx rdi=%llx rsi=%llx rdx=%llx return=%llx resume=%llx\n",(unsigned long long)site,(unsigned long long)a[5],(unsigned long long)a[4],(unsigned long long)a[3],(unsigned long long)frame->result.value,(unsigned long long)resume);return;}
 assert(site==pcs[i]&&word(a[7])==returns[i]);
 uint64_t di=i==3?name:i==4?object:attr;assert(a[5]==di);
 if(i==1)assert(a[4]==2);if(i==2)assert(a[4]==0);
 if(i==3)assert(a[4]==desc+1&&a[3]==31);
 if(i==4)assert(a[4]==attr&&a[3]==0);
 __real_host_shim_hit(shim,site,frame);
 assert(frame->result.value==(i==3?name:0));
 assert(word(attr)==0x41545452);
 if(i==4)assert(word(object)==0x5359000000000001ULL);
 printf("CALL ordinal=%u site=%llx rdi=%llx",i,(unsigned long long)site,(unsigned long long)a[5]);
 if(i==1||i==2||i==3||i==4)printf(" rsi=%llx",(unsigned long long)a[4]);
 if(i==3||i==4)printf(" rdx=%llx",(unsigned long long)a[3]);
 printf(" return=%llx resume=%llx attr=%llx handle=%llx\n",(unsigned long long)frame->result.value,(unsigned long long)returns[i],(unsigned long long)word(attr),(unsigned long long)word(object));
}
static size_t pending_count();
static unsigned constructor_entries,constructor_returns;static uint64_t active_slot,active_target;static size_t active_pending;
static bool third_trace;static bool batch_trace;static GuestContext third_entry,virtual_entry;static unsigned virtual_calls,virtual_returns;static uint64_t expected_virtual_target;
void trace_guest_write(uint64_t a,const void*src,size_t n){if(!batch_trace)return;for(size_t i=0;i<n;++i){auto next=((const uint8_t*)src)[i];if(guest[a+i]!=next)printf("MEM_CHANGE pc=%llx address=%llx old=%02x new=%02x\n",(unsigned long long)live->rip,(unsigned long long)(a+i),guest[a+i],next);}}
void* traced_memcpy(void*dst,const void*src,size_t n){uintptr_t a=(uintptr_t)dst,base=(uintptr_t)guest;if(a>=base&&a-base<LIFT_GUEST_SIZE&&n<=LIFT_GUEST_SIZE-(a-base))trace_guest_write(a-base,src,n);return memcpy(dst,src,n);}
static GuestContext helper_entry;static uint64_t old_head;static uint8_t old_flags;
static bool step(Executor&e,GuestContext&c){
 if(continuous&&free_waiting&&c.rip==free_resume){assert(c.rax==free_result&&c.rsp==free_stack+8);printf("FREE_RETURN ordinal=%u pc=%llx rsp=%llx rax=%llx\n",free_calls,(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)c.rax);free_waiting=false;}
 if(continuous&&realloc_waiting&&c.rip==realloc_resume){assert(c.rax==realloc_result&&c.rsp==realloc_stack+8);printf("REALLOC_RETURN ordinal=%u pc=%llx rsp=%llx rax=%llx\n",realloc_calls,(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)c.rax);realloc_waiting=false;}
 if(continuous&&case_waiting&&c.rip==case_resume){assert(c.rax==case_result&&c.rsp==case_stack+8);printf("STRCASECMP_RETURN ordinal=%u pc=%llx rsp=%llx rax=%llx\n",case_calls,(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)c.rax);case_waiting=false;}
 if(continuous&&c.rip==0x6bbb60){assert(c.rax==wcs_result&&c.rsp==wcs_stack+8&&pending_count()==wcs_pending);printf("WCSLEN_RETURN_PASS pc=6bbb60 rsp=%llx pending=%zu\n",(unsigned long long)c.rsp,pending_count());}
 if(continuous&&c.rip==0x6bbb89){assert(malloc_calls==1&&c.rax==malloc_pointer&&c.rsp==malloc_stack+8);printf("MALLOC_RESUME pc=6bbb89 rax=%llx rsp=%llx pending=%zu\n",(unsigned long long)c.rax,(unsigned long long)c.rsp,pending_count());}
 if(continuous&&c.rip==0x6bbb96){assert(c.rdi==malloc_pointer&&word(malloc_pointer)==0x23dadc8);printf("MALLOC_FIRST_USE store_pc=6bbb93 address=%llx value=%llx\n",(unsigned long long)malloc_pointer,(unsigned long long)word(malloc_pointer));}
 if(continuous&&c.rip==0x6bbb9d){assert(c.rdi==malloc_pointer&&word(malloc_pointer)==0x23dadc8&&word(0x267e520)==malloc_pointer);printf("MALLOC_PUBLISH pc=6bbb96 slot=267e520 pointer=%llx pending=%zu\n",(unsigned long long)malloc_pointer,pending_count());}
 if(continuous&&c.rip==0x72)batch_trace=true;
 if(batch_trace)printf("BATCH_STEP pc=%llx rsp=%llx stacked=%llx pending=%zu\n",(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)word(c.rsp),pending_count());
 if(c.rip==0x96c090){third_trace=true;third_entry=c;}
 if(third_trace)printf("THIRD_STEP pc=%llx rsp=%llx stacked=%llx pending=%zu\n",(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)word(c.rsp),pending_count());
 if(third_trace&&c.rip==0x74){assert(c.rsp==third_entry.rsp+8&&c.rbx==third_entry.rbx&&c.rbp==third_entry.rbp&&c.r12==third_entry.r12&&c.r14==third_entry.r14&&c.r15==third_entry.r15&&virtual_calls==32&&virtual_returns==32&&pending_count()==4&&word(0x2751888)==1);printf("THIRD_RETURN_PASS pc=74 virtual_calls=%u virtual_returns=%u pending=4 callbacks=0\n",virtual_calls,virtual_returns);third_trace=false;}
 if(third_trace&&c.rip==0x96c0c6){expected_virtual_target=word(c.rax+0x30);virtual_entry=c;++virtual_calls;printf("VIRTUAL_LOOKUP call_pc=96c0c6 ordinal=%u table=%llx slot=%llx target=%llx object=%llx rsp=%llx\n",virtual_calls,(unsigned long long)c.rax,(unsigned long long)(c.rax+0x30),(unsigned long long)expected_virtual_target,(unsigned long long)c.rdi,(unsigned long long)c.rsp);}
 if(third_trace&&c.rip==0x96c0c9){++virtual_returns;assert(c.rsp==virtual_entry.rsp&&c.rbx==virtual_entry.rbx&&c.rbp==virtual_entry.rbp&&word(c.rbx+8)==c.rbx&&(guest[c.rbx+0x20]&1)&&word(0x27477e8)==c.rbx+8);printf("VIRTUAL_RETURN ordinal=%u pc=96c0c9 rsp=%llx object=%llx pending=%zu\n",virtual_returns,(unsigned long long)c.rsp,(unsigned long long)c.rbx,pending_count());}
 if(third_trace&&c.rip==0x8e7e90){assert(c.rip==expected_virtual_target&&c.rsp==virtual_entry.rsp-8&&word(c.rsp)==0x96c0c9&&c.rdi==virtual_entry.rdi&&word(c.rdi)==0x224ab18&&word(0x224ab48)==c.rip&&pending_count()==3);puts("VIRTUAL_ENTRY_PASS runtime_slot=224ab48 target=8e7e90 stacked=96c0c9");}

 if(third_trace&&c.rip>=0x1488830&&c.rip<0x1488c00)printf("HELPER_STEP pc=%llx rsp=%llx stacked=%llx pending=%zu\n",(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)word(c.rsp),pending_count());
 if(third_trace&&c.rip==0x1488830){helper_entry=c;old_head=word(0x276fd98);old_flags=guest[c.rdi+0x20];assert(c.rsp==0x2faff80&&word(c.rsp)==0x96c0db&&c.rdi>=0x274f340&&c.rdi<0x274fc40&&(c.rdi-0x274f340)%0x48==0);printf("HELPER_ENTRY head=%llx flags=%x pending=%zu\n",(unsigned long long)old_head,old_flags,pending_count());}
 if(third_trace&&c.rip==0x96c0db){auto &h=helper_entry;uint64_t o=h.rdi;assert(c.rsp==h.rsp+8&&c.rbp==h.rbp&&c.rbx==h.rbx&&c.r12==h.r12&&c.r13==h.r13&&c.r14==h.r14&&c.r15==h.r15);assert(word(o)==0x23ab5c8&&word(o+0x10)==0&&word(o+0x18)==0&&guest[o+0x20]==(old_flags&0xfe)&&word(o+0x28)==0&&word(o+0x30)==o&&word(o+0x38)==old_head&&word(o+0x40)==0x276fd98&&word(0x276fd98)==o+0x30);if(old_head)assert(word(old_head+0x10)==o+0x38);assert(pending_count()==3);for(uint64_t a=o;a<o+0x48;a+=8)printf("HELPER_MEMORY address=%llx value=%llx\n",(unsigned long long)a,(unsigned long long)word(a));puts("HELPER_PASS preserved_registers=7 pending=3 callbacks=0");}

 if(continuous&&c.rip==0x72){assert(word(c.rbx)==c.rax);active_slot=c.rbx;active_target=c.rax;active_pending=pending_count();printf("CTOR_ENTER ordinal=%u slot=%llx target=%llx caller_rsp=%llx pending=%zu\n",++constructor_entries,(unsigned long long)c.rbx,(unsigned long long)c.rax,(unsigned long long)c.rsp,active_pending);}
 if(continuous&&c.rip==0x74){++constructor_returns;printf("CTOR_RETURN ordinal=%u slot=%llx target=%llx pc=74 rsp=%llx rax=%llx pending=%zu new_callbacks=%zu\n",constructor_returns,(unsigned long long)active_slot,(unsigned long long)active_target,(unsigned long long)c.rsp,(unsigned long long)c.rax,pending_count(),pending_count()-active_pending);assert(c.rsp==0x2faffb8&&pending_count()>=active_pending&&c.rbx==active_slot);}
 if(continuous){
  static const GuestImport imports[]={{0x1cf6380,{"bzQExy189ZI","libc","libc",1}}};
  static const GuestExport exports[]={{{"bzQExy189ZI","libc","libc",1},0x400a71b0}};
  uint64_t old=c.rip;auto link=link_guest_import(c.rip,imports,1,exports,1);
  if(link==GuestLinkResult::Unresolved)Executor::reject("unresolved provider",old);
  if(link==GuestLinkResult::Resolved){printf("LINK pc=%llx target=%llx\n",(unsigned long long)old,(unsigned long long)c.rip);return true;}
  if(c.rip==0x24b23)tail_rsp=c.rsp;
 }
 if(tracing_tail){printf("TAIL_STEP pc=%llx rsp=%llx\n",(unsigned long long)c.rip,(unsigned long long)c.rsp);
 if(c.rip==0x24b23){saw_tail=true;assert(c.rsp==tail_rsp&&word(c.rsp)==0x74);}}
 bool ok=dispatch_emitted(e,c,tree_step);
 if(tracing_tail&&saw_tail){assert(c.rip==0x1cf4a40&&c.rsp==tail_rsp&&word(c.rsp)==0x74);}
 return ok;
}
static AtexitRegistry registry;static unsigned registrations;
static size_t pending_count(){return registry.size();}
[[noreturn]] static void stop(const char *reason,uint64_t pc){
 printf("T3009_BOUNDARY reason=%s pc=%llx entered=%u returned=%u slot=%llx target=%llx pending=%zu callbacks=0\n",reason,(unsigned long long)pc,constructor_entries,constructor_returns,(unsigned long long)active_slot,(unsigned long long)active_target,registry.size());
 auto &c=*live;
 #define REG(n) printf(" " #n "=%llx",(unsigned long long)c.n)
 printf("CPU");REG(rip);REG(rax);REG(rbx);REG(rcx);REG(rdx);REG(rdi);REG(rsi);REG(rsp);REG(rbp);REG(r8);REG(r9);REG(r10);REG(r11);REG(r12);REG(r13);REG(r14);REG(r15);REG(fs_base);REG(cf);REG(zf);REG(sf);REG(of);REG(pf);REG(af);REG(mxcsr);puts("");
 #undef REG
 for(size_t i=0;i<sizeof(c.xmm)/sizeof(c.xmm[0]);i++)printf("BOUNDARY_XMM index=%zu low=%016llx high=%016llx\n",i,(unsigned long long)c.xmm[i].u64[0],(unsigned long long)c.xmm[i].u64[1]);
 for(size_t i=0;i<registry.size();i++){AtexitRegistry::Entry row{};assert(registry.registered_entry(i,row));printf("BOUNDARY_PENDING ordinal=%zu type=%llu pc=%llx arg=%llx dso=%llx\n",i,(unsigned long long)row.type,(unsigned long long)row.pc,(unsigned long long)row.arg,(unsigned long long)row.dso);}
 for(uint64_t a=c.rsp;a<c.rsp+0x100;a+=8)printf("BOUNDARY_STACK address=%llx value=%llx\n",(unsigned long long)a,(unsigned long long)word(a));
 printf("BOUNDARY_MEMORY arena_list=%llx arena_handle=%llx first_object=%llx frequency=%llu\n",(unsigned long long)word(0x2646958),(unsigned long long)word(0x2646950),(unsigned long long)word(object),(unsigned long long)word(0x26012c0));
 printf("HEAP_BOUNDARY allocations=%u reallocations=%u frees=%u top=%llx first_pointer=%llx\n",malloc_calls,realloc_calls,free_calls,(unsigned long long)lift_heap_top(),(unsigned long long)malloc_pointer);
 exit(3);
}
static void capture_wcslen(){
 auto &c=*live;assert(c.rdi<LIFT_GUEST_SIZE-2);size_t n=0;
 printf("WCSLEN_INPUT address=%llx rsp=%llx resume=%llx pending=%zu bytes=",(unsigned long long)c.rdi,(unsigned long long)c.rsp,(unsigned long long)word(c.rsp),pending_count());
 for(;;n++){assert(n<4096&&c.rdi+2*n+2<=LIFT_GUEST_SIZE);uint16_t u;memcpy(&u,guest+c.rdi+2*n,2);printf("%02x%02x",guest[c.rdi+2*n],guest[c.rdi+2*n+1]);if(!u)break;}
 printf(" units=%zu unit_bytes=2 terminator_included=1\n",n);
}
static bool resolve(uint64_t pc,Route&r){
 if(pc==0x1cf4bb0){const auto*i=me1_import_by_entry(pc);assert(i&&i->slot_vaddr==0x259ace8&&!strcmp(i->nid,"tIhsqj0qsFE")&&!strcmp(i->resolved_name,"free"));r={"free",pc,LIFT_OP_free};return true;}
 if(pc==0x1cf62b0){const auto*i=me1_import_by_entry(pc);assert(i&&i->slot_vaddr==0x259b868&&!strcmp(i->nid,"Y7aJ1uydPMo")&&!strcmp(i->resolved_name,"realloc"));r={"realloc",pc,LIFT_OP_realloc};return true;}
 if(pc==0x1cf4d10){const auto*i=me1_import_by_entry(pc);assert(i&&i->slot_vaddr==0x259ad98&&!strcmp(i->nid,"AV6ipCNa4Rw")&&!strcmp(i->resolved_name,"strcasecmp"));r={"strcasecmp",pc,LIFT_OP_strcasecmp};return true;}
 if(pc==0x1cf4e80){const auto*i=me1_import_by_entry(pc);assert(i&&i->slot_vaddr==0x259ae50&&!strcmp(i->nid,"gQX+4GDQjpM")&&!strcmp(i->resolved_name,"malloc"));r={"malloc",pc,LIFT_OP_malloc};return true;}
 if(pc==0x1cf4900){capture_wcslen();const auto *i=me1_import_by_entry(pc);assert(i&&i->slot_vaddr==0x259ab90&&!strcmp(i->nid,"WkkeywLJcgU")&&!strcmp(i->resolved_name,"wcslen"));r={"wcslen",pc,LIFT_OP_wcslen};return true;}
 if(pc==0x1cf6380)return false;
 if(resolve_atexit(pc,r))return true;
 const auto *imp=me1_import_by_entry(pc);
 if(imp&&(imp->binding!=ME1_IMPORT_NAMED||!imp->resolved_name)){printf("UNRESOLVED_IMPORT pc=%llx nid=%s name=%s binding=%u slot=%llx\n",(unsigned long long)pc,imp->nid?imp->nid:"",imp->resolved_name?imp->resolved_name:"",imp->binding,(unsigned long long)imp->slot_vaddr);stop("unresolved real import",pc);}
 if(!resolve_import(pc,r))return false;
 bool byte_string=false;static const char*names[]={"strlen","strcpy","strcmp","strncmp","strncpy","memcpy","memmove","memset","memcmp","strchr","strrchr","memchr"};for(const char*n:names)if(!strcmp(r.name,n))byte_string=true;
 if(continuous&&!byte_string){switch(pc){case 0x1cf48f0:case 0x1cf49a0:case 0x1cf4a20:case 0x1cf4d80:case 0x1cf4a50:case 0x1cf4a10:case 0x1cf6760:case 0x1cf4aa0:case 0x1cf4990:case 0x1cf4960:case 0x1cf48d0:case 0x1cf48c0:break;default:printf("UNACCREDITED_PROVIDER name=%s operation=%u\n",r.name,r.operation);stop("provider outside accredited bank",pc);}}
 return true;
}
static uint64_t provider(Executor&e,const Route&r,const uint64_t*a,LiftHleResult&out){
 if(r.site==0x1cf48d0||r.site==0x1cf48c0){assert(a[5]&&a[5]<=LIFT_GUEST_SIZE-8);uint8_t first=guest[a[5]],busy=guest[a[5]+1];if(r.site==0x1cf48d0&&!first&&busy)stop("guard contention needs scheduler",r.site);size_t before=pending_count();auto rc=dispatch_import(e,r,a,out);assert(pending_count()==before);if(r.site==0x1cf48d0)assert(rc==(first?0:1)&&(first||guest[a[5]+1]==1));else assert(rc==0&&guest[a[5]]==1&&guest[a[5]+1]==0);printf("GUARD_PASS site=%llx address=%llx before=%02x%02x after=%02x%02x result=%llu resume=%llx pending=%zu\n",(unsigned long long)r.site,(unsigned long long)a[5],first,busy,guest[a[5]],guest[a[5]+1],(unsigned long long)rc,(unsigned long long)word(a[7]),pending_count());return rc;}
 if(r.site==0x1cf4bb0){assert(r.operation==LIFT_OP_free&&!free_waiting);++free_calls;free_stack=a[7];free_resume=word(a[7]);auto*origin=a[5]?find_allocation(a[5]):nullptr;if(a[5]&&!origin)stop("free origin outside observed allocations",r.site);uint64_t before=a[5]?heap_size(a[5]):0;assert(!a[5]||(before&&before==origin->usable));if(free_calls==1)assert(a[5]==0x12004eb0&&origin&&origin->kind==1&&origin->ordinal==14&&before==64&&free_resume==0x164a2c7);
 printf("FREE_REQUEST ordinal=%u pointer=%llx usable=%llu origin_kind=%u origin_ordinal=%u resume=%llx rsp=%llx pending=%zu\n",free_calls,(unsigned long long)a[5],(unsigned long long)before,origin?origin->kind:0,origin?origin->ordinal:0,(unsigned long long)free_resume,(unsigned long long)free_stack,pending_count());LiftHleCall frame{};memcpy(frame.args,a,sizeof frame.args);__real_host_shim_hit(nullptr,r.site,&frame);out=frame.result;free_result=out.value;assert(free_result==0&&(!a[5]||heap_size(a[5])==0));if(origin)origin->live=false;printf("FREE_RESULT ordinal=%u pointer=%llx usable_after=0 return=0 released=1 heap_top=%llx heap_reset=0\n",free_calls,(unsigned long long)a[5],(unsigned long long)lift_heap_top());free_waiting=true;return out.value;}
 if(r.site==0x1cf62b0){assert(r.operation==LIFT_OP_realloc&&!realloc_waiting);++realloc_calls;realloc_stack=a[7];realloc_resume=word(a[7]);uint64_t old_size=a[5]?heap_size(a[5]):0;assert(!a[5]||old_size);if(realloc_calls==1)assert(a[5]==0x120010d0&&a[4]==192&&old_size==64&&realloc_resume==0x62e82b);size_t preserve=old_size<a[4]?old_size:a[4];auto*saved=(uint8_t*)malloc(preserve?preserve:1);assert(saved);memcpy(saved,guest+a[5],preserve);
 printf("REALLOC_REQUEST ordinal=%u pointer=%llx size=%llu old_usable=%llu preserved=%zu resume=%llx rsp=%llx pending=%zu bytes=",realloc_calls,(unsigned long long)a[5],(unsigned long long)a[4],(unsigned long long)old_size,preserve,(unsigned long long)realloc_resume,(unsigned long long)realloc_stack,pending_count());for(size_t i=0;i<preserve&&i<256;i++)printf("%02x",saved[i]);puts("");
 LiftHleCall frame{};memcpy(frame.args,a,sizeof frame.args);__real_host_shim_hit(nullptr,r.site,&frame);out=frame.result;realloc_result=out.value;if(!realloc_result)stop("realloc allocation failed",r.site);uint64_t usable=heap_size(realloc_result);assert(usable>=a[4]&&!memcmp(saved,guest+realloc_result,preserve));if(a[5]){auto*old=find_allocation(a[5]);assert(old&&old->usable==old_size);old->live=false;}record_allocation(realloc_result,usable,2,realloc_calls);printf("REALLOC_RESULT ordinal=%u pointer=%llx usable=%llu preserved=%zu content_equal=1 heap_top=%llx heap_reset=0 bytes=",realloc_calls,(unsigned long long)realloc_result,(unsigned long long)usable,preserve,(unsigned long long)lift_heap_top());for(size_t i=0;i<preserve&&i<256;i++)printf("%02x",guest[realloc_result+i]);puts("");free(saved);realloc_waiting=true;return out.value;}
 if(r.site==0x1cf4d10){assert(r.operation==LIFT_OP_strcasecmp&&!case_waiting);size_t lengths[2];uint64_t args[]={a[5],a[4]};++case_calls;case_stack=a[7];case_resume=word(a[7]);if(case_calls==1)assert(a[5]==0x258c5b6&&a[4]==0x2faf958&&case_resume==0x6bc34e);
 for(unsigned j=0;j<2;j++){assert(args[j]<LIFT_GUEST_SIZE);size_t n=strnlen((const char*)guest+args[j],LIFT_GUEST_SIZE-args[j]);assert(n<LIFT_GUEST_SIZE-args[j]&&n<4096);lengths[j]=n;printf("STRCASECMP_ARG ordinal=%u index=%u address=%llx length=%zu bytes=",case_calls,j,(unsigned long long)args[j],n);for(size_t k=0;k<=n;k++)printf("%02x",guest[args[j]+k]);puts("");}
 int expected=::strcasecmp((const char*)guest+a[5],(const char*)guest+a[4]);LiftHleCall frame{};memcpy(frame.args,a,sizeof frame.args);__real_host_shim_hit(nullptr,r.site,&frame);out=frame.result;case_result=out.value;assert(case_result==(uint64_t)(int64_t)expected);case_waiting=true;printf("STRCASECMP_RESULT ordinal=%u signed=%lld raw=%llx resume=%llx rsp=%llx pending=%zu\n",case_calls,(long long)(int64_t)case_result,(unsigned long long)case_result,(unsigned long long)case_resume,(unsigned long long)case_stack,pending_count());return out.value;}
 if(!strcmp(r.name,"strcpy")){size_t n=0;assert(a[4]<LIFT_GUEST_SIZE&&a[5]<LIFT_GUEST_SIZE);while(a[4]+n<LIFT_GUEST_SIZE&&guest[a[4]+n])++n;assert(a[4]+n<LIFT_GUEST_SIZE&&n<LIFT_GUEST_SIZE-a[5]);auto rc=dispatch_import(e,r,a,out);assert(rc==a[5]&&!memcmp(guest+a[5],guest+a[4],n+1));printf("STRCPY_PASS destination=%llx source=%llx bytes=%zu resume=%llx\n",(unsigned long long)a[5],(unsigned long long)a[4],n+1,(unsigned long long)word(a[7]));return rc;}
 if(r.site==0x1cf4960){assert(!strcmp(r.name,"strlen"));size_t n=0;assert(a[5]<LIFT_GUEST_SIZE);while(a[5]+n<LIFT_GUEST_SIZE&&guest[a[5]+n])++n;assert(a[5]+n<LIFT_GUEST_SIZE);auto rc=dispatch_import(e,r,a,out);assert(rc==n);printf("STRLEN_PASS pointer=%llx bytes=%zu resume=%llx\n",(unsigned long long)a[5],n,(unsigned long long)word(a[7]));return rc;}
 if(r.site==0x1cf4e80){assert(r.operation==LIFT_OP_malloc&&a[5]<LIFT_GUEST_SIZE);if(!malloc_calls)assert(a[5]==8&&word(a[7])==0x6bbb89);malloc_stack=a[7];malloc_top=me1_heap_top();uint64_t prior=lift_heap_top();printf("MALLOC_REQUEST nid=gQX+4GDQjpM ordinal=%u size=%llu resume=%llx rsp=%llx inherited_top=%llx ready_top=%llx pending=%zu\n",malloc_calls+1,(unsigned long long)a[5],(unsigned long long)word(a[7]),(unsigned long long)malloc_stack,(unsigned long long)malloc_top,(unsigned long long)prior,pending_count());
 LiftHleCall frame{};memcpy(frame.args,a,sizeof frame.args);__real_host_shim_hit(nullptr,r.site,&frame);out=frame.result;uint64_t result=out.value;if(!malloc_calls)malloc_pointer=result;++malloc_calls;assert(!result||(result<LIFT_GUEST_SIZE&&a[5]<=LIFT_GUEST_SIZE-result));uint64_t usable=result?heap_size(result):0;assert(result&&usable>=a[5]);record_allocation(result,usable,1,malloc_calls);printf("MALLOC_RESULT ordinal=%u pointer=%llx usable=%llu heap_top=%llx same_allocator=1 heap_reset=0\n",malloc_calls,(unsigned long long)result,(unsigned long long)usable,(unsigned long long)lift_heap_top());return out.value;}
 if(r.site==0x1cf4900){wcs_stack=a[7];wcs_pending=pending_count();assert(r.operation==LIFT_OP_wcslen);size_t n=0;uint16_t u;do{assert(a[5]+2*n+2<=LIFT_GUEST_SIZE);memcpy(&u,guest+a[5]+2*n,2);if(u)n++;}while(u);
 LiftHleCall frame{};memcpy(frame.args,a,sizeof frame.args);__real_host_shim_hit(nullptr,r.site,&frame);out=frame.result;assert(out.value==n);wcs_result=n;printf("WCSLEN_RESULT units=%zu result=%llu resume=%llx pending=%zu\n",n,(unsigned long long)out.value,(unsigned long long)word(a[7]),pending_count());return out.value;}

 if(r.site==0x1cf6760){assert(!strcmp(r.name,"sceKernelGetProcessTimeCounterFrequency"));++frequency_calls;printf("FREQUENCY_FIXTURE site=1cf6760 hz=%llu\n",(unsigned long long)frequency);return frequency;}
 if(r.site==0x1cf4a40){size_t before=registry.size();auto rc=dispatch_atexit(registry,r,a);if(rc!=0)stop("atexit registration capacity or rejection",r.site);assert(registry.size()==before+1);printf("CXA_REGISTER type=2 pc=%llx arg=%llx dso=%llx return=0 resume=%llx pending=%zu\n",(unsigned long long)a[5],(unsigned long long)a[4],(unsigned long long)a[3],(unsigned long long)word(a[7]),registry.size());return rc;}
 if(r.site==0x1cf6390){const uint64_t pcs[]={0x2f00040,0x1cf4860};if(registrations<2)assert(a[5]==pcs[registrations]);uint64_t rc=dispatch_atexit(registry,r,a);if(rc!=0)stop("atexit registration capacity or rejection",r.site);printf("STARTUP_REGISTER ordinal=%u pc=%llx return=0 pending=%zu\n",registrations,(unsigned long long)a[5],registry.size());registrations++;return rc;}
 return dispatch_import(e,r,a,out);
}
static int run_continuous(const char*relocations){
 FILE*f=fopen(relocations,"rb");assert(f);uint64_t record[2];unsigned n=0;
 while(fread(record,sizeof record,1,f)==1){assert(record[0]+8<=LIFT_GUEST_SIZE);memcpy(guest+record[0],record+1,8);++n;}fclose(f);
 uint64_t guard=0x2f01000,stamp=0x1234fedc5678ba90ULL;memcpy(guest+0x259ab00,&guard,8);memcpy(guest+guard,&stamp,8);
 printf("CONTINUOUS_BOOT relocations=%u guard_fixture_before_boot=1\n",n);
 GuestContext c{};c.mem_base=guest;c.mem_size=LIFT_GUEST_SIZE;c.fs_base=LIFT_TLS_OFF;c.rip=0x80;c.rsp=LIFT_STACK_OFF;c.rdi=LIFT_ARGS_OFF;c.rsi=LIFT_ARGS_OFF+0x40;
 continuous=true;live=&c;Executor e{c,step,resolve,provider,nullptr};e.quota=1000000;
 e.run_until(0x20,0x2faffd0);assert(word(c.rsp)==0xb2&&registrations==2);
 printf("LIVE_CONSTRUCTOR_ENTRY pc=20 rsp=%llx stacked=%llx\n",(unsigned long long)c.rsp,(unsigned long long)word(c.rsp));
 // T2941 fixture differs by 8 bytes; continue this live context instead of copying it.
 e.run_until(0x1cf49a0,0x2fafe70);attr=c.rbp-0x58;name=c.rbp-0x50;desc=c.rbx;
 assert(c.rdi==attr&&word(c.rsp)==0x2ca80&&word(object)==0&&word(object+8)==0);
 printf("LIVE_CAPTURE pc=%llx rsp=%llx rbp=%llx rax=%llx rbx=%llx r12=%llx r14=%llx r15=%llx rdi=%llx rsi=%llx rdx=%llx stacked=%llx attr=%llx desc=%llx\n",(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)c.rbp,(unsigned long long)c.rax,(unsigned long long)c.rbx,(unsigned long long)c.r12,(unsigned long long)c.r14,(unsigned long long)c.r15,(unsigned long long)c.rdi,(unsigned long long)c.rsi,(unsigned long long)c.rdx,(unsigned long long)word(c.rsp),(unsigned long long)attr,(unsigned long long)desc);
 for(uint64_t p=c.rsp;p<c.rsp+0x150;p+=8)printf("LIVE_STACK address=%llx value=%llx\n",(unsigned long long)p,(unsigned long long)word(p));
 tracing_tail=true;e.run_until(0x1cf4a40,0x2faffb0);
 assert(saw_tail&&calls==6&&c.rdi==0x248d0&&c.rsi==object&&c.rdx==0x2600080&&word(c.rsp)==0x74);
 assert(word(object)==0x5359000000000001ULL&&word(object+8)==0&&word(attr)==0x41545452);
 printf("CONTINUOUS_PASS entry=80 stop=1cf4a40 rdi=%llx rsi=%llx rdx=%llx rsp=%llx stacked=%llx registrations=%u callbacks=0\n",(unsigned long long)c.rdi,(unsigned long long)c.rsi,(unsigned long long)c.rdx,(unsigned long long)c.rsp,(unsigned long long)word(c.rsp),registrations);
 tracing_tail=false;
 e.run_until(0x74,0x2faffb8);assert(c.rax==0&&registry.size()==3&&registrations==2);
 const uint64_t pcs[]={0x2f00040,0x1cf4860,0x248d0};
 for(size_t i=0;i<3;i++){AtexitRegistry::Entry row{};assert(registry.registered_entry(i,row));assert(row.pc==pcs[i]&&row.type==(i==2?2:1)&&row.arg==(i==2?object:0)&&row.dso==(i==2?0x2600080:0));printf("PENDING ordinal=%zu type=%llu pc=%llx arg=%llx dso=%llx\n",i,(unsigned long long)row.type,(unsigned long long)row.pc,(unsigned long long)row.arg,(unsigned long long)row.dso);}
 printf("RETURN_FIRST pc=74 rsp=%llx rax=0 rbx=%llx\n",(unsigned long long)c.rsp,(unsigned long long)c.rbx);
 e.run_until(0x2c0e0,0x2faffb0);assert(c.rbx==0x2645530&&word(c.rbx)==0x2c0e0&&word(c.rsp)==0x74&&registry.size()==3&&e.callback_depth==0);
 printf("T2960_PASS entry=80 stop=2c0e0 rsp=%llx stacked=74 table=2645530 pending=3 callbacks=0\n",(unsigned long long)c.rsp);
 assert(word(0x26012c0)<=1);uint64_t saved_rbp=c.rbp;
 e.run_until(0x74,0x2faffb8);
 assert(c.rbp==saved_rbp&&c.rbx==0x2645530&&registry.size()==3&&e.callback_depth==0&&calls==6&&registrations==2&&frequency_calls==1);
 assert(word(0x26012c0)==frequency&&word(0x26012c8)==frequency&&word(object)==0x5359000000000001ULL);
 printf("FACTORS hz=%llu",(unsigned long long)frequency);for(unsigned j=0;j<10;j++){uint32_t bits;memcpy(&bits,guest+0x2646970+j*4,4);printf(" %08x",bits);}puts("");
 puts("T2966_PASS entry=80 second_return=74 rsp=2faffb8 pending=3 callbacks=0");
 e.run_until(0xb2,0x2faffd8);stop("constructor loop exited",c.rip);
}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);assert(argc>=2);bool f4=!strcmp(argv[1],"f4");
 puts(!strcmp(argv[1],"entry")?"CONTINUOUS_ELF_ENTRY_80_LIVE_CONTEXT":"DIRECTED_FIXTURE_NOT_CAPTURE_NOT_ELF_BOOT");assert(!lift_arena_map());assert(lift_arena_load_image("/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")>0);lift_arena_init_state();
 if(!strcmp(argv[1],"entry")){assert(argc==4);frequency=strtoull(argv[3],nullptr,10);return run_continuous(argv[2]);}
 memset(guest+0x80000,0xa5,0x80);memset(guest+object,0,16);guest[desc]=1;guest[desc+1]=0;
 uint64_t ret=0x2ca80;memcpy(guest+0x80000,&ret,8);
 uint64_t initial[]={0x80000,0x80068,desc,object,attr,attr,0,0},out[8]{};
 if(f4)run_reference(guest,out,initial);
 else{GuestContext c{};c.mem_base=guest;c.mem_size=LIFT_GUEST_SIZE;c.fs_base=LIFT_TLS_OFF;c.rip=0x1cf49a0;c.rsp=initial[0];c.rbp=initial[1];c.rbx=desc;c.r14=object;c.r15=attr;c.rdi=attr;
 Executor e{c,step,resolve_import,dispatch_import,nullptr};e.quota=128;e.run_until(0x2cae5,0x80008);
 if(!strcmp(argv[1],"tail")){
  // Extra fixture frames are explicit test input, not a T2941 capture.
  auto put=[](uint64_t p,uint64_t v){memcpy(guest+p,&v,8);};
  constexpr uint64_t guard=0x12345678abcdef00ULL;
  c.r12=0x120000;put(0x120000,guard);put(0x80040,guard);
  put(0x80048,0x120000);put(0x80050,0x120000);put(0x80058,0);put(0x80060,0);
  put(0x80068,0x80118);put(0x80070,0x2ca1d);
  put(0x80108,guard);put(0x80110,object);put(0x80118,0x80138);put(0x80120,0x24b0c);
  put(0x80130,0x777);put(0x80138,0x888);put(0x80140,0x74);
  tracing_tail=true;e.run_until(0x1cf4a40,0x80140);
  assert(saw_tail&&c.rdi==0x248d0&&c.rsi==object&&c.rdx==0x2600080&&word(c.rsp)==0x74&&calls==6);
  printf("TAIL_PASS pc=1cf4a40 rdi=%llx rsi=%llx rdx=%llx rsp=%llx stacked=%llx no_cxa_execution=1\n",(unsigned long long)c.rdi,(unsigned long long)c.rsi,(unsigned long long)c.rdx,(unsigned long long)c.rsp,(unsigned long long)word(c.rsp));
  return 0;
 }
 uint64_t values[]={c.rsp,c.rbp,c.rbx,c.r14,c.r15,c.rdi,c.rsi,c.rax};memcpy(out,values,sizeof out);}
 assert(calls==6&&word(attr)==0x41545452&&word(object)==0x5359000000000001ULL&&word(object+8)==0);
 for(unsigned i=0;i<32;i++)assert(guest[name+i]==0);
 printf("STATE pc=2cae5");for(unsigned i=0;i<8;i++)printf(" r%u=%llx",i,(unsigned long long)out[i]);
 printf(" handle=%llx object8=%llx attr=%llx name_zero_bytes=32\n",(unsigned long long)word(object),(unsigned long long)word(object+8),(unsigned long long)word(attr));
}


