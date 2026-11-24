#include <cassert>
#include <cstdio>
#include <cstdlib>
#include "common/lru_cache.h"
using Cache=Common::LeastRecentlyUsedCache<unsigned,unsigned long long>;
int main(int argc,char**) {
 const bool pristine=argc>1;
 {
  Cache cache;for(unsigned i=0;i<585;i++)cache.Insert(i,0);
  unsigned calls=0,stops=0;
  cache.ForEachItemBelow(0,[&](unsigned)->bool{++calls;if(calls>512){++stops;return true;}return false;});
  assert(calls==(pristine?585u:513u) && stops==(pristine?73u:1u));
  std::printf("limit visits=%u examined=512 guard=%u\n",calls,stops);
 }
 if(pristine)return 0;
 {
  Cache cache;for(unsigned i=0;i<640;i++)cache.Insert(i,0);
  unsigned visits=0,omitted=0,evicted=0,guard=0;
  cache.ForEachItemBelow(0,[&](unsigned i)->bool{
   ++visits;if(evicted==64){++guard;return true;}
   if(i<64)++omitted;else ++evicted;return false;
  });
  assert(visits==129 && omitted==64 && evicted==64 && guard==1);
 }
 {
  Cache cache;for(unsigned i=0;i<585;i++)cache.Insert(i,0);
  unsigned calls=0;cache.ForEachItemBelow(0,[&](unsigned){++calls;});assert(calls==585);
 }
 {
  Cache cache;size_t ids[585];for(unsigned i=0;i<585;i++)ids[i]=cache.Insert(i,0);
  unsigned calls=0;cache.ForEachItemBelow(0,[&](unsigned i)->bool{cache.Free(ids[i]);return ++calls==512;});
  assert(calls==512);unsigned left=0;cache.ForEachItemBelow(0,[&](unsigned){++left;});assert(left==73);
 }
 {
  Cache cache;cache.Insert(0,0);cache.Insert(1,1);unsigned calls=0;
  auto callback=[&](unsigned&)->bool{++calls;return false;};
  cache.ForEachItemBelow(0,callback);assert(calls==1);
 }
 std::puts("LRU_CALLBACK_CONTRACT_PASS bool void delete-current cutoff lvalue");
}
