from pathlib import Path
import subprocess,json
R=Path('/mnt/v/masseffect/me1-sw2/out/cached-upload-on133');T=Path('/tmp/me1-build/t1701/integration-host');O=Path('/mnt/v/masseffect/me1-sw2/out/135-cached-upload-prepared');T.mkdir(parents=True,exist_ok=True)
s=(R/'source/t8_dirty_scanner.h').read_text()
a=s.index('    void Scan(VAddr');b=s.index('\n    u64 OnUploadStaged(',a);scan=s[a:b]
a=b;b=s.index('\n    Counters TakeFlipCounters',a);upload=s[a:b]
backend=(R/'source/backend.cpp').read_text();abi='\n'.join(l for l in backend.splitlines() if l.startswith('extern "C" int me1_cached_'))
cpp=r"""
#define XXH_INLINE_ALL
#include "cached_hash1695.h"
#include <cassert>
#include <cstddef>
#include <vector>
#include <thread>
#include <cstdio>
#include <limits>
using u64=uint64_t;using u8=unsigned char;using VAddr=uint64_t;
namespace T8 {inline std::vector<u8> guest(4*16384,0x71);inline int guest_reads=0;const u8*GuestToHost(u64 p,u64){++guest_reads;return guest.data()+p;}}
namespace T8::Profile {inline int upload,scan,pages_never,pages_known_rehash;struct Scope {Scope(int){}};}
constexpr int T8_DIAG_HASH=0,T8_HASH_TRACKED=3;
namespace T8::Diag {int Get(int){return 0;}}
namespace T400 {inline int scan_initial,scan_changed;}
enum class PageState {KNOWN,OTHER,NEVER};
struct Scanner {
 static constexpr uint64_t PageSize=16384,PageMask=PageSize-1,SafetyFrames=32;
 struct Entry{PageState state=PageState::NEVER;uint64_t hash{},gen{},verified_frame{};}entries[3];using ShadowEntry=Entry;
 struct Counters{uint64_t t8_upload_unscanned{},bytes_hashed{},t8_scan_unmapped{},gen_skips{},t8_never_gpu_modified{},invalidations{};}flip_counters,total_counters;
 bool rasterizer=true,invalidate_fn=true;u64 last_ext{},g_gen=1,scan_frame=1;std::atomic<u64>g_ext_epoch{0};
 bool(*is_gpu_image_modified_fn)(bool,u64,u64)=nullptr;bool(*is_gpu_modified_fn)(bool,u64,u64)=nullptr;
 void AssertGpuThread(const char*){}void DrainPendingUnmaps(){}bool IsPageReadable(u64 p){return p/PageSize<3;}
 Entry*FindEntry(uint64_t p){return p/PageSize<3 ? &entries[p/PageSize]:nullptr;}
 Entry&GetOrCreateEntry(u64 p){return *FindEntry(p);}bool ConsumeDirty(u64){return false;}void MarkDirty(u64,u64){}bool InvalidateFromScan(u64){return true;}
 const u8*PageHostPtr(u64 p){return T8::GuestToHost(p,PageSize);}
"""+scan+upload+'\n};\n'+abi+r"""
static_assert(sizeof(Me1CachedTelemetry)==48);
static_assert(offsetof(Me1CachedTelemetry,xxh3_bytes)==32 && offsetof(Me1CachedTelemetry,frames)==40);
int main(int argc,char**){
 bool on=argc>1;Me1CachedTelemetry t{};assert(!me1_cached_snapshot(nullptr));assert(!me1_cached_configure(2));assert(me1_cached_configure(on));CachedTelemetry1695::Seal();assert(!me1_cached_configure(!on));
 // Reservations alone (including unrelated Upload and failed-cache fallback) are not read evidence.
 CachedTelemetry1695::Track(1,1,6,false,false);
 CachedTelemetry1695::Track(2,on?2:1,on?10:6,on,false);
 CachedTelemetry1695::Track(3,99,6,false,on);
 CachedTelemetry1695::Consumed(3,0);
 Scanner s;s.Scan(0,Scanner::PageSize);assert(T8::guest_reads==1);
 assert(s.entries[0].hash==XXH3_64bits(T8::guest.data(),Scanner::PageSize));
 assert(s.total_counters.bytes_hashed==Scanner::PageSize);assert(CachedTelemetry1695::hash_bytes.load()==0);
 CachedTelemetry1695::FrameCompleted();assert(me1_cached_snapshot(&t));assert(t.frames==1 && t.xxh3_bytes==0 && t.upload_type==UINT32_MAX && !t.effective && !t.fallback);
 // Same actual hash function, now reading staging: only KNOWN complete pages count.
 s.entries[1].state=PageState::KNOWN;s.entries[2].state=PageState::OTHER;
 std::vector<uint8_t> v(3*Scanner::PageSize+17,0x33);
 const auto bytes=s.OnUploadStaged(0,v.data(),v.size());assert(bytes==2*Scanner::PageSize);
 CachedTelemetry1695::Consumed(2,bytes);
 assert(s.entries[0].hash==XXH3_64bits(v.data(),Scanner::PageSize));
 assert(s.total_counters.bytes_hashed==3*Scanner::PageSize);
 assert(CachedTelemetry1695::hash_bytes.load()==2*Scanner::PageSize);
 assert(me1_cached_snapshot(&t) && t.xxh3_bytes==0 && t.upload_type==(on?2u:1u) && t.effective==on && !t.fallback);
 CachedTelemetry1695::FrameCompleted();assert(me1_cached_snapshot(&t));assert(t.frames==2 && t.xxh3_bytes==2*Scanner::PageSize);
 // Unhashed fallback remains excluded. A real temporary read with a distinct type makes UNKNOWN.
 CachedTelemetry1695::Consumed(3,0);assert(me1_cached_snapshot(&t) && !t.fallback);
 CachedTelemetry1695::Track(4,4,10,true,false);
 auto temp_bytes=s.OnUploadStaged(0,v.data(),Scanner::PageSize);CachedTelemetry1695::Consumed(4,temp_bytes);
 assert(me1_cached_snapshot(&t) && t.upload_type==UINT32_MAX && t.upload_flags==UINT32_MAX);
 // A failed-cache allocation contributes fallback only once actually read by the hash.
 auto fallback_bytes=s.OnUploadStaged(0,v.data(),Scanner::PageSize);CachedTelemetry1695::Consumed(3,fallback_bytes);
 assert(me1_cached_snapshot(&t) && t.fallback==on && !t.effective);
 CachedTelemetry1695::Forget(3);assert(!CachedTelemetry1695::UploadMetadataMap().contains(3));
 CachedTelemetry1695::Allocation(false,3,14,true);assert(me1_cached_snapshot(&t) && t.download_type==3);
 CachedTelemetry1695::FrameCompleted();assert(me1_cached_snapshot(&t));assert(t.frames==3 && t.xxh3_bytes==4*Scanner::PageSize);
 std::atomic<bool> done=false;const auto initial=t.xxh3_bytes;
 std::thread writer([&]{for(int i=0;i<5000;i++){CachedTelemetry1695::Hashed(64);CachedTelemetry1695::FrameCompleted();}done=true;});
 do {Me1CachedTelemetry r;assert(me1_cached_snapshot(&r));assert(r.xxh3_bytes==initial+(r.frames-3)*64);}while(!done);
 writer.join();assert(me1_cached_snapshot(&t) && t.frames==5003);
 printf("PASS %s: literal guest Scan excluded; staging actual XXH3 only; existing counters preserved; unread/unrelated Upload excluded; temporary mixed UNKNOWN; read fallback; coherent ABI snapshot\n",on?"ON":"OFF");
}
"""
cpp=cpp.replace('bool on=argc>1;', 'bool on=argc>1;').replace('CachedTelemetry1695::Seal();', 'assert(me1_cached_ui_select(on));assert(me1_cached_ui_freeze());CachedTelemetry1695::Seal();',1)
cpp=cpp.replace('// Same actual hash function', 'me1_cached_ui_window();\n // Same actual hash function')
cpp=cpp.replace('assert(t.frames==2 && t.xxh3_bytes==2*Scanner::PageSize);', 'assert(t.frames==2 && t.xxh3_bytes==2*Scanner::PageSize);me1_cached_ui_window();char line[512];me1_cached_ui_line(line,sizeof line);assert(strstr(line,"0.031 MiB/frame"));assert(strstr(line,on?"Cached ON":"Cached OFF"));')
cpp=cpp.replace('#include <limits>', '#include <limits>\n#include <cstring>\nextern "C" void lift_overlay_log(const char*,...){}')
subprocess.run(['gcc','-std=c11','-I'+str(R/'runtime-ui-source'),'-c',str(R/'runtime-ui-source/cached_ui.c'),'-o',str(T/'cached_ui.o')],check=True)
(T/'telemetry-bank.cpp').write_text(cpp)
include='/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash'
p=subprocess.run(['g++','-std=c++23','-O1','-g','-pthread','-I'+str(R/'source'),'-I'+include,str(T/'telemetry-bank.cpp'),str(T/'cached_ui.o'),'-o',str(T/'telemetry-bank')],capture_output=True,text=True)
(O/'integration-host-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
logs=[]
for args in [[],['ON']]:
 p=subprocess.run([str(T/'telemetry-bank')]+args,capture_output=True,text=True);logs.append(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(O/'integration-host.log').write_text(''.join(logs));print(''.join(logs))
(O/'integration-host.json').write_text(json.dumps({'status':'PASS','abi':1,'size':48,'offset_xxh3_bytes':32,'offset_frames':40,'modes':['OFF','ON'],'scope':'literal Scan and OnUploadStaged, real XXH3, GuestToHost/page lookup mocked; actual exported C functions retained; allocation metadata and frame endpoints injected; Native host integration plus actual cached UI freeze/snapshot/window at 0.031 MiB/frame OFF/ON. No physical GPU/cache test.'},indent=2))
