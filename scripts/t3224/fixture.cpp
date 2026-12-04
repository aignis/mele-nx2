#include "lift_frame_accounting.h"
#include "lift_capture_exit.h"
#include <cassert>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <string>
static std::string mode,dir;static FILE* frame;static unsigned opens;static uint64_t ticks;
extern "C" FILE* __real_fopen(const char*,const char*);
extern "C" int __real_fflush(FILE*);
extern "C" int __real_fclose(FILE*);
extern "C" FILE* __wrap_fopen(const char* p,const char* m){if(strstr(p,"frame-cpu-waits")){++opens;if(mode=="open"){errno=EACCES;return nullptr;}frame=__real_fopen(mode=="write"?"/dev/full":p,mode=="write"?"w":m);if(frame&&mode=="write")setvbuf(frame,nullptr,_IONBF,0);return frame;}return __real_fopen(p,m);}
extern "C" int __wrap_fflush(FILE* f){if(f==frame&&(mode=="flush"||mode=="first")){errno=ENOSPC;return EOF;}return __real_fflush(f);}
extern "C" int __wrap_fclose(FILE* f){int rc=__real_fclose(f);if(f==frame&&mode=="close"){errno=EIO;return EOF;}return rc;}
extern "C" const char* lift_session_build(){return "build";}
extern "C" const char* lift_session_run(){return "run";}
extern "C" int lift_session_path(char* p,size_t n,const char* name){if(mode=="path"){errno=ENOENT;return 0;}snprintf(p,n,"%s/%s",dir.c_str(),name);return 1;}
extern "C" int lift_threads_frame_one(uint32_t,int32_t,int32_t,uint64_t,LiftFrameThread*){return 0;}
extern "C" int lift_threads_frame_main(LiftFrameThread*,int){return 0;}
extern "C" int lift_threads_frame_all(LiftFrameThread* p,size_t){*p={};p->handle=p->tid=p->generation=1;p->frequency=1000000000;p->ticks=p->wall_end=++ticks;return 1;}
int main(int argc,char** argv){assert(argc==4);dir=argv[1];mode=argv[2];bool first=std::string(argv[3])=="frame-first";assert(lift_capture_exit_begin(8));FILE* rest[7];for(int i=0;i<7;i++){std::string p=dir+"/other"+std::to_string(i);rest[i]=lift_capture_io_open(p.c_str(),"wx");assert(rest[i]);}lift_frame_begin(1);for(int i=0;i<4;i++)lift_frame_cut(1,i);if(mode=="first")lift_capture_io_report("prior",EPERM);
auto finish=[](){lift_frame_end();lift_frame_end();};if(first){finish();assert(!lift_capture_exit_closed());}for(auto f:rest)assert(lift_capture_io_close(f)==0);if(!first){assert(!lift_capture_exit_closed());finish();}assert(lift_capture_exit_closed());int expected=mode=="success"?0:mode=="path"?ENOENT:mode=="open"?EACCES:mode=="close"?EIO:mode=="first"?EPERM:ENOSPC;assert(lift_capture_exit_error()==expected);assert(opens==(mode=="path"?0:1));assert(!lift_capture_exit_poll(0));unsigned rev=lift_capture_exit_revision();lift_capture_exit_presented_revision(100,rev);assert(!lift_capture_exit_poll(2099));assert(lift_capture_exit_poll(2100));printf("PASS %s %s result=%s cause=%d opens=%u\n",argv[3],mode.c_str(),expected?"Incompleta":"Guardada",expected,opens);}
