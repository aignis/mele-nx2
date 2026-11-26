#include <fstream>
#include <vector>
#include <cstdio>
#include "shader_recompiler/frontend/decode.h"
int main(int argc,char**argv){std::ifstream f(argv[1],std::ios::binary);std::vector<u32>w;u32 x;while(f.read((char*)&x,4))w.push_back(x);Shader::Gcn::GcnCodeSlice s(w.data(),w.data()+w.size());Shader::Gcn::GcnDecodeContext d;unsigned off=0;while(!s.atEnd()){auto i=d.decodeInstruction(s);printf("%04x op=%u dst=%u src=%u,%u,%u,%u len=%u exp=%u/%u/%u\n",off,unsigned(i.opcode),i.dst[0].code,i.src[0].code,i.src[1].code,i.src[2].code,i.src[3].code,i.length,i.control.exp.target,i.control.exp.en,i.control.exp.compr);off+=i.length;}}
