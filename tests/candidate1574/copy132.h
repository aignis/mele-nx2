// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace Cpu132 {
constexpr size_t Bytes=64u*1024u*1024u;
__attribute__((noinline)) inline void Copy(void* dst,const void* src,size_t n){
 void* (*volatile fn)(void*,const void*,size_t)=std::memcpy; fn(dst,src,n);
}
inline unsigned char Pattern(size_t i){return static_cast<unsigned char>((i*131u)^(i>>9)^0xa5u);}
inline void Fill(void* p,size_t n){auto b=static_cast<unsigned char*>(p);for(size_t i=0;i<n;++i)b[i]=Pattern(i);}
inline bool Check(const void* p,size_t n){auto b=static_cast<const unsigned char*>(p);for(size_t i=0;i<n;++i)if(b[i]!=Pattern(i))return false;return true;}
}
