#include "../lift_capture_exit.h"
#include "t3077_admission.h"
#include "t3018_profile.h"
// SPDX-License-Identifier: MIT
#include "t2736_hooks.h"
#include "v2_primitives.h"
#include <atomic>
#include <array>
#include <thread>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <string>
#include <sys/stat.h>
#include <unistd.h>
#include <cerrno>
#ifndef R0V3_SOURCE_COMMIT
#define R0V3_SOURCE_COMMIT "UNSPECIFIED"
#endif
extern "C" int lift_session_path(char*,size_t,const char*) __attribute__((weak));
namespace {
constexpr size_t Cells=256,Chunk=65536,MaxSource=16*1024*1024;
struct Cell {std::atomic<uint64_t> seq{};R0V3Event e{};uint64_t id{},offset{},total{};size_t n{};unsigned char bytes[Chunk];};
std::array<Cell,Cells> cells;
std::atomic<uint64_t> head{},tail{},ids{},calls{},frames{},lost_chunks{};
std::atomic<unsigned> enabled{},failure{};
std::atomic<bool> closing{};
// Visible state: 0 OFF, 1 active, 2 draining, 3 closed prefix, 4 acknowledged,
// 5 bad config, 6 arm failure, 256+capture failure. CP only stores atomics.
std::atomic<unsigned> visible{};
std::atomic<bool> settled{true};
std::atomic<bool> admission_request{};
bool explicit_admission_arm=false;
#ifdef R0V3_TEST
std::atomic<bool> hold{};
#endif
Fv2Hash prefix;
std::thread worker;FILE* file{};std::string partial;uint64_t epoch{},disk_limit{},written_bytes{},written{},discarded{};
void fail(unsigned why){unsigned zero=0;if(failure.compare_exchange_strong(zero,why))visible.store(256+why,std::memory_order_release);enabled.store(0,std::memory_order_release);closing=true;}
const char* reason(unsigned n){switch(n){case 0:return "frame3_CP_prefix_only";case 1:return "queue_capacity";case 2:return "producer_contention";case 3:return "SD_budget";case 4:return "SD_IO";case 5:return "source_bound";case 6:return "invalid_PM4_header";case 7:return "truncated_PM4";case 8:return "backend_error";case 10:return "shutdown_before_frame3";default:return "unknown_error";}}
bool write_record(const R0V3Event& e,uint64_t seq,uint64_t id,uint64_t offset,uint64_t total,const void* bytes,size_t n){
 unsigned char h[160]{};fv2_put(h,e.kind,4);fv2_put(h+4,e.route,4);
 const uint64_t values[]={seq,id,epoch,e.source,e.task,e.stream,e.ticket,e.address,e.va,e.count,e.aux,offset,total,n};
 for(unsigned i=0;i<14;++i)fv2_put(h+8+i*8,values[i],8);
 fv2_put(h+120,1,8);fv2_sha(bytes,n,h+128);
 if(fwrite(h,1,sizeof h,file)!=sizeof h || (n&&fwrite(bytes,1,n,file)!=n)){fail(4);return false;}
 fv2_hash_add(&prefix,h,sizeof h);fv2_hash_add(&prefix,bytes,n);written_bytes+=sizeof h+n;return true;
}
void run(){
 for(;;){
#ifdef R0V3_TEST
  if(hold.load()){std::this_thread::sleep_for(std::chrono::milliseconds(1));continue;}
#endif
  uint64_t pos=head.load();auto& c=cells[pos%Cells];
  if(c.seq.load(std::memory_order_acquire)==pos+1){
   if(written_bytes+160+c.n>disk_limit-512){++discarded;fail(3);}
   else if(failure.load()==4)++discarded;
   else if(write_record(c.e,pos+1,c.id,c.offset,c.total,c.bytes,c.n))++written;
   else ++discarded;
   c.seq.store(pos+Cells,std::memory_order_release);head.store(pos+1);continue;
  }
  if(closing.load()&&!calls.load()&&head.load()==tail.load())break;
  std::this_thread::sleep_for(std::chrono::milliseconds(1));
 }
 unsigned char end[128]{};fv2_hash_end(prefix,end+96);fv2_put(end,failure.load(),8);fv2_put(end+8,tail.load(),8);fv2_put(end+16,written,8);fv2_put(end+24,discarded+lost_chunks.load(),8);fv2_put(end+32,ids.load(),8);fv2_put(end+40,frames.load(),8);std::snprintf((char*)end+48,48,"%s",reason(failure.load()));
 R0V3Event e{};e.kind=RV_END;bool footer_ok=write_record(e,head.load()+1,0,0,sizeof end,end,sizeof end);
 if(fflush(file)||fsync(fileno(file)))failure.store(4);
 if(fclose(file))failure.store(4);file=nullptr;
 r0seg_end(); // Writer-side snapshot; any still-running CP segment remains explicitly partial.
 const unsigned why=failure.load();
 const bool closed=footer_ok&&!why&&!discarded&&!lost_chunks.load()&&written==tail.load()&&frames.load()>=3;
 visible.store(closed?3:256+(why?why:8),std::memory_order_release);
 settled.store(true,std::memory_order_release);
 // Always .partial: CP diagnostic prefix never attests full Vulkan replay coverage.
 std::fprintf(stderr,"R0V3 CLOSED %s reason=%s chunks=%llu dropped=%llu\n",partial.c_str(),reason(failure.load()),(unsigned long long)written,(unsigned long long)discarded);
}
}
extern "C" const char* lift_r0v3_status_text(){
 switch(visible.load(std::memory_order_acquire)){
 case 0:return "CP: OFF - Marcar tramo [A]: solicitar captura";
 case 8:return "CP: ADMISION LISTA - cargar Normandy \nMarcar tramo [A]: iniciar con JSON de escena";
 case 1:return "CP: ACTIVO - prefijo diagnostico";
 case 2:return "CP: CERRANDO - cierre aun no acreditado";
 case 7:return "CP: TOTALES detenidos - verificar JSON/log\nMarcar tramo [A]: reconocer";
 case 3:return "CP: PREFIJO CERRADO 3f - NO Vulkan/Owners\nMarcar tramo [A]: reconocer";
 case 4:return "";
 case 5:return "CP: ERROR config (requiere 1/2/3 y LF)";
 case 6:return "CP: ERROR inicio archivo/hilo";
 case 257:return "CP: ERROR limite cola";
 case 258:return "CP: ERROR contencion";
 case 259:return "CP: ERROR limite SD";
 case 260:return "CP: ERROR E/S";
 case 261:return "CP: ERROR limite observacion";
 case 262:return "CP: ERROR cabecera PM4";
 case 263:return "CP: ERROR PM4 truncado";
 case 266:return "CP: INCOMPLETO cierre antes de frame3";
 default:return "CP: ERROR backend/cierre";
 }
}
extern "C" void lift_r0v3_ack_status(){
 if(!settled.load(std::memory_order_acquire))return;
 unsigned value=visible.load(std::memory_order_acquire);
 if(value==0||value==4||value==8){admission_request=true;return;}
 if(value==3||value==7||value==5||value==6||value>=256)
  visible.compare_exchange_strong(value,4,std::memory_order_acq_rel);
}
extern "C" int lift_r0v3_enabled(){return enabled.load(std::memory_order_acquire);}
extern "C" void lift_r0v3_fail(uint32_t why) noexcept {if(enabled.load())fail(why);}
extern "C" void lift_r0v3_event(const R0V3Event* e,const void* bytes,size_t n) noexcept {
 if(!enabled.load(std::memory_order_acquire))return;
 calls.fetch_add(1);
 if(!enabled.load(std::memory_order_acquire)){calls.fetch_sub(1);return;}
 if(e&&e->kind==RV_BIND&&e->ticket)r0p_bind(e->task,e->ticket);
 if(!e||n>MaxSource||(n&&!bytes)){fail(5);calls.fetch_sub(1);return;}
 const unsigned mode=r0p_mode();
 if(mode==1||mode==2||mode==3||mode==5||mode==6){
  r0p_omit(n);lost_chunks+=n?(n+Chunk-1)/Chunk:1;
  if(e->kind==RV_FRAME){r0seg_frame();r0p_frame();if(frames.fetch_add(1)+1>=3){enabled=0;visible=2;closing=true;}}
  calls.fetch_sub(1);return;
 }
 const uint64_t id=ids.fetch_add(1)+1;size_t offset=0;
 do{
  uint64_t pos=tail.load();Cell* slot=nullptr;
  for(unsigned attempt=0;attempt<4;++attempt){auto& c=cells[pos%Cells];const auto seq=c.seq.load(std::memory_order_acquire);
   if(seq<pos){break;}
   if(seq==pos&&tail.compare_exchange_weak(pos,pos+1)){slot=&c;break;}
   pos=tail.load();
  }
  if(!slot){auto missing=n>offset?(n-offset+Chunk-1)/Chunk:1;lost_chunks+=missing;r0p_loss(missing);break;}
  const size_t count=n-offset<Chunk?n-offset:Chunk;
  slot->e=*e;slot->id=id;slot->offset=offset;slot->total=n;slot->n=count;
  if(count)std::memcpy(slot->bytes,static_cast<const unsigned char*>(bytes)+offset,count);
  slot->seq.store(pos+1,std::memory_order_release);offset+=count;
 }while(offset<n);
 if(e->kind==RV_FRAME){r0seg_frame();r0p_frame();}
 if(e->kind==RV_FRAME&&frames.fetch_add(1)+1>=3){enabled.store(0,std::memory_order_release);{unsigned active=1;visible.compare_exchange_strong(active,2,std::memory_order_release);}closing=true;}
 calls.fetch_sub(1);
}
extern "C" int r0v3_begin(const char* path,uint64_t run_epoch,uint64_t budget){
 if(enabled.load()||calls.load())return -1;
 T3077::armed=false;
 if(worker.joinable())worker.join();r0p_end();r0seg_end();
 if(!path||!run_epoch||budget<1024){visible.store(6);return -1;}
 visible.store(6);settled.store(true);
 if(r0p_mode()==1||r0p_mode()==2||r0p_mode()==3||r0p_mode()==5||r0p_mode()==6){
  head=tail=ids=calls=frames=lost_chunks=0;failure=0;closing=false;
  settled=false;visible=1;if(r0p_mode()==6 && explicit_admission_arm)lift_capture_exit_begin(3);r0p_begin(path);r0seg_begin(path,explicit_admission_arm);enabled=1;std::fprintf(stderr,"R0V3 TOTALS_ONLY path=%s.profile.json detail_coverage=0\n",path);return 0;
 }
 partial=std::string(path)+".partial";file=fopen(partial.c_str(),"wbx");if(!file)return -1;
 epoch=run_epoch;disk_limit=budget;written_bytes=128;written=discarded=0;head=tail=ids=calls=frames=lost_chunks=0;failure=0;closing=false;
 for(size_t i=0;i<Cells;++i)cells[i].seq=i;
 unsigned char h[128]{};memcpy(h,"ME1CPv3",7);fv2_put(h+8,3,4);fv2_put(h+12,128,4);fv2_put(h+16,160,8);fv2_put(h+24,run_epoch,8);fv2_put(h+32,budget,8);fv2_put(h+40,Cells,8);memcpy(h+48,R0V3_SOURCE_COMMIT,strlen(R0V3_SOURCE_COMMIT)<40?strlen(R0V3_SOURCE_COMMIT):40);memcpy(h+88,"OPEN_INCOMPLETE_NO_VULKAN_COVERAGE",33);
 fv2_hash_init(&prefix);fv2_hash_add(&prefix,h,sizeof h);
 if(fwrite(h,1,sizeof h,file)!=sizeof h||fflush(file)||fsync(fileno(file))){fclose(file);file=nullptr;return -1;}
 settled.store(false);
 try{worker=std::thread(run);}catch(...){fclose(file);file=nullptr;settled.store(true);return -1;}
 r0p_begin(path);r0seg_begin(path,explicit_admission_arm);visible.store(1,std::memory_order_release);enabled.store(1,std::memory_order_release);return 0;
}
extern "C" void lift_r0v3_stop(){
 if(enabled.exchange(0)){unsigned zero=0;if(failure.compare_exchange_strong(zero,10))visible.store(266,std::memory_order_release);}
 closing=true;if(worker.joinable())worker.join();r0p_end();r0seg_end();if(r0p_mode()!=0){visible.store(failure.load()?256+failure.load():7);settled=true;}
}
extern "C" void lift_r0v3_arm(){
 if(enabled.load()||!settled.load())return;
 if(!explicit_admission_arm){FILE* scene=fopen("sdmc:/switch/me1-r0v3.scene","rb");if(scene){fclose(scene);visible=8;std::fprintf(stderr,"T3080 admission READY; explicit mark required after scene load\n");return;}}
 FILE* marker=fopen("sdmc:/switch/me1-r0v3.cfg","rb");if(!marker){visible.store(errno==ENOENT?0:260);std::fprintf(stderr,"R0V3 OFF config=%s\n",errno==ENOENT?"absent":"IO_error");return;}char b[3]{};size_t n=fread(b,1,3,marker);bool good=n==2&&(b[0]=='1'||b[0]=='2'||b[0]=='3')&&b[1]=='\n'&&!ferror(marker);if(fclose(marker))good=false;if(!good){visible.store(5);std::fprintf(stderr,"R0V3 OFF invalid_config\n");return;}
 r0p_configure(b[0]=='3'?6:b[0]=='2'?5:0);
 const auto tick=uint64_t(std::chrono::steady_clock::now().time_since_epoch().count());
 char path[512],name[96];snprintf(name,sizeof name,"r0v3-%llu.bin",(unsigned long long)tick);
 if(!lift_session_path||!lift_session_path(path,sizeof path,name))snprintf(path,sizeof path,"sdmc:/switch/%s",name);
 const int rc=r0v3_begin(path,tick,256ull*1024*1024);if(!rc && r0p_mode()==0)T3077::SceneFile("sdmc:/switch/me1-r0v3.scene");std::fprintf(stderr,"R0V3 %s path=%s%s epoch=%llu CP_DIAGNOSTIC_ONLY\n",rc?"ARM_FAILED":"ON",path,(r0p_mode()==5||r0p_mode()==6)?".profile.json":".partial",(unsigned long long)tick);
}

#ifdef R0V3_TEST
extern "C" void r0v3_test_hold(int value){hold.store(value);}
#endif

// Called by the serialized presentation API, never by CP or the writer.
extern "C" void lift_r0v3_request_capture(){admission_request=true;}
extern "C" void lift_r0v3_poll_capture(){
 if(!admission_request.exchange(false)||enabled.load()||!settled.load())return;
 explicit_admission_arm=true;lift_r0v3_arm();explicit_admission_arm=false;
}
