#include "t633_resolution_measure.h"
#include <cassert>
#include <set>
std::set<unsigned> ids;unsigned batches;
extern "C" int lift_t633_enqueue(const char* p,size_t n){assert(n<=32768);assert(strstr(p,"selected_boot=Original"));++batches;return 1;}
int main(){for(unsigned w=0;w<32;w++){T633::collector.next=0;for(unsigned i=0;i<100;i++){assert(T633::Begin());T633::collector.pending.width=i+1;T633::Commit();}for(auto s:T633::collector.samples)ids.insert(s.width);T633::Flush();assert(!T633::Begin());}assert(ids.size()>30);printf("PASS cadence 5s batches=%u rotating_ids=%zu bytes_per_batch<=32768 Original\n",batches,ids.size());}
