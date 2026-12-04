// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
#include "t3039_sample.h"
extern "C" {
// 0 full, 1 clock-only, 2 aggregation-only (untimed), 3 profile-only,
// 4 detail-only, 5 low-cost totals (no opcode timing or detail).
void r0p_configure(unsigned) noexcept;
unsigned r0p_mode() noexcept;
void r0p_omit(uint64_t) noexcept;
void r0p_begin(const char*) noexcept;
void r0p_end() noexcept;
void r0p_active(unsigned) noexcept;
void r0p_select(uint64_t,unsigned,unsigned) noexcept;
void r0p_count(unsigned,uint64_t) noexcept;
void r0p_bind(uint64_t,uint64_t) noexcept;
uint64_t r0p_ticket(uint64_t) noexcept;
void r0p_frame() noexcept;
void r0p_loss(uint64_t) noexcept;
}
namespace T3018 {
struct Packet;
inline thread_local Packet* current{};
inline thread_local uint64_t ticket{};
inline thread_local bool running{};
inline void Select();
struct Packet {
 Packet* parent; unsigned route,opcode; R0CpuSample cpu{};
 Packet(unsigned r,uint32_t h):parent(current),route(r),opcode((h>>30)==3?((h>>8)&255):256){if(parent)r0s_pause(&parent->cpu);current=this;Select();r0p_count(0,1);r0s_start(&cpu,route,opcode,ticket);}
 ~Packet(){r0s_stop(&cpu);current=parent;Select();if(parent)r0s_resume(&parent->cpu);}
};
inline void Select(){r0p_select(ticket,current?current->route:0,current?current->opcode:257);}
inline Packet* Pause(){if(current)r0s_pause(&current->cpu);r0p_active(0);running=false;auto* p=current;current=nullptr;return p;}
inline void Resume(Packet* p){current=p;Select();running=true;r0p_active(1);if(p)r0s_resume(&p->cpu);}
inline void Enter(uint64_t t){ticket=t;Resume(nullptr);}
inline void Leave(){Pause();ticket=0;}
}
