#include <switch.h>
#include "gcn_recompiler.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <vector>
#include <cstring>
struct Range { uint64_t guest, size, offset; };
struct Reader { FILE* file; std::vector<Range> ranges; };
static bool read_guest(void* ctx,uint64_t addr,void* dst,uint64_t size) {
 auto& r=*static_cast<Reader*>(ctx); for(auto x:r.ranges) if(addr>=x.guest && size<=x.size && addr-x.guest<=x.size-size) {
 return fseeko(r.file,x.offset+addr-x.guest,SEEK_SET)==0 && fread(dst,1,size,r.file)==size; } return false;
}
static void dump(const char* path,const void* p,size_t n){FILE* f=fopen(path,"wb");if(!f||fwrite(p,1,n,f)!=n)std::abort();fclose(f);}
int main(int argc,char** argv){
 (void)argc; (void)argv; fsdevMountSdmc(); Reader r{};r.file=fopen("sdmc:/flip_001.me1cap","rb");if(!r.file)return 2;
 uint32_t h[6];if(fread(h,4,6,r.file)!=6)return 3;fseeko(r.file,24+32ull*h[3],SEEK_SET);
 for(uint32_t i=0;i<h[4];++i){Range x{};if(fread(&x.guest,8,1,r.file)!=1||fread(&x.size,8,1,r.file)!=1)return 4;x.offset=ftello(r.file);r.ranges.push_back(x);fseeko(r.file,x.size,SEEK_CUR);}
 FILE* f=fopen("sdmc:/state.regs","rb");if(!f)return 5;fseeko(f,0,SEEK_END);size_t n=ftello(f)/4;rewind(f);std::vector<uint32_t> regs(n);if(fread(regs.data(),4,n,f)!=n)return 6;fclose(f);
 gcn_profile profile{};gcn_runtime_info runtime{};gcn_profile_default_metal(&profile);profile.supports_fragment_shader_barycentric=true;
 gcn_compile_desc d{}; d.hw_stage=GCN_HW_PS;d.sw_stage=GCN_SW_FRAGMENT;d.profile=&profile;d.runtime=&runtime;d.read_guest=read_guest;d.read_ctx=&r;d.flags=GCN_COMPILE_ALLOW_NO_FOOTER;
 if(!gcn_runtime_info_from_regs(regs.data(),n,GCN_HW_PS,GCN_SW_FRAGMENT,&profile,&runtime)||!gcn_stage_from_regs(regs.data(),n,GCN_HW_PS,&d.code_addr,d.user_data))return 7;
 dump("sdmc:/arm.profile",&profile,sizeof profile);dump("sdmc:/arm.runtime",&runtime,sizeof runtime);dump("sdmc:/arm.user",d.user_data,sizeof d.user_data);dump("sdmc:/arm.code",&d.code_addr,sizeof d.code_addr);
 char error[2048]{};gcn_shader* shader=nullptr;auto rc=gcn_compile(&d,&shader,error,sizeof error);if(rc!=GCN_OK){fprintf(stderr,"gcn_compile %d %s\n",rc,error);return 8;}
 size_t words=0;auto spv=gcn_shader_spirv(shader,&words);gcn_shader_info info{};gcn_shader_get_info(shader,&info);std::vector<uint8_t> code(info.code_size);if(!read_guest(&r,d.code_addr,code.data(),code.size()))return 9;
 dump("sdmc:/arm.gcn",code.data(),code.size());dump("sdmc:/arm.spv",spv,words*4);printf("code=%llx bytes=%u words=%zu runtime=%zu profile=%zu\n",(unsigned long long)d.code_addr,info.code_size,words,sizeof runtime,sizeof profile);gcn_shader_destroy(shader);fclose(r.file);return 0;
}
