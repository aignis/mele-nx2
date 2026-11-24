
#include <atomic>
#include <thread>
#include <vector>
#include <cassert>
#include <cstdio>
#include <cstdint>
struct alignas(16) Entry {std::atomic<uint64_t> key{},target{},seq{};} entry;
std::atomic<uint64_t> hits{},attempts{},fills{};
uint64_t index(uint64_t k){return (k^(k>>12))&4095;}
uint64_t target(uint64_t k){return k^0xdeadbeef98765432ULL;}
void publish(uint64_t key){
 auto v=entry.seq.load(std::memory_order_acquire);
 if((v&1)||v==UINT64_MAX-1)return;
 if(!entry.seq.compare_exchange_strong(v,v+1,std::memory_order_acquire,std::memory_order_relaxed))return;
 std::atomic_thread_fence(std::memory_order_release);
 entry.key.store(key,std::memory_order_relaxed);entry.target.store(target(key),std::memory_order_relaxed);
 entry.seq.store(v+2,std::memory_order_release);fills++;
}
bool read(uint64_t key){
 auto v=entry.seq.load(std::memory_order_acquire);if(v&1)return false;
 if(entry.key.load(std::memory_order_relaxed)!=key)return false;
 auto value=entry.target.load(std::memory_order_relaxed);
 std::atomic_thread_fence(std::memory_order_acquire);
 if(v!=entry.seq.load(std::memory_order_relaxed))return false;
 assert(value==target(key));return true;
}
int main(){
 uint64_t a=0x1000,b=a+1;while(index(a)!=index(b))b++;assert(a!=b);
 std::atomic<bool> start=false;std::atomic<int> done=0;std::vector<std::thread> ts;
 for(int w=0;w<2;w++)ts.emplace_back([&,w]{while(!start.load()){};for(int i=0;i<2000000;i++)publish(((i+w)&1)?a:b);done++;});
 for(int r=0;r<4;r++)ts.emplace_back([&]{while(!start.load()){};uint64_t n=0,h=0;while(done<2){h+=read((n&1)?a:b);n++;}attempts+=n;hits+=h;});
 start=true;for(auto& t:ts)t.join();assert(fills>0&&hits>0);
 entry.key=a;entry.target=target(a);entry.seq=UINT64_MAX-1;publish(b);assert(read(a)&&!read(b));
 printf("B2 PASS writers=2 readers=4 same_bucket=%llu fills=%llu reads=%llu hits=%llu broken=0\n",(unsigned long long)index(a),(unsigned long long)fills.load(),(unsigned long long)attempts.load(),(unsigned long long)hits.load());
}
