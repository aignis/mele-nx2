// SPDX-License-Identifier: GPL-2.0-or-later
// Bounded adapter for the existing portable emitter. Arithmetic follows standalone SRT.
#pragma once
#include <array>
#include <cstring>
#include <limits>
#include "shader_recompiler/ir/passes/srt.h"
#ifdef __SWITCH__
#include "t8_guest_memory.h"
#else
#include "core/memory.h"
#endif
namespace Shader {
template<class T> inline T SrtSafeRead(u64 addr) {
    T value{};
#ifdef T2118_SRT_OBSERVER
    T2118_SRT_OBSERVER(addr,sizeof(T));
#endif
    if (!addr || addr >= (1ULL<<48) || sizeof(T) > (1ULL<<48)-addr) return value;
#ifdef __SWITCH__
    if (T8::Mapped(addr,sizeof(T))) memcpy(&value,T8::GuestToHost(addr,sizeof(T)),sizeof(T));
#else
    if (Core::Memory::Instance()->IsValidMapping(addr,sizeof(T))) memcpy(&value,reinterpret_cast<void*>(addr),sizeof(T));
#endif
    return value;
}
inline bool ValidateSrtProgram(const std::vector<u32>& p,u32 size) {
    if (p.empty()) return size>=16 && size<=0xffff;
    if (size<16 || size>0xffff || p.size()<3 || p[0]!=SRT_PROGRAM_MAGIC || p[1]!=SRT_PROGRAM_VERSION) return false;
    u32 vs=0,ps=0; size_t pc=2;
    while(pc<p.size()) {
        const auto op=static_cast<SrtOp>(p[pc++]);u32 n=0,pop=0,push=0;
        switch(op) {
        case SrtOp::End:return pc==p.size() && vs==0 && ps==0;
        case SrtOp::PushPtrUd:case SrtOp::PushPtrImm: n=1;break;
        case SrtOp::CopyImm:n=2;break;
        case SrtOp::CopyDyn:n=1;pop=1;break;
        case SrtOp::LoadFlat:case SrtOp::Imm:n=1;push=1;break;
        case SrtOp::PushPtrDyn:pop=1;break;
        case SrtOp::PopPtr:break;
        case SrtOp::Not:pop=1;push=1;break;
        case SrtOp::BfeU:pop=3;push=1;break;
        case SrtOp::Add:case SrtOp::Sub:case SrtOp::Mul:case SrtOp::Shl:case SrtOp::Shr:
        case SrtOp::And:case SrtOp::Or:case SrtOp::Xor:case SrtOp::UMin:case SrtOp::UMax:pop=2;push=1;break;
        default:return false;
        }
        if(n>p.size()-pc || vs<pop || vs-pop+push>64) return false;
        vs=vs-pop+push;
        if(op==SrtOp::PushPtrUd && p[pc]>=15) return false;
        if(op==SrtOp::LoadFlat && p[pc]>=size) return false;
        if(op==SrtOp::CopyImm && p[pc+1]>=size) return false;
        if(op==SrtOp::CopyDyn && p[pc]>=size) return false;
        if(op==SrtOp::PushPtrUd || op==SrtOp::PushPtrImm || op==SrtOp::PushPtrDyn) {if(ps==64)return false;++ps;}
        if(op==SrtOp::PopPtr) {if(!ps)return false;--ps;}
        pc+=n;
    }
    return false;
}
inline void RunSrtProgram(const std::vector<u32>& program,const u32* ud,u32* dst,u32 size) {
    if(!ValidateSrtProgram(program,size) || program.empty()) return;
    std::array<u64,64> ptr_stack{};std::array<u32,64> stack{};u32 psp=0,sp=0;u64 cur=0;size_t pc=2;
    auto pop=[&](){return stack[--sp];};auto push=[&](u32 v){stack[sp++]=v;};
    auto address=[&](u32 off,u64 width){u64 bytes=u64(off)*4;return cur && bytes<(1ULL<<48) && cur<=(1ULL<<48)-bytes && width<=(1ULL<<48)-(cur+bytes)?cur+bytes:0ULL;};
    while(pc<program.size()) {
        const auto op=static_cast<SrtOp>(program[pc++]);
        switch(op) {
        case SrtOp::End:return;
        case SrtOp::PushPtrUd:{u32 r=program[pc++];ptr_stack[psp++]=cur;memcpy(&cur,ud+r,8);cur&=0xFFFFFFFFFFFFULL;break;}
        case SrtOp::PushPtrImm:{u32 off=program[pc++];ptr_stack[psp++]=cur;cur=SrtSafeRead<u64>(address(off,8))&0xFFFFFFFFFFFFULL;break;}
        case SrtOp::PushPtrDyn:{u32 off=pop();ptr_stack[psp++]=cur;cur=SrtSafeRead<u64>(address(off,8))&0xFFFFFFFFFFFFULL;break;}
        case SrtOp::PopPtr:cur=ptr_stack[--psp];break;
        case SrtOp::CopyImm:{u32 src=program[pc++],out=program[pc++];dst[out]=SrtSafeRead<u32>(address(src,4));break;}
        case SrtOp::CopyDyn:{u32 out=program[pc++];dst[out]=SrtSafeRead<u32>(address(pop(),4));break;}
        case SrtOp::LoadFlat:push(dst[program[pc++]]);break;
        case SrtOp::Imm:push(program[pc++]);break;
        case SrtOp::Not:push(~pop());break;
        case SrtOp::BfeU:{u32 count=pop(),offset=pop(),base=pop();u32 shifted=offset>=32?0:(base>>offset);push(count>=32?shifted:shifted&((1U<<count)-1));break;}
        default:{u32 b=pop(),a=pop(),r=0;
            switch(op) {
            case SrtOp::Add:r=a+b;break;case SrtOp::Sub:r=a-b;break;case SrtOp::Mul:r=a*b;break;
            case SrtOp::Shl:r=a<<(b&31);break;case SrtOp::Shr:r=a>>(b&31);break;
            case SrtOp::And:r=a&b;break;case SrtOp::Or:r=a|b;break;case SrtOp::Xor:r=a^b;break;
            case SrtOp::UMin:r=a<b?a:b;break;case SrtOp::UMax:r=a>b?a:b;break;default:return;
            }push(r);break;}
        }
    }
}
inline void RefreshSrt(const PersistentSrtInfo& info,const u32* ud,u32* dst) {
    if(info.flattened_bufsize_dw>16) std::memset(dst+16,0,(info.flattened_bufsize_dw-16)*4);
    RunSrtProgram(info.program,ud,dst,info.flattened_bufsize_dw);
}
}
