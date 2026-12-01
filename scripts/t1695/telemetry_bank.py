from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parent;T=Path('/tmp/me1-build/t1695');O=Path('/mnt/v/masseffect/me1-sw2/out/cached-upload-on133')
T.mkdir(parents=True,exist_ok=True)
s=(R/'source/t8_dirty_scanner.h').read_text();a=s.index('    void OnUploadStaged(');b=s.index('\n    Counters TakeFlipCounters',a);method=s[a:b]
backend=(R/'source/backend.cpp').read_text()
abi='\n'.join(l for l in backend.splitlines() if l.startswith('extern "C" int me1_cached_'))
cpp=r"""
#define XXH_INLINE_ALL
#include "cached_hash1695.h"
#include <cassert>
#include <cstddef>
#include <vector>
#include <thread>
#include <cstdio>
using u64=uint64_t;using u8=unsigned char;using VAddr=uint64_t;
namespace T8::Profile {inline int upload;struct Scope {Scope(int){}};}
enum class PageState {KNOWN,OTHER};
struct Scanner {
 static constexpr uint64_t PageSize=16384;
 struct Entry{PageState state=PageState::KNOWN;uint64_t hash{};}entries[3];using ShadowEntry=Entry;
 struct Counters{uint64_t t8_upload_unscanned{},bytes_hashed{};}flip_counters,total_counters;
 void AssertGpuThread(const char*){}
 Entry*FindEntry(uint64_t p){return p/PageSize<3 ? &entries[p/PageSize]:nullptr;}
"""+method+'\n};\n'+abi+r"""
static_assert(sizeof(Me1CachedTelemetry)==48);
static_assert(offsetof(Me1CachedTelemetry,xxh3_bytes)==32);
static_assert(offsetof(Me1CachedTelemetry,frames)==40);
int main(int argc,char**){
 bool on=argc>1;Me1CachedTelemetry t{};
 assert(!me1_cached_snapshot(nullptr));assert(!me1_cached_configure(2));assert(me1_cached_configure(on));
 CachedTelemetry1695::Seal();assert(!me1_cached_configure(!on));
 assert(me1_cached_snapshot(&t));assert(t.abi==1 && t.requested==on && !t.frames && !t.xxh3_bytes && t.upload_type==UINT32_MAX);
 Scanner s;std::vector<uint8_t> v(3*Scanner::PageSize+17,0x33);s.entries[2].state=PageState::OTHER;
 s.OnUploadStaged(0,v.data(),v.size());
 assert(s.entries[0].hash==XXH3_64bits(v.data(),Scanner::PageSize));
 // Unknown page and tail are excluded: only two actual hash calls occurred.
 assert(CachedTelemetry1695::hash_bytes.load()==2*Scanner::PageSize);
 assert(me1_cached_snapshot(&t) && t.xxh3_bytes==0); // current frame not yet published
 CachedTelemetry1695::FrameCompleted();assert(me1_cached_snapshot(&t));assert(t.frames==1 && t.xxh3_bytes==2*Scanner::PageSize);
 CachedTelemetry1695::Allocation(true,2,10,true);assert(me1_cached_snapshot(&t));assert(t.effective==on && t.upload_type==2 && t.upload_flags==10);
 CachedTelemetry1695::Allocation(false,3,14,true);assert(me1_cached_snapshot(&t));assert(t.download_type==3);
 CachedTelemetry1695::Allocation(true,1,6,false);CachedTelemetry1695::Fallback();assert(me1_cached_snapshot(&t));assert(t.fallback && !t.effective && t.upload_type==UINT32_MAX && t.upload_flags==UINT32_MAX);
 CachedTelemetry1695::Allocation(false,4,6,false);assert(me1_cached_snapshot(&t));assert(t.download_type==UINT32_MAX && t.download_flags==UINT32_MAX);
 // Each completed endpoint adds exactly one known byte total; reader must never see a torn pair.
 std::atomic<bool> done=false;const auto initial=t.xxh3_bytes;
 std::thread writer([&]{for(int i=0;i<5000;i++){CachedTelemetry1695::Hashed(64);CachedTelemetry1695::FrameCompleted();}done=true;});
 do {Me1CachedTelemetry r;assert(me1_cached_snapshot(&r));assert(r.xxh3_bytes==initial+(r.frames-1)*64);}while(!done);
 writer.join();assert(me1_cached_snapshot(&t));assert(t.frames==5001);
 printf("PASS ABI v1, %s actual XXH3, skipped pages/tail, endpoint publication, late configure rejection, effective/mixed/fallback and concurrent snapshot\n",on?"ON":"OFF");
}
"""
(T/'telemetry-bank.cpp').write_text(cpp)
include='/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash'
cmd=['g++','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(R/'source'),'-I'+include,str(T/'telemetry-bank.cpp'),'-o',str(T/'telemetry-bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'telemetry-bank-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
logs=[]
for args in [[],['ON']]:
 p=subprocess.run([str(T/'telemetry-bank')]+args,capture_output=True,text=True);logs.append(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(O/'telemetry-bank.log').write_text(''.join(logs));print(''.join(logs))
c=r"""
#include "telemetry-contract.h"
_Static_assert(sizeof(Me1CachedTelemetry)==48,"ABI size");
_Static_assert(offsetof(Me1CachedTelemetry,xxh3_bytes)==32,"ABI bytes");
_Static_assert(offsetof(Me1CachedTelemetry,frames)==40,"ABI frames");
int abi_c_link(Me1CachedTelemetry *p){return me1_cached_snapshot(p);}
"""
(T/'abi.c').write_text(c);p=subprocess.run(['gcc','-std=c11','-Wall','-Werror','-I'+str(R/'source'),'-c',str(T/'abi.c'),'-o',str(T/'abi.o')],capture_output=True,text=True);assert p.returncode==0,p.stderr
(O/'telemetry-bank-result.json').write_text(json.dumps({'status':'PASS','abi':1,'size':48,'offset_xxh3_bytes':32,'offset_frames':40,'modes':['OFF','ON'],'scope':'real XXH3 via literal OnUploadStaged with mocked page lookup and profile timer; actual exported C functions extracted from backend; allocation reports and completed-present events injected; ASan UBSan. No physical GPU/cache test.'},indent=2))
