import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
BANK = Path(os.environ.get("T464_PC_BANK", "/home/icasula/e1-t427-pc-bank"))
spec = importlib.util.spec_from_file_location("t419", ROOT / "scripts/t419_eop_overlay.py")
overlay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlay)

class DeferredFenceTest(unittest.TestCase):
    def test_gpu_tick_and_fifo(self):
        source = overlay.transform((BANK / "coherent/src/video_core/amdgpu/liverpool.cpp").read_text())
        switch, other = source.split("\n#else\n", 1)
        baseline = (BANK / "coherent/src/video_core/amdgpu/liverpool.cpp").read_text()
        self.assertEqual(other, baseline.split("\n#else\n", 1)[1])
        for opcode, end in (("EventWriteEop", "DmaData"), ("ReleaseMem", "EventWrite")):
            body = switch[switch.index("case PM4ItOpcode::" + opcode + ":"):]
            body = body[:body.index("case PM4ItOpcode::" + end + ":")]
            self.assertLess(body.index("ProcessDownloadImages()"), body.index("DeferPriorityOperation"))
            self.assertLess(body.index("DeferPriorityOperation"), body.index("rasterizer->Flush()"))
        eop = source[source.index("case PM4ItOpcode::EventWriteEop:"):]
        eop = eop[eop.index("                if (rasterizer) {\n                    const auto packet"):eop.index("                break;\n            }")]
        release = source[source.index("case PM4ItOpcode::ReleaseMem:"):]
        release = release[release.index("            if (rasterizer && release_mem"):release.index("            break;\n        }\n        case PM4ItOpcode::EventWrite:")]
        fixture = r"""
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <memory>
#include <queue>
#include <semaphore>
#include <vector>
using u32 = uint32_t;
using u64 = uint64_t;
using u16 = uint16_t;
using VAddr = uint64_t;
#define UNREACHABLE() std::abort()
enum class DataSelect { None, Data32Low, Data64, GpuClock64, PerfCounter, GdsMemStore };
enum class InterruptSelect { None, IrqOnly, IrqWhenWriteConfirm, IrqUndocumented };
template<class T> struct Bits { T v; T Value() const { return v; } };
u64 GetGpuClock64() { return 123; }
u64 GetGpuPerfCounter() { return 456; }
std::vector<int> events; std::atomic<unsigned long long> t419_eop_finishes{0};
namespace Platform {
enum class InterruptId { GfxEop = 1 };
struct IrqC { static IrqC* Instance() { static IrqC i; return &i; }
void Signal(InterruptId id) { events.push_back(int(id)); } };
}
namespace T8 { u64 GuestOffset(void* p) { return reinterpret_cast<u64>(p); } }
namespace Core { struct Memory { static Memory* Instance() { static Memory m; return &m; }
bool backed = false;
bool TryWriteBacking(void* dst, const void* src, u32 size) {
 if (!backed) return false;
 std::memcpy(dst, src, size); return true;
} }; }
struct Scheduler {
 std::queue<std::function<void()>> queue;
 int flushes = 0;
 void DeferPriorityOperation(std::function<void()> f) { queue.push(std::move(f)); }
 void complete_tick() { assert(!queue.empty()); auto f=std::move(queue.front());queue.pop();f(); }
};
struct Rasterizer {
 Scheduler sched; int finishes = 0; int invalidations = 0;
 Scheduler& GetScheduler() { return sched; }
 void Flush() { ++sched.flushes; if(T8::Diag::Get(T8_DIAG_EOP)==T8_EOP_FINISH) while(!sched.queue.empty()) sched.complete_tick(); }
 void Finish() { ++finishes; }
 void InvalidateMemory(u64, u32) { ++invalidations; }
 void CopyBuffer(VAddr, u16, u32, bool, bool) {}
};
struct Eop {
 void* address; u64 data; int irq;
 template<class W, class I> void SignalFence(W write, I signal) const { write(address,data,4); if (irq) signal(); }
};
struct Release {
 void* address; u64 data;
 Bits<DataSelect> data_sel;
 Bits<InterruptSelect> int_sel;
 template<class T> T Address() const { return reinterpret_cast<T>(address); }
 u32 DataDWord() const { return u32(data); }
 u64 DataQWord() const { return data; }
 template<class I, class G> void SignalFence(I signal, G) const { if(int_sel.Value()!=InterruptSelect::None) signal(); }
};
struct CP {
 Rasterizer* rasterizer;
 std::queue<std::function<void()>> commands;
 struct { int pipe_id = 2; } queue;
 template<bool wait, class F> void SendCommand(F f) { static_assert(!wait);commands.push(f); }
 void eop(const Eop* event_eop) {
EOP_BODY
 }
 void release(const Release* release_mem) {
RELEASE_BODY
 }
};
int main() {
 Rasterizer raster; CP cp{&raster};
 u32 a=0, b=0, c=0;
 Eop e1{&a,11,1}; Release e2{&b,22,{DataSelect::Data32Low},{InterruptSelect::IrqWhenWriteConfirm}};
 Eop e3{&c,33,1};
 cp.eop(&e1); cp.release(&e2); cp.eop(&e3);
 assert(a==0 && b==0 && c==0 && events.empty());
 assert(raster.finishes==0 && raster.sched.flushes==3);
 e1.data=99; e2.data=99; e3.data=99;
 raster.sched.complete_tick();
 assert(a==11 && b==0 && c==0 && events==std::vector<int>{1});
 raster.sched.complete_tick();
 assert(a==11 && b==22 && c==0 && (events==std::vector<int>{1,2}));
 raster.sched.complete_tick();
 assert(c==33 && (events==std::vector<int>{1,2,1}));
 assert(raster.finishes==0 && cp.commands.size()==3);
 Core::Memory::Instance()->backed=true;
 u64 wide=0;
 Release e4{&wide,0x1122334455667788ULL,{DataSelect::Data64},{InterruptSelect::None}};
 cp.release(&e4);
 assert(wide==0 && events.size()==3);
 raster.sched.complete_tick();
 assert(wide==0x1122334455667788ULL && events.size()==3);
 Release e5{nullptr,0,{DataSelect::None},{InterruptSelect::IrqWhenWriteConfirm}};
 cp.release(&e5);
 assert(events.size()==3);
 raster.sched.complete_tick();
 assert((events==std::vector<int>{1,2,1,2}));
 assert(raster.finishes==0);
 T8::Diag::options[T8_DIAG_EOP]=T8_EOP_FINISH;
 a=0;b=0;cp.eop(&e1);cp.release(&e2);
 assert(a==99 && b==99 && raster.finishes==2 && t419_eop_finishes==2);
}

""".replace("EOP_BODY", eop).replace("RELEASE_BODY", release)
        with tempfile.TemporaryDirectory(prefix="t464-", dir=BANK) as temp:
            cpp = Path(temp) / "test.cpp"
            exe = Path(temp) / "test"
            cpp.write_text('#include "t8_diag_switches.h"\n#include "t8_frame_profile.h"\n'+fixture)
            subprocess.run(["c++", "-std=c++20", "-pthread", "-I"+str(ROOT/"runtime/switch/source"), "-I"+str(Path(__file__).resolve().parents[1]/"include"), str(cpp), "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)

if __name__ == "__main__":
    unittest.main()
