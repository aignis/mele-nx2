#include "t1059_shader_capture.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/specialization.h"
#include "shader_recompiler/frontend/fetch_shader.h"
#include "serializers.inc"
#include "shader_recompiler/frontend/decode.h"
#include <iostream>
#include "lift_shader_capture_optin.h"
static int optin;
extern "C" int lift_shader_capture_enabled(){return optin;}
std::string root, failName;
namespace T1059 { bool FailPersist(const std::string& n){return n==failName;} }
extern "C" const char* lift_session_build(){return "fixture-build";}
extern "C" const char* lift_session_run(){return "fixture-run";}
extern "C" const char* lift_session_directory(){return root.c_str();}
int main(int argc,char** argv){
 root=argv[1];std::filesystem::create_directories(root);
 uint32_t code[]={0xbf810000};uint32_t ud[16]{};ud[0]=0x1000;
 {T1059::Context disabled(code,4,ud,64,0x4000);if(disabled.enabled)return 2;}
 std::ofstream(root+"/shader-inputs.enable").put('1');
 {T1059::Context disabled(code,4,ud,64,0x4000);if(disabled.enabled)return 3;}
 const auto stable=root+"/stable.enable";
 std::ofstream(stable).put('1');optin=lift_shader_capture_read_optin(stable.c_str());
 std::filesystem::remove(stable);std::filesystem::remove(root+"/shader-inputs.enable");
 {T1059::Context enabled(code,4,ud,64,0x4000);if(!enabled.enabled)return 4;}

 Shader::Info info{};info.user_data=std::span<const u32>(ud,16);info.flattened_ud_buf.assign(ud,ud+16);info.flattened_ud_buf.push_back(42);
 info.srt_info.program={1,0,2,0,3,0,16,4,4,0};info.srt_info.flattened_bufsize_dw=17;
 Shader::StageSpecialization spec{};spec.info=&info;
 Serialization::Archive ar;Serialization::Writer w{ar};w.Write(u32{478});w.Write(u32{478});w.Write(u64{123});w.Write(u64{0});spec.Serialize(ar);info.Serialize(ar);auto meta=ar.TakeOff();
 auto run=[&](int mode){T1059::Context c(code,4,ud,64,0x3000);c.translation=true;uint32_t value=42;
 T8::guest_size=0x4000;std::vector<unsigned char> arena(T8::guest_size);T8::guest_base=arena.data();T8::mapped.clear();T8::mapped.push_back({0x1000,0x1008});T8::mapped.push_back({0x1100,0x1104});uint64_t pointer=0x1100;memcpy(arena.data()+0x1000,&pointer,8);memcpy(arena.data()+0x1100,&value,4);
 memcpy(arena.data()+0x3000,code,4);T8::mapped.push_back({0x3000,0x3004});
 if(mode==9)arena[0x3000]^=1;
 auto* words=reinterpret_cast<const u32*>(arena.data()+0x3000);Shader::Gcn::GcnCodeSlice slice(words,words+1);(void)slice.at(0);(void)slice.readu32();
 if (Shader::SrtSafeRead<uint64_t>(0x1000)!=0x1100 || Shader::SrtSafeRead<uint32_t>(0x1100)!=42)throw std::runtime_error("real return");
 if (Shader::SrtSafeRead<uint32_t>(0x2000)!=0)throw std::runtime_error("invalid return");
 if(mode==1){value=43;c.Record(0x1100,&value,4,true,0);}
 if(mode==2)c.Record(0,&value,T1059::MaxBytes+1,true,0);
 if(mode==3){for(size_t i=0;i<=T1059::MaxReads;++i)c.Record(0x1100,&value,4,true,0);}
 if(mode==4){value=0;c.Record(0x1000,&value,4,false,0);}
 if(mode>=5 && mode<=8)failName=std::array<std::string,4>{"inputs","meta478","hashes","complete"}[mode-5];
 if(mode==10)std::filesystem::create_directory(root+"/shader-input-10");
 if(mode==11)T1059::serial.store(T1059::MaxCaptures);
 c.Finish(meta,123,0);failName.clear();if(c.closed!=(mode==0))throw std::runtime_error("close status");};
 run(0);
 std::cout<<"PASS stable opt-in off/on snapshot, private marker ignored, closure (synthetic only)\n";
}
