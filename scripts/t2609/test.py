"""Exercise production stable storage and intrusive LRU; compiler and runtime failures are fatal."""
from pathlib import Path
import subprocess,sys,json,hashlib
r=Path(sys.argv[1]).resolve();o=Path(sys.argv[2]).resolve();o.mkdir(parents=True,exist_ok=True)
w=Path('/tmp/me1-build/t2607-tests');(w/'common').mkdir(parents=True,exist_ok=True)
(w/'common/assert.h').write_text('#pragma once\n#include <cstdlib>\n#define ASSERT_MSG(x,...) do { if(!(x)) std::abort(); } while(0)\n#define DEBUG_ASSERT(x) ASSERT_MSG(x)\n')
source=r'''
#include <functional>
#include <limits>
#include <cassert>
#include <list>
#include <random>
#include <vector>
#include <cstdio>
#include "common/stable_slot_vector.h"
#include "common/intrusive_lru_cache.h"
struct Entry : Common::LRUNode<> {
 static inline int alive=0;
 int id;
 char padding[480]{};
 Entry(int n):id(n){++alive;}
 ~Entry(){--alive;}
 Entry(const Entry&)=delete;
 Entry(Entry&&)=delete;
};
int main(int argc,char**) {
 if(argc>1){Common::StableSlotVector<Entry> s(2);s.Insert(0);s.Insert(1);s.Insert(2);return 77;}
 std::mt19937 rng(2607);size_t checks=0;
 for(unsigned cap:{3,16384}){
  Common::StableSlotVector<Entry> pool(cap);assert(pool.AllocatedBytes()==sizeof(pool));Common::LRUCache<Entry> lru;
  std::list<std::pair<int,u64>> model;
  std::vector<Common::SlotId> ids(cap);std::vector<Entry*> ptrs(cap,nullptr);
  unsigned n=cap==3?3:12000;u64 tick=0;
  for(unsigned i=0;i<n;++i){ids[i]=pool.Insert(i);ptrs[i]=&pool[ids[i]];lru.Insert(*ptrs[i],++tick);model.emplace_back(i,tick);}
  // Growth crosses 2 MiB boundaries while all intrusive links remain live.
  for(unsigned i=0;i<n;++i){assert(ptrs[i]==&pool[ids[i]]);++checks;}
  for(unsigned op=0;op<100000;++op){
   unsigned id=rng()%n;
   if(op%3==0){lru.Free(pool[ids[id]]);pool.Erase(ids[id]);assert(!pool.IsAllocated(ids[id]));
    model.remove_if([&](auto e){return e.first==int(id);});
    auto old=ids[id];ids[id]=pool.Insert(id);assert(ids[id]==old);assert(&pool[ids[id]]==ptrs[id]);
    lru.Insert(pool[ids[id]],++tick);model.emplace_back(id,tick);
   }else{
    u64 t=(op%7)?++tick:pool[ids[id]].tick;
    if(t>pool[ids[id]].tick){model.remove_if([&](auto e){return e.first==int(id);});model.emplace_back(id,t);}
    lru.Touch(pool[ids[id]],t);
   }
   if(op%1000==0){
    std::vector<int> got,expected;u64 limit=tick-n/2;
    lru.ForEachItemBelow(limit,[&](Entry& e){got.push_back(e.id);});
    for(auto e:model){if(e.second>limit)break;expected.push_back(e.first);}
    assert(got==expected);++checks;
    got.clear();lru.ForEachItemBelow(tick,[&](Entry& e){got.push_back(e.id);return true;});
    assert(got.size()==1&&got[0]==model.front().first);++checks;
   }
  }
  // GC may unlink and destroy the current object during traversal.
  size_t freed=0;lru.ForEachItemBelow(tick,[&](Entry& e){auto id=pool.GetSlotId(e);lru.Free(e);pool.Erase(id);++freed;return false;});
  assert(freed==n&&pool.Size()==0&&Entry::alive==0);
  lru.ForEachItemBelow(tick,[&](Entry&){std::abort();});
  assert(!pool.IsAllocated(Common::SlotId{}));assert(!pool.IsAllocated(Common::SlotId{cap}));
  pool.ResizeDestructive(2);pool.Insert(999);assert(Entry::alive==1);
 }
 assert(Entry::alive==0);
 printf("PASS stable addresses, 200000 model operations, GC unlink/destruction, reuse, bool stop, lifetime; %zu checks\n",checks);
}
'''
(w/'bank.cpp').write_text(source)
cmd=['clang++-19','-std=c++23','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(w),'-I'+str(r/'renderer/base133/base'),str(w/'bank.cpp'),'-o',str(w/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(o/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(w/'bank')],capture_output=True,text=True);(o/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
q=subprocess.run([str(w/'bank'),'exhaustion'],capture_output=True,text=True);assert q.returncode==-6,q.returncode
files=['common/stable_slot_vector.h','common/intrusive_lru_cache.h','common/slot_vector.h']
result=dict(status='PASS_ASAN_UBSAN',command=cmd,output=p.stdout,exhaustion_returncode=q.returncode,source_headers={f:hashlib.sha256((r/'renderer/base133/base'/f).read_bytes()).hexdigest() for f in files},limits=['Host allocator/assert stubs; no Vulkan device or physical Switch acceptance.'])
(o/'bank.json').write_text(json.dumps(result,indent=2)+'\n');print(p.stdout,end='')
