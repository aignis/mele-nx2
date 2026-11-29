// SPDX-License-Identifier: GPL-2.0-or-later
// Literal guest ABI from code_135.s:75129-75689, not derived from our enum.
#include "lift_audio3d.cpp"
#include <cassert>
#include <cstdio>
#include <array>
using namespace Libraries::Audio3d;
static std::array<uint8_t,16384> mem;
static int16_t output[512];
static unsigned writes;
extern "C" int me1_io_hle(const char*,const uint64_t*,uint8_t*,uint64_t,uint64_t* r){*r=0;return 1;}
extern "C" int32_t me1_audio_native_output(int32_t,const void* p){memcpy(output,p,sizeof output);++writes;return 0;}
extern "C" unsigned lift_audio_timing_op(const char*){return 0;}
extern "C" LiftAudioTiming* lift_audio_timing_hle_begin(LiftAudioTiming* p,unsigned,unsigned){return p;}
extern "C" void lift_audio_timing_locked(LiftAudioTiming*){}
extern "C" void lift_audio_timing_hle_end(LiftAudioTiming*){}
extern "C" uint64_t lift_audio_cadence_ns(){return 0;}
extern "C" void lift_audio_cadence_3d_open(unsigned,unsigned,unsigned,unsigned){}
extern "C" void lift_audio_cadence_3d_link(unsigned,int){}
extern "C" void lift_audio_cadence_3d(unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,uint32_t,uint64_t,uint64_t){}
static uint32_t call(const char* name,uint64_t x=0,uint64_t y=0,uint64_t z=0,uint64_t w=0){
 uint64_t a[38]{},r=~0ull;a[5]=x;a[4]=y;a[3]=z;a[2]=w;
 assert(me1_audio3d_hle(name,a,mem.data(),mem.size(),&r));return r;
}
template<class T> static void put(unsigned p,T v){memcpy(mem.data()+p,&v,sizeof v);}
static void attr(unsigned i,uint32_t id,uint64_t ptr,uint64_t size){unsigned p=2048+24*i;put(p,id);put(p+8,ptr);put(p+16,size);}
static void vector(float gain=1.0f,unsigned fmt=0){
 put(1024,fmt);put(1032,uint64_t(4096));put(1040,uint32_t(256));
 float position[3]={1.25f,-2.5f,3.75f};memcpy(mem.data()+1100,position,12);
 put(1120,gain);put(1124,0.0f);put(1128,uint32_t(0x7fffffff));
 attr(0,1,1024,24);attr(1,3,1100,12);attr(2,5,1120,4);attr(3,4,1124,4);attr(4,2,1128,4);
 for(unsigned i=0;i<256;i++){if(fmt)put(4096+4*i,0.25f);else put(4096+2*i,int16_t(8192));}
}
int main(){
 assert(!call("sceAudio3dInitialize"));
 assert(!call("sceAudio3dGetDefaultOpenParameters",256));
 put(264,uint32_t(256));put(276,uint32_t(1)); // grain 256, queue depth 1
 assert(!call("sceAudio3dPortOpen",255,256,512));
 uint32_t port;memcpy(&port,mem.data()+512,4);
 assert(!call("sceAudio3dObjectReserve",port,520));
 uint32_t object;memcpy(&object,mem.data()+520,4);
 auto submit=[&]{return call("sceAudio3dObjectSetAttributes",port,object,5,2048);};
 vector();
#ifdef EXPECT_OLD_REJECTION
 assert(submit()==uint32_t(ORBIS_AUDIO3D_ERROR_INVALID_PARAMETER));
 puts("BASE82_REJECTS_REAL_GUEST_VECTOR_PASS");return 0;
#endif
 assert(!submit());
 auto &obj=state->ports.at(port).objects.at(object);
 assert(obj.persistent_attributes.at(3).size()==12);
 assert(!memcmp(obj.persistent_attributes.at(3).data(),mem.data()+1100,12));
 assert(!memcmp(obj.persistent_attributes.at(2).data(),mem.data()+1128,4));
 assert(!memcmp(obj.persistent_attributes.at(5).data(),mem.data()+1120,4));
 auto mix=[&](int16_t expected){
  assert(!call("sceAudio3dPortAdvance",port));
  assert(!call("sceAudio3dPortPush",port));
  for(auto s:output)assert(s==expected);
 };
 memset(mem.data()+4096,0,1024);mix(8191); // PCM was copied before guest reuse.
 vector(0.5f);assert(!submit());mix(4095);
 vector(0.0f);assert(!submit());mix(0);
 vector(1.0f,1);assert(!submit());mix(8191);
 // A bad trailing attribute must not partially enqueue or mutate persistent state.
 unsigned negatives=0;
 auto bad=[&]{auto count=obj.pcm_queue.size();auto attrs=obj.persistent_attributes;
  assert(submit()==uint32_t(ORBIS_AUDIO3D_ERROR_INVALID_PARAMETER));
  assert(obj.pcm_queue.size()==count && obj.persistent_attributes==attrs);++negatives;};
 for(auto id:{0u,12u}){vector();attr(4,id,1128,4);bad();}
 for(auto size:{0ull,4ull,11ull,13ull}){vector();attr(1,3,1100,size);bad();}
 for(unsigned i:{2u,3u,4u})for(auto size:{0ull,3ull,8ull}){vector();put(2048+24*i+16,uint64_t(size));bad();}
 vector();attr(0,1,1024,23);bad();
 vector();put(1024,2u);bad();
 vector();put(1032,uint64_t(mem.size()-1));bad();
 vector();put(1032,uint64_t(4097));bad();
 vector();put(1040,2049u);bad();
 vector();attr(1,3,mem.size()-4,12);bad();
 assert(call("sceAudio3dObjectSetAttributes",port,object,0,2048)==uint32_t(ORBIS_AUDIO3D_ERROR_INVALID_PARAMETER));
 assert(call("sceAudio3dObjectSetAttributes",port,object+1,5,2048)==uint32_t(ORBIS_AUDIO3D_ERROR_INVALID_OBJECT));
 assert(!call("sceAudio3dPortClose",port));assert(!call("sceAudio3dTerminate"));
 printf("GUEST_VECTOR_POSITION_STORED_GAIN_MIX_PCM_PASS writes=%u negatives=%u\n",writes,negatives+2);
}
