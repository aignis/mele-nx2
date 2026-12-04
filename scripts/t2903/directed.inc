// Directed entry/cut coverage uses snapshots at every actually visited guest PC.
static unsigned directed_entries,directed_checks,callback_stops,sentinel_stops;
static bool checked_entry[0x3000000];
static void check_entry(const GuestContext&original){
 if(checked_entry[original.rip])return;checked_entry[original.rip]=true;directed_entries++;
 Arena ma(original.mem_size),mb(original.mem_size);
 auto* saved_active=active;uint64_t saved_dispatches=candidate_dispatches;
 for(unsigned q: {0u,1u,2u,3u,4u,5u,6u,7u,8u,9u,10u,11u,12u,31u,999u}){
  memcpy(ma.data(),original.mem_base,original.mem_size);memcpy(mb.data(),original.mem_base,original.mem_size);
  GuestContext a=original,b=original;a.mem_base=ma.data();b.mem_base=mb.data();
  std::vector<Write> wa,wb;active=&wb;
  uint64_t before=candidate_dispatches,n=candidate_budget(&b,q);assert(n<=q);
  if(q==0){assert(n==0);assert(before==candidate_dispatches);}
  else assert(n>0&&candidate_dispatches==before+1);
  active=&wa;for(uint64_t j=0;j<n;j++){assert(a.rip!=0x300000&&a.rip!=0x1234cafe);reference_step(&a);}
  same_state(a,b);assert(!memcmp(ma.data(),mb.data(),original.mem_size));assert(wa.size()==wb.size());
  for(size_t j=0;j<wa.size();j++){assert(wa[j].address==wb[j].address);assert(wa[j].bytes==wb[j].bytes);}
  directed_checks++;
 }
 active=saved_active;candidate_dispatches=saved_dispatches;
}
static GuestContext fault_ctx[2];static uint8_t fault_mem[2][4096];
static void directed_check(){
 auto* saved_active=active;auto saved_dispatches=candidate_dispatches;
 // A call must stop at the callback, even with ample quota, without invoking it.
 for(uint64_t pc: {0x1753e2dULL,0xe9083cULL}){
  uint8_t mem[256]={};GuestContext c{};c.mem_base=mem;c.mem_size=sizeof mem;c.rip=pc;c.rsp=128;c.rax=16;
  uint64_t dest=pc==0x1753e2d?0x300000:0x1234cafe;
  memcpy(mem+(pc==0x1753e2d?32:128),&dest,8);
  std::vector<Write> w;active=&w;
  assert(candidate_budget(&c,999)==1);assert(c.rip==dest);GuestContext before=c;
  assert(candidate_budget(&c,999)==0);same_state(c,before);
  if(dest==0x300000){assert(c.rsp==120);assert(w.size()==1);callback_stops++;}else sentinel_stops++;
 }
 // Memory failure inside a grouped segment: preceding state must be committed,
 // RIP identifies the faulting instruction, and ordered writes match the reference.
 for(unsigned impl=0;impl<2;impl++){
  fault_ctx[impl]={};auto& c=fault_ctx[impl];c.mem_base=fault_mem[impl];c.mem_size=4096;
  c.rip=0x771932;c.rsi=3;c.r10=4096;c.r8=0xabcdef;c.cf=c.af=c.pf=1;
  std::vector<Write> w;active=&w;
  if(!setjmp(failure)){
   if(impl)candidate_budget(&c,999);else while(true)reference_step(&c);
   assert(false);
  }
  assert(c.rip==0x771940);assert(failed_pc==4096+0x148);assert(w.empty());
 }
 same_state(fault_ctx[0],fault_ctx[1]);assert(!memcmp(fault_mem[0],fault_mem[1],4096));
 candidate_dispatches=saved_dispatches;active=saved_active;
 fprintf(stderr,"T2903 callback_surplus=%u sentinel_surplus=%u interior_fault=771940 PASS\n",callback_stops,sentinel_stops);
}
