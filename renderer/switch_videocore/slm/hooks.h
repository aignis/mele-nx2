#pragma once
#include <cstddef>
#include <cstdint>
namespace SlmHooks {
constexpr uint64_t Limit=32ull*1024*1024;
struct Event { uint64_t seq,kind,a,b,c; int64_t result; };
struct Stats { uint64_t live,peak,allocs,frees,rejected,submits,ticks,events; int error; };
// Frozen and installed only before guest threads; runtime callbacks never log or allocate.
bool Install(void* device);
void Start();
void Stop();
bool Active();
bool Good();
Stats Read();
size_t Events(const Event** out);
void Fault(int code);
struct Backing { uint64_t mem,va,size,per_warp,per_tpc; };
Backing Snapshot();
void Expect(const Backing& b, bool require_slm,uint32_t native_slm,uint32_t code_bytes);
bool Matched();
size_t NativeCode(const void** out);
const uint32_t* Qmd();
bool BeforeSubmit(uint32_t request,const void* control,const void* entries,size_t bytes,uint32_t fd=0);
void AfterSubmit(uint32_t result);
// Public for host tests; not a native allocation proof.
bool Admit(uint64_t bytes);
void Allocated(void* p,uint64_t bytes);
void Freed(void* p);
}
