// SPDX-License-Identifier: GPL-2.0-or-later
#include "t514_budget.h"
#include <cassert>
#include <thread>
#include <vector>
#include <limits>
int main() {
 using namespace T514;
 assert(Reserve(Limit)); assert(!Reserve(1)); Release(Limit);
 assert(!Reserve(std::numeric_limits<uint64_t>::max()));
 std::vector<std::thread> threads;
 for(unsigned i=0;i<16;++i) threads.emplace_back([] {
  for(unsigned j=0;j<10000;++j) if(Reserve(256ull<<20)) {
   assert(committed.load()<=Limit); std::this_thread::yield(); Release(256ull<<20);
  }
 });
 for(auto& t:threads)t.join();
 assert(committed.load()==0);
 assert(Reserve(Limit)); Release(Limit);
}
