#include "t8_frame_profile.h"
#include "t8_fps_hud.h"
#include "t8_cache_io.h"
#include <cassert>
#include <vector>
#include <thread>
const char* build="A";
extern "C" const char* lift_session_build(){return build;}
extern "C" int t8_diag_get_breakdown(T8DiagBreakdown*b){*b={};return 0;}
int main(){using namespace T8::Profile;
{FinishScope s{FinishSite::Eop};CountFinish();{FinishScope t{FinishSite::Image};CountFinish();}CountFinish();}CountFinish();
assert(fin_eop==2&&fin_img==1&&fin_other==1);std::thread t([]{CountFinish();});t.join();assert(fin_other==2);
using namespace T8::FpsHud; auto rect=ComputeRect({1920,1080},68,16);assert(rect.valid);std::vector<uint8_t> pixels(kStagingBytes);RasterizeBanner(pixels.data(),rect,"NORMAL\n> SELECTED",false);
auto normal=(size_t(kPadY)*rect.w+2)*4;auto selected=(size_t(kPadY+(kGlyphH+2)*rect.scale)*rect.w+2)*4;
assert(pixels[normal]==12&&pixels[selected]==24&&pixels[selected+2]==130);
const auto path=std::filesystem::temp_directory_path()/"t478-cache"/"vkpc.bin";std::vector<unsigned char> data;
assert(T8::Cache::Write(path,"abc",3));assert(T8::Cache::Read(path,data)&&data.size()==3);
// Legacy/truncated input must never reach the Vulkan driver.
{FILE* f=fopen(path.string().c_str(),"wb");fwrite("old",1,3,f);fclose(f);}assert(!T8::Cache::Read(path,data));
assert(T8::Cache::Write(path,"abc",3));
build="B";assert(!T8::Cache::Read(path,data)&&data.empty());build="";assert(!T8::Cache::Read(path,data));assert(!T8::Cache::Write(path,"abc",3));
assert(T8::Cache::BuildComponent("../A")!=T8::Cache::BuildComponent("__A"));puts("PASS selected-row finish-sites thread-local build-cache");}
