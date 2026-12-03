"""Reproduce the indirect lifetime hole in the coherent asynchronous port.
Controlled CP consumer; production T2004 copy owner/queue from the cited Git blob.
"""
import pathlib, subprocess, json, hashlib, sys
ROOT = pathlib.Path('/mnt/v/masseffect/me1-sw2')
OUT = ROOT / 'out/t2538'
WORK = pathlib.Path('/tmp/me1-build/t2538-repro')
OUT.mkdir(parents=True, exist_ok=True)
WORK.mkdir(parents=True, exist_ok=True)
G = ['git', '--git-dir=' + str(ROOT / '.git')]
BASE = '6410f4daf9cfc3743f11567be9df98be431606c0'
for name in ['t2004_owned_submit.h', 'lift_videocore_abi.h']:
    data = subprocess.check_output(G + ['show', BASE + ':renderer/base133/layers/01/' + name])
    (WORK / name).write_bytes(data)
cpp = r'''
#include "t2004_owned_submit.h"
#include <cassert>
#include <atomic>
#include <thread>
#include <mutex>
#include <condition_variable>
#include <cstdio>
#include <cstring>
// Controlled PM4 consumer: mirrors F4's recursive INDIRECT_BUFFER address read.
// Host pointers stand in for guest offsets; no Vulkan/renderer equivalence claim.
struct Gpu {
 using CmdBuffer=std::pair<std::span<const uint32_t>,std::span<const uint32_t>>;
 std::vector<CmdBuffer> pairs;
 std::atomic<bool> complete{};
 uint64_t SubmitOwnedGfx(std::span<const CmdBuffer> p,bool& published){pairs.assign(p.begin(),p.end());published=true;return 1;}
 bool IsSubmitComplete(uint64_t){return complete;}
 bool WaitSubmitTicket(uint64_t){return complete;}
 uint32_t consume(std::span<const uint32_t> s){
  if(s[0]==0xc0023f00){
   auto address=uint64_t(s[1])|(uint64_t(s[2]&0xffff)<<32);
   return consume({reinterpret_cast<const uint32_t*>(address),s[3]&0xfffff});
  }
  assert(s.size()==2 && s[0]==0xc0001000);return s[1];
 }
};
int main(){
 Gpu a,b;bool fault=false;T2004::Queue<Gpu> qa,qb;
 uint32_t leaf[]={0xc0001000,11};
 auto p=reinterpret_cast<uintptr_t>(leaf);assert((p>>48)==0);
 uint32_t root[]={0xc0023f00,uint32_t(p),uint32_t(p>>32),2};
 LiftVcSpan d{0x500000,root,4};
 auto range=[](uint64_t,uint64_t){return true;};
 qa.Enqueue(a,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,range);
 // Both CP consumers are blocked: producer reuses the same command allocations.
 leaf[1]=22;
 qb.Enqueue(b,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,range);
 root[0]=0; // top-level snapshots must survive immediate source reuse
 auto got_a=a.consume(a.pairs[0].first),got_b=b.consume(b.pairs[0].first);
 assert(got_a==22 && got_b==22); // A must have observed 11 for snapshot semantics.
 assert(qa.Size()==1 && qb.Size()==1); // retaining owners does not fix indirect reads
 a.complete=true;b.complete=true;qa.Wait(a);qb.Wait(b);
 assert(qa.empty() && qb.empty() && !fault);
 puts("REPRODUCED: top-level copy retained through ticket; indirect A expected 11 got 22; B got 22");
}
'''
(WORK / 'repro.cpp').write_text(cpp)
rows=[]
for san,flags in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined'])]:
    for phase,cmd in [('compile',['clang++-19','-std=c++23','-O1','-g',*flags,str(WORK/'repro.cpp'),'-o',str(WORK/san)]),('run',[str(WORK/san)])]:
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
        (OUT/f'{san}-{phase}.log').write_text(p.stdout+p.stderr)
        rows.append(dict(sanitizer=san,phase=phase,returncode=p.returncode,command=cmd))
        print(san,phase,p.returncode,p.stdout,p.stderr[-1000:] if p.returncode else '',flush=True)
        assert p.returncode==0
(OUT/'reproduction.json').write_text(json.dumps(dict(task='T2538',base_commit=BASE,status='REPRODUCED_INDIRECT_REUSE',commands=rows,source_sha256=hashlib.sha256(cpp.encode()).hexdigest(),limits=['Controlled CP consumer; actual F4 copy owner and queue only','Not a completed fix, not a production renderer execution','Does not exclude additional guest resource lifetime hazards']),indent=2))
