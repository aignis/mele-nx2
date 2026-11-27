#include "t487_gpu_passes.h"
#include <cassert>
#include <cstring>
#include <string>
int main(){
 assert(!T487::Active()); assert(T487::Request("capture")); assert(!T487::Active()); assert(!T487::Request("other"));
 T487::state.store(3); assert(T487::Active()); T487::state.store(0); assert(!T487::Active());
 std::vector<T487::Pass> v{{0,false,0x123,4,0,5.5},{1,true,0x456,0,-1,15.25},{2,false,0x789,1,0,5.5}};
 FILE* f=tmpfile(); assert(f); assert(!T487::Write(f,v,7)); rewind(f); char buf[2048]{};assert(fread(buf,1,sizeof(buf)-1,f)>0);fclose(f);
 std::string s(buf); auto a=s.find("index=1 type=compute hash=0000000000000456 draws=0 lds_barriers=-1 gpu_us=15.250");auto b=s.find("index=0 type=draw");auto c=s.find("index=2 type=draw");assert(a<b && b<c && c!=s.npos);assert(s.find("dropped=7")!=s.npos);
 v.clear();for(unsigned i=0;i<101;++i)v.push_back({i,false,0,1,0,double(i)});
 f=tmpfile();assert(f);assert(!T487::Write(f,v,0));rewind(f);std::string out;char block[512];size_t n;while((n=fread(block,1,sizeof block,f)))out.append(block,n);fclose(f);assert(out.find("index=100 ")!=out.npos);assert(out.find("index=0 ")==out.npos);
}
