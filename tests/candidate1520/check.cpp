#include "texture_identity1520.h"
#include <cassert>
#include <thread>
#include <vector>
#include <cstring>
#include <filesystem>
using namespace Texture1520;
static void clean(){enabled=false;capture=false;count=0;frame=0;epoch=0;lost=0;written=0;file_lost=0;}
// Content equivalence is never inferred from slot/address/descriptor alone.
static int equivalent(const Event&a,const Event&b){if(!a.hash_valid || !b.hash_valid)return -1;return a.hash==b.hash && a.size==b.size && a.width==b.width && a.format==b.format;}
int main(){
 Event gated{};gated.kind=Evict;enabled=true;capture=false;Push(gated);Presented(0,1);assert(count==0 && frame==1);clean();
 Event a{};a.kind=Evict;a.uid=1;a.address=4096;a.size=64;a.width=4;a.hash=17;
 Push(a);assert(count==0); // OFF
 enabled=true;capture=true;NewEpoch(1);Presented(0,10);Push(a);
 assert(frame==1 && epoch==1);
 Event b=a;b.uid=2;b.hash=22;Push(b); // Same slot/address, different content
 assert(a.uid!=b.uid && equivalent(a,b)==-1);
 a.hash_valid=b.hash_valid=1;assert(equivalent(a,b)==0);
 Event c=a;c.uid=3;assert(equivalent(a,c)==1 && c.uid!=a.uid); // Synthetic qualified equivalent recreation
 a.hash_valid=c.hash_valid=0;assert(equivalent(a,c)==-1); // Actual legacy hook policy
 Event upload=b;upload.kind=Upload;upload.tick=5;upload.time_ns=12;Push(upload);
 Event out[Capacity];auto n=Take(out,Capacity);assert(n==4);assert(count==1); // pending not emitted
 Presented(4,20);n=Take(out,Capacity);assert(n==1 && out[0].kind==Frame);assert(count==1);
 Presented(5,30);n=Take(out,Capacity);assert(n==2 && out[0].complete_ns==30 && out[0].complete_frame==3 && out[0].frame==1 && out[1].frame==3);
 Push(upload);NewEpoch(40);assert(lost==1);n=Take(out,Capacity);assert(n==1 && out[0].kind==Reset && out[0].epoch==2 && out[0].frame==0);
 // Contention loses events without losing the true presentation count.
 gate.test_and_set();Presented(99,50);Push(a);gate.clear();assert(frame==1 && lost==3);
 for(size_t i=0;i<Capacity+9;++i){Push(a);}assert(count==Capacity && lost==12);Take(out,Capacity);
 clean();enabled=true;capture=true;
 constexpr size_t producers=8,iterations=10000;
 std::atomic<bool> done=false;size_t received=0;
 std::thread consumer([&]{Event batch[32];while(!done.load()){received+=Take(batch,32);std::this_thread::yield();}received+=Take(out,Capacity);});
 std::vector<std::thread> threads;for(size_t k=0;k<producers;++k)threads.emplace_back([&,k]{for(size_t i=0;i<iterations;++i){Event e=a;e.uid=k*iterations+i+1;Push(e);}});
 for(auto& t:threads){t.join();}done=true;consumer.join();assert(received+lost==producers*iterations);
 clean();{
 Writer off("/tmp/t1520-off.bin",false);Push(a);assert(!enabled && !std::filesystem::exists("/tmp/t1520-off.bin"));
 }
 {Writer writer("/tmp/t1520-on.bin",true);assert(enabled);capture=true;for(size_t i=0;i<FileLimit/Capacity+2;++i){for(size_t j=0;j<Capacity;++j)Push(a);writer.Drain();}assert(written==FileLimit && file_lost==2*Capacity);}
 assert(!enabled && std::filesystem::file_size("/tmp/t1520-on.bin")<FileLimit*sizeof(Event)+1024);
 std::puts("PASS OFF, UID/address reuse, equivalent/indeterminate identity, CPU-confirmed completion, frames, losses, resets, 80000 concurrent attempts, writer cap");
}
