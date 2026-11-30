#include <texture_identity1520.h>
#include <cassert>
#include <atomic>
#include <thread>
#include <vector>
#include <fstream>
#include <string>
extern "C" void test_status(unsigned);
extern "C" const char* test_raw_status(void);
static std::atomic<bool> paused{},release_pause{};
static thread_local unsigned pause_call;
extern "C" const char* pf_switch_status(void){
 const char* value=test_raw_status();
 if(pause_call && !--pause_call){paused=true;while(!release_pause.load())std::this_thread::yield();}
 return value;
}
using namespace Texture1520;
static void clean(){enabled=false;count=0;frame=0;epoch=0;lost=0;written=0;file_lost=0;
#ifndef OLD_TEST
 accepted=0;gated=0;
#endif
}
int main(){
 Event e{};e.kind=Evict;e.uid=1;Event upload=e;upload.kind=Upload;upload.tick=99;
 clean();test_status(2);enabled=true;
#ifdef OLD_TEST
 capture=true;
 Push(e);Push(upload);test_status(3);Push(e);
 if(count==3){std::puts("REPRODUCED original: RUN -> DONE without presentation admits new event");return 7;}
 return 8;
#else
 Push(e);Push(upload);assert(count==2 && accepted==2);
 test_status(3);Push(e);assert(count==2 && gated==1);
 std::vector<std::thread> producers;
 for(int k=0;k<8;++k)producers.emplace_back([&]{for(int j=0;j<10000;++j)Push(e);});
 for(auto& t:producers)t.join();assert(count==2 && accepted==2 && gated==80001 && lost==0);
 Event out[Capacity];assert(Take(out,Capacity)==1 && out[0].kind==Evict && count==1); // old pending upload survives DONE
 assert(Pending()==1);Presented(98,100);assert(Pending()==1 && accepted==2);
 Presented(99,101);assert(Take(out,Capacity)==1 && out[0].complete_ns==101); // late confirmation of OLD event allowed, no new frame in DONE
 // During RUN: concurrent admitted/lost accounting; after DONE: no new events.
 clean();test_status(2);enabled=true;std::atomic<int> ready{},phase{};std::atomic<bool> stop{};size_t received=0;
 std::thread consumer([&]{Event batch[32];while(!stop.load()){received+=Take(batch,32);std::this_thread::yield();}received+=Take(out,Capacity);});
 producers.clear();
 for(int k=0;k<8;++k)producers.emplace_back([&]{for(int j=0;j<5000;++j)Push(e);++ready;while(!phase.load())std::this_thread::yield();for(int j=0;j<10000;++j)Push(e);});
 while(ready!=8)std::this_thread::yield();test_status(3);auto before=accepted.load();phase=1;
 for(auto& t:producers)t.join();stop=true;consumer.join();assert(accepted==before && gated==80000 && received+lost==40000 && received==accepted);
 // Close overlaps a producer already inside the final RUN admission check.
 clean();test_status(2);paused=false;release_pause=false;
 auto writer=new Writer("/tmp/t1529-close.bin",true);Push(upload);Push(e);
 std::thread in_flight([&]{pause_call=2;Push(e);});while(!paused.load())std::this_thread::yield();
 std::atomic<bool> closed{};std::thread closer([&]{delete writer;closed=true;});
 while(enabled.load())std::this_thread::yield();assert(!closed);test_status(3);
 for(int j=0;j<1000;++j)Push(e);assert(!closed);
 release_pause=true;in_flight.join();closer.join();assert(closed && !enabled && accepted==3 && written==2 && Pending()==1 && lost==0);
 auto final=accepted.load();Push(e);Presented(999,200);assert(accepted==final && Pending()==1);
 std::ifstream f("/tmp/t1529-close.bin",std::ios::binary);std::string bytes((std::istreambuf_iterator<char>(f)),{});
 assert(bytes.find("written=2 lost=0 file_lost=0 pending=1 accepted=3")!=std::string::npos);
 std::puts("PASS effective RUN/DONE, 80000 post-DONE attempts, 40000 concurrent RUN attempts, pending confirmation and concurrent close barrier with complete accounting");
#endif
}
