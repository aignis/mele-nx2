#pragma once
#include <cstdint>
#include <cstddef>
namespace SlmArena {
bool Register(void* arena,void* mem_free);
void Start();
void Refresh();
int BeforeMalloc(size_t bytes,const void* stack,const void* pc);
void AfterMalloc(int token,void* pointer);
void Freed(void* pointer);
const uint32_t* Resolve(uint64_t va,uint64_t bytes);
#ifdef SLM_ARENA_TEST
void TestRegister(void* arena,void* owner_lock,void* owner_unlock);
#endif
}
