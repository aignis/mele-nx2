// Directed quota cuts at CMP / MOV EAX / JZ; independent CMP-zero oracle.
static void resume_flags_check(){
 uint64_t saved_dispatches=candidate_dispatches;unsigned cases=0,zeros=0;
 for(unsigned item=0;item<258;item++)for(unsigned flags=0;flags<64;flags++){
  uint32_t value=item<256?item:item==256?0x80000000u:0xffffffffu;
  uint8_t mem[32]={},other[32]={};uint32_t eax=0xaabbccddu;
  memcpy(mem,&eax,4);memcpy(mem+8,&value,4);memcpy(other,mem,sizeof mem);
  GuestContext c{},d{};c.mem_base=mem;c.mem_size=sizeof mem;c.rip=0xe90700;c.rax=~uint64_t(0);
  c.cf=flags&1;c.zf=(flags>>1)&1;c.sf=(flags>>2)&1;c.of=(flags>>3)&1;c.pf=(flags>>4)&1;c.af=(flags>>5)&1;
  d=c;d.mem_base=other;
  for(unsigned phase=0;phase<3;phase++){
   assert(c.rip==(phase==0?0xe90700:phase==1?0xe90704:0xe90706));same_state(c,d);
   reference_writes.clear();candidate_writes.clear();active=&candidate_writes;
   GuestContext before=d;uint64_t dispatched=candidate_dispatches;
   assert(candidate_budget(&d,0)==0);same_state(before,d);assert(candidate_dispatches==dispatched);assert(candidate_writes.empty());assert(!memcmp(mem,other,sizeof mem));zeros++;
   if(phase==2)break;
   assert(candidate_budget(&d,1)==1);active=&reference_writes;reference_step(&c);same_state(c,d);
   assert(reference_writes.empty()&&candidate_writes.empty());assert(!memcmp(mem,other,sizeof mem));
   unsigned bits=0;for(unsigned bit=0;bit<8;bit++)bits+=(value>>bit)&1;
   assert(c.cf==0&&c.of==0&&c.af==0&&c.zf==(value==0)&&c.sf==(value>>31)&&c.pf==((bits&1)==0));
   if(phase==1)assert(c.rax==eax); // MOV must preserve every defined CMP flag.
  }
  cases++;
 }
 candidate_dispatches=saved_dispatches;
 fprintf(stderr,"T2898 resume_flags cases=%u zero_quota=%u one_quota=%u pcs=e90700,e90704,e90706 PASS\n",cases,zeros,cases*2);
}
