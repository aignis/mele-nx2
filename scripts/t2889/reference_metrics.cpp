// T2889: measurement only for the isolated Xbox 360 reference fork.
// Accepted vkQueuePresentKHR cadence, not guest Swap calls or display scanout.
#include <switch.h>
#include <cstdio>
#include <mutex>

extern "C" void T2889ReferencePresent(int result) {
  static std::mutex mutex;
  std::lock_guard<std::mutex> lock(mutex);
  static FILE* file = nullptr;
  static bool attempted = false;
  static unsigned long long frames = 0, last = 0, start = 0;
  static ClkrstSession sessions[3]{};
  static bool opened[3]{};
  if (!attempted) {
    attempted = true;
    file = fopen("sdmc:/switch/masseffect-nx/t2889-present.jsonl", "w");
    if (file) setvbuf(file, nullptr, _IOFBF, 65536);
    if (R_SUCCEEDED(clkrstInitialize())) {
      const PcvModuleId ids[] = {PcvModuleId_CpuBus,PcvModuleId_GPU,PcvModuleId_EMC};
      for (unsigned i=0;i<3;++i) opened[i] = R_SUCCEEDED(clkrstOpenSession(&sessions[i],ids[i],3));
    }
  }
  if (!file) return;  // Full app already has crash/profiler logs; never fabricate samples.
  unsigned long long tick = armGetSystemTick(), freq = armGetSystemTickFreq();
  // Both success and VK_SUBOPTIMAL_KHR mean the present was accepted. Errors
  // are logged but are not counted as rendered/presented frames.
  bool accepted = result == 0 || result == 1000001003;
  if (!accepted) { fprintf(file,"{\"event\":\"present_error\",\"vk_result\":%d,\"tick\":%llu}\n",result,tick); fflush(file); return; }
  if (!start) start = tick;
  ++frames;
  fprintf(file,"{\"event\":\"accepted_present\",\"frame\":%llu,\"tick\":%llu,\"tick_hz\":%llu,\"frame_ms\":%.6f}\n",frames,tick,freq,last?double(tick-last)*1000.0/freq:0.0);
  last = tick;
  if (frames % 300 == 0) {
    u32 hz[3]{}; Result rc[3] = {1,1,1};
    for (unsigned i=0;i<3;++i) if (opened[i]) rc[i] = clkrstGetClockRate(&sessions[i],&hz[i]);
    fprintf(file,"{\"event\":\"clocks\",\"frame\":%llu,\"cpu_hz\":%u,\"gpu_hz\":%u,\"memory_hz\":%u,\"rc\":[%u,%u,%u],\"accepted_fps_since_start\":%.6f}\n",frames,hz[0],hz[1],hz[2],rc[0],rc[1],rc[2],tick>start?double(frames-1)*freq/double(tick-start):0.0);
    fflush(file);
  }
}
