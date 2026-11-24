// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
#include <cstdio>
#include "lift_trace_sink.h"
#ifdef __SWITCH__
#include <atomic>
extern "C" {
#define u128 nx_u128
#include <switch/kernel/svc.h>
#undef u128
}
#endif
namespace T8::GcTrace {
#pragma pack(push, 1)
struct Request { uint64_t request, address, requested, final_address, final_size; uint32_t sources, origin; };
struct Source { uint64_t request; uint32_t ordinal, id; uint64_t generation, address, size; };
struct Result { uint64_t request; uint32_t id; uint64_t generation; int32_t result; };
#pragma pack(pop)
struct Context { Request request; uint64_t submit; void *data; Source (*source)(void*,uint32_t); Context *previous; };
#ifdef __SWITCH__
// Horizon identification uses SVC, never compiler TLS / TPIDR_EL0. A utility
// allocation on another thread must not inherit the CP's request context.
inline std::atomic<Context*> published_context{nullptr};
inline std::atomic<uint64_t> context_owner{0};
inline uint64_t thread_id() {
    uint64_t id=0;
    return svcGetThreadId(&id,CUR_THREAD_HANDLE)==0 ? id : 0;
}
inline Context *current_context() {
    const uint64_t id=thread_id();
    return id && context_owner.load(std::memory_order_acquire)==id
        ? published_context.load(std::memory_order_acquire) : nullptr;
}
inline void set_context(Context *context) {
    const uint64_t id=thread_id();
    published_context.store(context,std::memory_order_release);
    context_owner.store(context ? id : 0,std::memory_order_release);
}
#else
inline thread_local Context *host_context = nullptr;
inline Context *current_context() { return host_context; }
inline void set_context(Context *context) { host_context=context; }
#endif
inline uint64_t next_request = 0; // unique CP producer; independent of slot reuse
inline bool persist_context(bool (*persist)(const char*,size_t)) {
    const auto *current = current_context();
    if (!current) return true; // utility allocation, outside CreateBuffer
    const auto &c=*current; const auto &r=c.request;
    char line[384];
    int n=std::snprintf(line,sizeof line,"T8_GC_REQUEST request=%llu submit=%llu origin=%u address=%llu requested=%llu final_address=%llu final_size=%llu sources=%u\n",
        (unsigned long long)r.request,(unsigned long long)c.submit,r.origin,
        (unsigned long long)r.address,(unsigned long long)r.requested,
        (unsigned long long)r.final_address,(unsigned long long)r.final_size,r.sources);
    bool ok=n>0 && size_t(n)<sizeof line && persist(line,size_t(n));
    for(uint32_t i=0;i<r.sources;i++) {
        const auto s=c.source(c.data,i);
        n=std::snprintf(line,sizeof line,"T8_GC_SOURCE request=%llu ordinal=%u id=%u generation=%llu address=%llu size=%llu\n",
            (unsigned long long)r.request,i,s.id,(unsigned long long)s.generation,
            (unsigned long long)s.address,(unsigned long long)s.size);
        const bool wrote=n>0 && size_t(n)<sizeof line && persist(line,size_t(n));
        ok=wrote && ok;
    }
    return ok;
}
template<class F> struct Scope {
 Context context;
 Scope(uint64_t submit,uint64_t address,uint64_t requested,uint64_t final_address,uint64_t final_size,uint32_t count,F &source)
 : context{{++next_request,address,requested,final_address,final_size,count,count?2u:1u},submit,&source,
     [](void *data,uint32_t i){return (*static_cast<F*>(data))(i);},current_context()} {
    set_context(&context);
    lift_session_trace_emit(11,submit,0,&context.request,sizeof context.request);
    for(uint32_t i=0;i<count;i++) {
        auto s=context.source(context.data,i);s.request=context.request.request;
        lift_session_trace_emit(12,submit,0,&s,sizeof s);
    }
 }
 void complete(uint32_t id,uint64_t generation,int32_t result) {
    Result r{context.request.request,id,generation,result};
    lift_session_trace_emit(13,context.submit,0,&r,sizeof r);
 }
 ~Scope(){set_context(context.previous);}
};
} // namespace T8::GcTrace
