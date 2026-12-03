from pathlib import Path
r=Path('renderer/base133');d=r/'base/video_core/renderer_vulkan'
(d/'r3_metrics.h').write_text('''// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <atomic>
#include <array>
#include <cstdint>
#ifndef R3_TIMING
#define R3_TIMING 1
#endif
namespace Vulkan::R3 {
// Counters are cumulative. Class 1 is an indirect invocation, not a subdraw count.
inline std::array<std::atomic<uint64_t>,4> calls{}, wall_ns{}, bind_calls{}, bind_ns{}, emitted{};
inline std::atomic<uint64_t> live_plans{}, plan_bytes{}, frames{}, cp_cpu_ns{}, cp_valid_frames{};
inline thread_local unsigned object_class{};
template<class Clock> struct ObjectScope {
    unsigned old=object_class, kind; Clock clock; uint64_t start{};
    ObjectScope(unsigned k, Clock c):kind(k),clock(c) { object_class=k; if constexpr(R3_TIMING) start=clock(); }
    ~ObjectScope(){if constexpr(R3_TIMING){wall_ns[kind].fetch_add(clock()-start,std::memory_order_relaxed);calls[kind].fetch_add(1,std::memory_order_relaxed);}object_class=old;}
};
template<class Clock> struct BindScope {
    Clock clock; uint64_t start{}; unsigned kind=object_class;
    explicit BindScope(Clock c):clock(c){if constexpr(R3_TIMING) start=clock();}
    ~BindScope(){if constexpr(R3_TIMING){bind_ns[kind].fetch_add(clock()-start,std::memory_order_relaxed);bind_calls[kind].fetch_add(1,std::memory_order_relaxed);}}
};
} // namespace Vulkan::R3
''')
p=d/'resource_binding_plan.h';s=p.read_text().replace('#include <array>','#include <array>\n#include "r3_metrics.h"')
s=s.replace('        }\n    }\n    auto Stages()', '''        }
        R3::live_plans.fetch_add(1,std::memory_order_relaxed);
        R3::plan_bytes.fetch_add(sizeof(*this),std::memory_order_relaxed);
    }
    ResourceBindingPlan(const ResourceBindingPlan&)=delete;
    ResourceBindingPlan& operator=(const ResourceBindingPlan&)=delete;
    ~ResourceBindingPlan(){
        R3::live_plans.fetch_sub(1,std::memory_order_relaxed);
        R3::plan_bytes.fetch_sub(sizeof(*this),std::memory_order_relaxed);
    }
    auto Stages()''');p.write_text(s)
p=r/'layers/01/vk_rasterizer.cpp';s=p.read_text();s='#include "video_core/renderer_vulkan/r3_metrics.h"\n'+s
for func,k in [('Draw(',0),('DrawIndirect(',1),('DispatchDirect(',2),('DispatchIndirect(',3)]:
 start=0
 while True:
  a=s.find('void Rasterizer::'+func,start)
  if a<0:break
  b=s.index('{',a)+1
  ins='\n    R3::ObjectScope r3_object{'+str(k)+', []{return T8::Profile::Now();}};'
  s=s[:b]+ins+s[b:];start=b+len(ins)
s=s.replace('bool Rasterizer::BindResources(const Pipeline* pipeline) {','bool Rasterizer::BindResources(const Pipeline* pipeline) {\n    R3::BindScope r3_bind{[]{return T8::Profile::Now();}};')
# ResetBindings is only called on the successful command paths; indirect remains invocation-counted.
s=s.replace('    ResetBindings();','    if constexpr(R3_TIMING) R3::emitted[R3::object_class].fetch_add(1,std::memory_order_relaxed);\n    ResetBindings();')
p.write_text(s)
p=r/'layers/01/backend.cpp';s=p.read_text();s='#include "video_core/renderer_vulkan/r3_metrics.h"\n'+s
anchor='  T8::Profile::snapshots.Publish(LiftVcProfile{1,f,cp_frame_ns,'
ins='''  // Same flip interval and actual thread CPU ticks as F4's existing HUD.
  // Bind/object wall timers include waits and must never be added to CP CPU time.
  if constexpr(R3_TIMING) {
   const auto frame=Vulkan::R3::frames.fetch_add(1)+1;
#ifdef __SWITCH__
   if(cp_handle && previous_handle==cp_handle && cp_frame_ns) {
    Vulkan::R3::cp_cpu_ns.fetch_add(cp_frame_ns);
    Vulkan::R3::cp_valid_frames.fetch_add(1);
   }
#endif
   if(frame==1 || frame%256==0) {
    std::fprintf(stderr,"R3_COUNTERS v=1 frame=%llu plans=%llu bytes=%llu cp_cpu_ns=%llu cp_valid_frames=%llu timing=1 units=cumulative indirect=invocations wall_includes_waits=1\\n",
     (unsigned long long)frame,(unsigned long long)Vulkan::R3::live_plans.load(),
     (unsigned long long)Vulkan::R3::plan_bytes.load(),(unsigned long long)Vulkan::R3::cp_cpu_ns.load(),
     (unsigned long long)Vulkan::R3::cp_valid_frames.load());
    for(unsigned k=0;k<4;++k) std::fprintf(stderr,"R3_OBJECT class=%u calls=%llu emitted=%llu wall_ns=%llu bind_calls=%llu bind_ns=%llu\\n",k,
     (unsigned long long)Vulkan::R3::calls[k].load(),(unsigned long long)Vulkan::R3::emitted[k].load(),
     (unsigned long long)Vulkan::R3::wall_ns[k].load(),(unsigned long long)Vulkan::R3::bind_calls[k].load(),
     (unsigned long long)Vulkan::R3::bind_ns[k].load());
   }
  }
'''
assert s.count(anchor)==1;s=s.replace(anchor,ins+anchor);p.write_text(s)
p=d/'vk_pipeline_common.h';s=p.read_text().replace('#include <boost/container/small_vector.hpp>','#include <boost/container/small_vector.hpp>\n#include <optional>');p.write_text(s)
