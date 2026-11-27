#include <fstream>
#include <cstdio>
#include "video_core/amdgpu/liverpool.h"
int main(int argc,char**argv){for(int a=1;a<argc;a++){AmdGpu::Regs r{};std::ifstream f(argv[a],std::ios::binary);f.read((char*)&r,sizeof(r));printf("%s shader_mask=%08x target_mask=%08x export=%08x\n",argv[a],r.color_shader_mask.raw,r.color_target_mask.raw,*(unsigned*)&r.color_export_format);for(unsigned i=0;i<3;i++){auto c=r.color_buffers[i];auto bc=r.blend_control[i];printf("CB%u addr=%llx format=%u num=%u swap=%u blend=%08x\n",i,(unsigned long long)c.Address(),unsigned(c.GetDataFmt()),unsigned(c.GetNumberFmt()),unsigned(c.info.comp_swap),*(unsigned*)&bc);}printf("PS addr=%llx\n",(unsigned long long)r.ps_program.Address());}}
