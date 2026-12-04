// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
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
 Packet* parent; unsigned route,opcode;
 Packet(unsigned r,uint32_t h):parent(current),route(r),opcode((h>>30)==3?((h>>8)&255):256){current=this;Select();r0p_count(0,1);}
 ~Packet(){current=parent;Select();}
};
inline void Select(){r0p_select(ticket,current?current->route:0,current?current->opcode:257);}
inline Packet* Pause(){r0p_active(0);running=false;auto* p=current;current=nullptr;return p;}
inline void Resume(Packet* p){current=p;Select();running=true;r0p_active(1);}
inline void Enter(uint64_t t){ticket=t;Resume(nullptr);}
inline void Leave(){Pause();ticket=0;}
}
