// SPDX-License-Identifier: MIT
#include <cstdio>
#include <unistd.h>
#include <atomic>
#include <cassert>
#include <cstring>
#include <thread>
#include <chrono>
#include <filesystem>
static std::atomic<int> injected{};
static int test_sync(int fd){return injected==2?-1:fsync(fd);}
static size_t test_write(const void* p,size_t z,size_t n,FILE* f){return injected==1?0:fwrite(p,z,n,f);}
static int test_close(FILE* f){int rc=fclose(f);return injected==3?EOF:rc;}
#define fsync test_sync
#define fwrite test_write
#define fclose test_close
#include "capture.cpp"
#undef fsync
#undef fwrite
#undef fclose
int main(int argc,char** argv){
 assert(argc==3);int mode=atoi(argv[2]);
 assert(strstr(lift_r0v3_status_text(),"OFF"));
 if(mode>=12){
  std::filesystem::create_directories("sdmc:/switch");
  if(mode==12){lift_r0v3_arm();assert(strstr(lift_r0v3_status_text(),"OFF"));}
  if(mode==13){FILE*f=fopen("sdmc:/switch/me1-r0v3.cfg","wb");fputs("bad",f);fclose(f);lift_r0v3_arm();assert(strstr(lift_r0v3_status_text(),"ERROR config"));lift_r0v3_ack_status();assert(!*lift_r0v3_status_text());}
  if(mode==14){assert(r0v3_begin("missing-dir/file",42,4096)==-1);assert(strstr(lift_r0v3_status_text(),"ERROR inicio"));lift_r0v3_ack_status();assert(!*lift_r0v3_status_text());}
  puts("PASS OFF/config/start errors");return 0;
 }
 assert(r0v3_begin(argv[1],42,mode==4?1024:8*1024*1024)==0);
 assert(strstr(lift_r0v3_status_text(),"ACTIVO"));
 lift_r0v3_ack_status();assert(strstr(lift_r0v3_status_text(),"ACTIVO"));
 if(mode>=1&&mode<=3)injected=mode;
 if(mode==4){unsigned char data[1024]{};R0V3Event e{};e.kind=RV_SEND;lift_r0v3_event(&e,data,sizeof data);}
 else if(mode==5)lift_r0v3_fail(5);
 else if(mode==6)lift_r0v3_fail(2);
 else if(mode==7){r0v3_test_hold(1);static unsigned char data[16*1024*1024];R0V3Event e{};e.kind=RV_SEND;lift_r0v3_event(&e,data,sizeof data);lift_r0v3_event(&e,data,sizeof data);r0v3_test_hold(0);}
 else if(mode>=8&&mode<=10)lift_r0v3_fail(mode-2);
 if(mode!=11&&lift_r0v3_enabled()){R0V3Event e{};e.kind=RV_FRAME;for(int i=0;i<3;i++)lift_r0v3_event(&e,nullptr,0);}
 lift_r0v3_stop();
 const char* text=lift_r0v3_status_text();
 assert(mode==0?strstr(text,"PREFIJO CERRADO")!=nullptr:(strstr(text,"ERROR")||strstr(text,"INCOMPLETO")));
 // Repeated reads and stop do not dismiss final result. Only later acknowledgement.
 const auto prior=visible.load();lift_r0v3_stop();assert(visible==prior);
 lift_r0v3_ack_status();assert(!*lift_r0v3_status_text());
 puts("PASS persistent state and explicit later acknowledgement");
}
