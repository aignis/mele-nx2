#include "t487_gpu_passes.h"
#include <cassert>
#include <cstring>
#include <string>
int main(){
 assert(!T487::Active()); assert(T487::Request("capture")); assert(!T487::Active()); assert(!T487::Request("other"));
 T487::state.store(3); assert(T487::Active()); T487::state.store(0); assert(!T487::Active());
 std::vector<T487::Pass> v{{0,false,0x123,4,0,5.5},{1,true,0x456,0,-1,15.25,T487::Category::Compute},{2,false,0x789,1,0,5.5}};
 FILE* f=tmpfile(); assert(f); assert(!T487::Write(f,v,7)); rewind(f); char buf[2048]{};assert(fread(buf,1,sizeof(buf)-1,f)>0);fclose(f);
 std::string s(buf); auto a=s.find("index=1 type=compute category=COMPUTE hash=0000000000000456 draws=0 lds_barriers=-1 gpu_us=15.250");auto b=s.find("index=0 type=draw");auto c=s.find("index=2 type=draw");assert(a<b && b<c && c!=s.npos);assert(s.find("dropped=7")!=s.npos);assert(s.find("gpu_ms UPLOAD/DETILE=0.000000 STENCIL=0.000000 COMPUTE=0.015250 DRAW=0.011000")!=s.npos);
 v={{0,false,0,0,0,1000,T487::Category::UploadDetile},{1,false,0,0,0,2000,T487::Category::Stencil}};
 f=tmpfile();assert(f);assert(!T487::Write(f,v,0));rewind(f);memset(buf,0,sizeof buf);assert(fread(buf,1,sizeof(buf)-1,f)>0);fclose(f);s=buf;
 assert(s.find("category=UPLOAD/DETILE")!=s.npos && s.find("category=STENCIL")!=s.npos);
 assert(s.find("gpu_ms UPLOAD/DETILE=1.000000 STENCIL=2.000000")!=s.npos);
 v={{0,false,0,0,0,1000,T487::Category::StencilFlush},{1,false,0,0,0,2000,T487::Category::StencilDetile},{2,false,0,0,0,3000,T487::Category::StencilCopy}};
 f=tmpfile();assert(f);assert(!T487::Write(f,v,0));rewind(f);memset(buf,0,sizeof buf);assert(fread(buf,1,sizeof(buf)-1,f)>0);fclose(f);s=buf;
 assert(s.find("category=STENCIL_FLUSH")!=s.npos && s.find("category=STENCIL_DETILE")!=s.npos && s.find("category=STENCIL_COPY")!=s.npos);
 assert(s.find("stencil_gpu_ms STENCIL_FLUSH=1.000000 STENCIL_DETILE=2.000000 STENCIL_COPY=3.000000")!=s.npos);
 v.clear();for(unsigned i=0;i<101;++i)v.push_back({i,false,0,1,0,double(i)});
 f=tmpfile();assert(f);assert(!T487::Write(f,v,0));rewind(f);std::string out;char block[512];size_t n;while((n=fread(block,1,sizeof block,f)))out.append(block,n);fclose(f);assert(out.find("index=100 ")!=out.npos);assert(out.find("index=0 ")==out.npos);
}
