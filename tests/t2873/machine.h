#pragma once
#include "clock.h"
#define _Thread_local thread_local
#include "recomp_context.h"
#undef _Thread_local

[[noreturn]] void fail(uint64_t);
// The candidate owns only semantic state; ARM NZCV and register transport are absent.
void tree_step(GuestContext*);

template<class T> struct CheckedMemory {
 GuestContext*c;uint64_t address;
 T read() const {if(address>c->mem_size||sizeof(T)>c->mem_size-address)fail(address);T value;memcpy(&value,c->mem_base+address,sizeof value);return value;}
 operator T() const {return read();}
 CheckedMemory& operator=(T value){if(address>c->mem_size||sizeof(T)>c->mem_size-address)fail(address);memcpy(c->mem_base+address,&value,sizeof value);return *this;}
 CheckedMemory& operator=(const CheckedMemory&other){return *this=other.read();}
};
#undef MEM_U8
#undef MEM_U16
#undef MEM_U32
#undef MEM_U64
#define MEM_U8(a) (CheckedMemory<uint8_t>{ctx,uint64_t(a)})
#define MEM_U16(a) (CheckedMemory<uint16_t>{ctx,uint64_t(a)})
#define MEM_U32(a) (CheckedMemory<uint32_t>{ctx,uint64_t(a)})
#define MEM_U64(a) (CheckedMemory<uint64_t>{ctx,uint64_t(a)})
