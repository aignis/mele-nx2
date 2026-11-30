// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cerrno>
#include <memory>
#include <semaphore>
#include <utility>

extern "C" int lift_session_cpu_write(const char*, unsigned long);
extern "C" void t33_fatal(const char*, int);
namespace T1259 {
inline bool enabled{}; // Set once by backend creation, before any scheduler/guest.
inline std::atomic<unsigned long long> sequence{};
inline void Record(const char* event, unsigned long long seq, unsigned long long tick) {
    char line[192];
    const int n=std::snprintf(line,sizeof line,
        "T1259_CPU event=%s seq=%llu tick=%llu enabled=%u\n",event,seq,tick,unsigned(enabled));
    if(n<=0 || size_t(n)>=sizeof line || !lift_session_cpu_write(line,n)) {
        t33_fatal("T1259 CPU journal",-1); std::abort();
    }
}
[[noreturn]] inline void Fail(const char* reason, unsigned long long seq, unsigned long long tick) {
    Record(reason,seq,tick); t33_fatal(reason,-1); std::abort();
}
inline void Freeze(const char* path) {
    // Missing = OFF. Invalid/unreadable configuration is never silently OFF.
    errno=0; FILE* f=std::fopen(path,"rb");
    if(!f) { if(errno!=ENOENT) Fail("config_error",0,0); enabled=false; }
    else {
        char b[5]{}; const auto n=std::fread(b,1,sizeof b,f);
        const bool error=std::ferror(f); std::fclose(f);
        if(error || n!=2 || (b[0]!='0' && b[0]!='1') || b[1]!='\n') Fail("config_invalid",0,0);
        enabled=b[0]=='1';
    }
    Record("frozen",0,0);
}
// Called while inserting into the existing priority FIFO. The single consumer
// invokes and returns from every extracted operation before fetching the next.
template<class F> auto Track(F&& callback, unsigned long long tick) {
    const auto seq=++sequence;
    Record("callback_selected",seq,tick);
    return [callback=std::forward<F>(callback),seq,tick]() mutable {
        Record("callback_enter",seq,tick);
        callback();
        Record("callback_return",seq,tick);
    };
}
struct Witness {
    std::binary_semaphore done{0};
    unsigned long long seq{}, tick{};
};
template<class Scheduler> auto EnqueueWitness(Scheduler& scheduler) {
    auto w=std::make_shared<Witness>();
    w->tick=scheduler.CurrentTick();
    w->seq=++sequence;
    Record("witness_queued",w->seq,w->tick);
    scheduler.DeferPriorityOperation([w]{
        Record("witness_callback",w->seq,w->tick);
        w->done.release();
    });
    return w;
}
template<class Rep,class Period>
void Wait(const std::shared_ptr<Witness>& w,std::chrono::duration<Rep,Period> timeout) {
    Record("witness_wait",w->seq,w->tick);
    if(!w->done.try_acquire_for(timeout)) Fail("witness_timeout",w->seq,w->tick);
    Record("witness_return",w->seq,w->tick);
}
template<class Scheduler,class Flush> void AfterPublication(Scheduler& scheduler,Flush flush) {
    if(!enabled) { flush(); return; }
    auto witness=EnqueueWitness(scheduler); // after publication, before Flush
    flush(); // existing submit; no extra Finish or timeline wait
    Wait(witness,std::chrono::seconds(30)); // no queue/submit mutex held
}
template<class Scheduler,class Flush,class Publish>
void PostPublication(Scheduler& scheduler,Flush flush,Publish publish) {
    if(!enabled) {scheduler.DeferPriorityOperation(std::move(publish));flush();return;}
    const auto seq=++sequence;
    const auto tick=scheduler.CurrentTick();
    Record("publication_queued",seq,tick);
    scheduler.DeferPriorityOperation([seq,tick,publish=std::move(publish)]() mutable {
        Record("publication_enter",seq,tick);
        publish();
        Record("publication_return",seq,tick);
    });
    // Single CP owner: the immediately following witness belongs to this
    // publication. Keep its association durable even if the callback is fast.
    Record("publication_witness_next",seq,tick);
    AfterPublication(scheduler,std::move(flush));
}
}
