#include "contract.h"
#include <vector>
struct Write {uint64_t address;std::vector<uint8_t> bytes;};
static std::vector<Write> reference_writes,candidate_writes;
static std::vector<Write>* active;
static uint64_t reference_dispatches,candidate_dispatches,zero_checks,checkpoints,writes_compared,interior_cuts;
static bool interior_seen[3];
static uint64_t candidate_budget_calls;
extern "C" void t2893_dispatch(){candidate_dispatches++;}
void reference_step(GuestContext*);
extern "C" void t2893_write(uint64_t a,const void*v,size_t n){assert(active);active->push_back({a,std::vector<uint8_t>((const uint8_t*)v,(const uint8_t*)v+n)});}
static void same_state(GuestContext a,GuestContext b){a.mem_base=nullptr;b.mem_base=nullptr;assert(!memcmp(&a,&b,sizeof a));}
static bool run(GuestContext&c,unsigned quota){
 Arena shadow(c.mem_size);memcpy(shadow.data(),c.mem_base,c.mem_size);
 GuestContext d=c;d.mem_base=shadow.data();unsigned round=0;
 static const unsigned schedule[]={1,2,3,7,31};
 while(c.rip!=0x1234cafe){
  if(!quota){same_state(c,d);assert(!memcmp(c.mem_base,d.mem_base,c.mem_size));return false;}
  if(c.rip==0x300000){
   if(!seen[c.rip]){seen[c.rip]=1;unique_pcs++;}
   callbacks++;c.rax=d.rax=1;
   memcpy(&c.rip,c.mem_base+c.rsp,8);memcpy(&d.rip,d.mem_base+d.rsp,8);c.rsp+=8;d.rsp+=8;quota--;continue;
  }
  reference_writes.clear();candidate_writes.clear();active=&candidate_writes;
  uint64_t dispatch_before=candidate_dispatches;
  GuestContext before=d;assert(candidate_budget(&d,0)==0);assert(candidate_dispatches==dispatch_before);same_state(before,d);assert(candidate_writes.empty());zero_checks++;
  unsigned budget=schedule[round++%5];if(budget>quota)budget=quota;
  uint64_t from=c.rip;
  uint64_t consumed=candidate_budget(&d,budget);candidate_budget_calls++;
  assert(candidate_dispatches>dispatch_before);
  assert(consumed>0&&consumed<=budget);
  active=&reference_writes;
  for(uint64_t k=0;k<consumed;k++){
   assert(c.rip!=0x1234cafe&&c.rip!=0x300000);
   if(!seen[c.rip]){seen[c.rip]=1;unique_pcs++;}
   reference_step(&c);reference_dispatches++;
  }
  quota-=consumed;same_state(c,d);
  assert(reference_writes.size()==candidate_writes.size());
  for(size_t k=0;k<reference_writes.size();k++){assert(reference_writes[k].address==candidate_writes[k].address);assert(reference_writes[k].bytes==candidate_writes[k].bytes);writes_compared++;}
  checkpoints++;
  const uint64_t sources[]={0xe90740,0xe907f0,0x1753e10};
  for(unsigned k=0;k<3;k++)if(budget==1&&consumed==1&&from==sources[k]){interior_cuts++;interior_seen[k]=true;}
 }
 same_state(c,d);assert(!memcmp(c.mem_base,d.mem_base,c.mem_size));return true;
}
