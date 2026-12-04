// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "hle_reentry.h"
#include <stdlib.h>
namespace lift_cpp {
// Behavioral port of libc.prx SHA256 0b0cd7be... VA a7240/a7290 (T2932).
// Session-owned, cooperative executor only. No process-exit hook or thread synchronization.
class AtexitRegistry {
 struct Node {Node *older,*newer;uint64_t type,pc,arg,dso;};
 static_assert(sizeof(Node)==0x30,"libc exit node size");
 Node pool[64]{};Node *head=nullptr;size_t pending=0;bool draining=false;
 void *(*reserve)(size_t);void (*release)(void*);
 bool pooled(Node*)const;
 Node *take();
public:
 explicit AtexitRegistry(void *(*allocate)(size_t)=malloc,void (*deallocate)(void*)=free):reserve(allocate),release(deallocate){}
 ~AtexitRegistry();
 AtexitRegistry(const AtexitRegistry&)=delete;
 AtexitRegistry&operator=(const AtexitRegistry&)=delete;
 int32_t add(uint64_t guest_pc);
 size_t size()const{return pending;}
 bool registered_callback(size_t ordinal,uint64_t &pc)const; // Oldest registration first; does not consume nodes.
 // Directed consumer. Pop before invoke, so repeated/reentrant drains cannot rerun a node.
 // Uses current caller argument registers (unspecified by void(void)); never translates guest PC to a host pointer.
 void drain(Executor&,uint64_t fs,uint64_t stack_top);
};
// Compose these before the generic F4 import route; no change to _init_env or global bindings.
bool resolve_atexit(uint64_t pc,Route&);
uint64_t dispatch_atexit(AtexitRegistry&,const Route&,const uint64_t *args);
}
