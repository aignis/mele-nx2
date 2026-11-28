#include "t881_image_diag.h"
#include <cassert>
#include <string>
static std::string saved; static unsigned writes;
extern "C" const char* lift_session_build(){return "build";}
extern "C" const char* lift_session_run(){return "run";}
extern "C" int lift_session_fatal_write(const char* p,unsigned long n){++writes;saved.append(p,n);return 1;}
int main(){
 T881::Observe(1,0,-2,false,0);assert(!T881::active);
 T881::Context c;
 {T881::Scope scope(c);for(unsigned i=0;i<35;++i)T881::Observe(22372352,i%3,-2,false,2360033280);
  T881::Context nested;{T881::Scope scope2(nested);T881::Observe(4,1,0,true,4);assert(nested.count==1);}assert(T881::active==&c);
 }
 assert(!T881::active && c.count==32 && c.omitted==3);
 VkImageCreateInfo image{};image.extent={1920,1080,1};image.mipLevels=3;image.arrayLayers=2;image.samples=VK_SAMPLE_COUNT_4_BIT;
 VmaAllocationCreateInfo alloc{};alloc.memoryTypeBits=5;
 VkMemoryRequirements req{22372352,4096,7};T718::Summary summary;summary.retired=55;
 T881::Persist(c,image,alloc,req,VK_SUCCESS,VK_ERROR_OUT_OF_DEVICE_MEMORY,summary,0);
 assert(writes==1 && saved.size()<8192);assert(saved.find("req_valid=1 req=22372352 align=4096 req_types=7")!=std::string::npos);
 assert(saved.find("retired=55")!=std::string::npos && saved.find("requests=32 omitted=3")!=std::string::npos);
 assert(saved.find("index=31 size=22372352 type=1 result=-2 admitted=0 committed=2360033280")!=std::string::npos);
 saved.clear();writes=0;T881::Context empty;T881::Persist(empty,image,alloc,{},VK_ERROR_OUT_OF_HOST_MEMORY,VK_SUCCESS,summary,16);
 assert(writes==1 && saved.find("req_valid=0")!=std::string::npos && saved.find("result=0")!=std::string::npos);
}
