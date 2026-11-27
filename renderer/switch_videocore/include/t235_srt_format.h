// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
#include <cstddef>
#include <vector>
namespace Shader::SrtWire {
inline constexpr uint32_t Tag=0x31545253, Version=1, MaxWords=1048576, MaxFlat=1048576;
inline bool Valid(uint32_t flat,const std::vector<uint32_t>& words) {
 if(flat<16 || flat>MaxFlat || words.empty() || words.size()>MaxWords)return false;
 std::size_t pc=0;unsigned depth=0;
 auto operand=[&](uint32_t& v){if(pc==words.size())return false;v=words[pc++];return true;};
 while(pc<words.size()) {
  uint32_t a{},b{};
  switch(words[pc++]) {
  case 0: return depth==0 && pc==words.size(); // End must be final
  case 1: if(!operand(a) || a>=15 || depth>=64)return false;++depth;break;
  case 2: if(!operand(a) || a>0x3fffffff || !depth || depth>=64)return false;++depth;break;
  case 3: if(!operand(a) || !operand(b) || a>0x3fffffff || !depth || b<16 || b>=flat)return false;break;
  case 4: if(!depth)return false;--depth;break;
  default:return false;
  }
 }
 return false;
}
inline uint32_t Read32(const uint8_t* p){return uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24);}
inline void Append32(std::vector<uint8_t>& v,uint32_t n){for(unsigned i=0;i<4;++i)v.push_back(uint8_t(n>>(i*8)));}
}
