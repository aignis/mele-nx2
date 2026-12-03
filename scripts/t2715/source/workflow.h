// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
namespace Selfcheck132 {
struct Outcome { int code; const char* reason; const char* stage="startup"; long raw=0; int error=0; };
struct Journal {
 int fd=-1; bool good=false; int error=0;
 int (*sync)(int)=nullptr;
 explicit Journal(const char* path, int (*s)(int)=nullptr):sync(s){
  fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
  good=fd>=0;if(!good)error=errno;
  if(good) Put("START");
 }
 bool Put(const char* text){
  if(!good)return false;
  const char* parts[]={text,"\n"};
  for(auto part:parts){size_t n=strlen(part);while(n){ssize_t r=write(fd,part,n);if(r<0&&errno==EINTR)continue;if(r<=0){error=errno;good=false;return false;}part+=r;n-=r;}}
  good=(sync?sync(fd):fsync(fd))==0;if(!good)error=errno;return good;
 }
 ~Journal(){if(fd>=0)close(fd);}
};
inline Outcome ReadMarker(const char* path){
 FILE* f=fopen(path,"rb");
 if(!f)return {100,"OFF marker unavailable","marker",-1,errno};
 char bytes[4]{};size_t n=fread(bytes,1,sizeof bytes,f);bool error=ferror(f);int read_errno=error?errno:0;int close_rc=fclose(f);if(close_rc)read_errno=errno;
 return n==2&&bytes[0]=='1'&&bytes[1]=='\n'&&!error&&!close_rc?Outcome{0,"ON exact 31 0a","marker",long(n),0}:Outcome{100,"OFF marker invalid or read/close failure","marker",long(n),read_errno};
}
struct Backend {
 virtual ~Backend()=default;
 virtual Outcome Marker()=0; // 0 ON, 100 OFF (not a measurement failure).
 virtual Outcome Step(unsigned)=0;
 virtual void Cleanup(Journal&)=0;
 virtual Outcome Show(Outcome,Journal&,const char*)=0;
 virtual void Debug(const char*)=0;
};
inline constexpr const char* Stages[]={"create_instance","count_devices","enumerate_devices","count_queues","select_queue","count_extensions","enumerate_extensions","create_device","mkdir_results","measure"};
inline bool Record(Journal& j,Backend& b,const char* when,Outcome r,bool raw_known=true){
 char line[512];snprintf(line,sizeof line,"%s stage=%s code=%d raw=%s%ld errno=%d reason=%s",when,r.stage,r.code,raw_known?"":"NA:",r.raw,r.error,r.reason);
 bool ok=j.Put(line);if(!ok)b.Debug(line);return ok;
}
struct Display {
 virtual ~Display()=default;
 virtual bool Init()=0; // Check consoleInitialised, not merely pointer.
 virtual void Text(Outcome,const char*)=0;
 virtual void Frame()=0;
 virtual bool Active()=0;
 virtual unsigned Buttons()=0; // bit 0 = +; other bits prevent neutral state.
 virtual void Close()=0;
};
inline Outcome Present(Outcome r,Journal& j,Backend& b,Display& d,const char* path,bool interactive=true){
 Record(j,b,"BEFORE",{0,"recover console","console_init"},false);
 errno=0;bool ready=d.Init();int error=errno;
 Record(j,b,"AFTER",{ready?0:4,ready?"consoleInitialised true":"consoleInitialised false or null","console_init",ready?1:0,error});
 if(!ready){Outcome fail{4,"screen unavailable; original outcome follows on debug","console_init",0,error};Record(j,b,"FINAL_DISPLAY",fail);char line[384];snprintf(line,sizeof line,"CPU132 original stage=%s code=%d raw=%ld errno=%d reason=%s",r.stage,r.code,r.raw,r.error,r.reason);b.Debug(line);return fail;}
 if(!j.good){b.Debug("CPU132 persistence failed during screen recovery");r={2,"journal failure during screen recovery",r.stage,-1,j.error};}
 d.Text(r,path);
 Record(j,b,"BEFORE",{0,"present result before accepting input","console_update"},false);
 errno=0;d.Frame();error=errno;
 Record(j,b,"AFTER",{0,"consoleUpdate returned (void)","console_update",0,error},false);
 if(!interactive){
  Record(j,b,"DISPLAY_EXIT",{0,"automatic mode; result persisted; no button required","automatic_exit"});
  errno=0;d.Close();Record(j,b,"AFTER",{0,"consoleExit returned (void)","console_exit",0,errno},false);
  if(!j.good)return {2,"journal failure on automatic exit","automatic_exit",-1,j.error};
  return r;
 }
 bool released=false;
 for(;;){
  if(!d.Active()){Record(j,b,"DISPLAY_EXIT",{0,"system requested exit","applet_main_loop",0,0});break;}
  unsigned buttons=d.Buttons();if(buttons==0)released=true;
  if(released&&(buttons&1)){Record(j,b,"DISPLAY_EXIT",{0,"new plus after neutral input","button_plus",1,0});break;}
  d.Frame();
 }
 Record(j,b,"BEFORE",{0,"release console","console_exit"},false);
 errno=0;d.Close();error=errno;
 Record(j,b,"AFTER",{0,"consoleExit returned (void; release not independently verified)","console_exit",0,error},false);
 return r;
}
inline Outcome Run(Journal& j,Backend& b){
 Outcome r{0,"complete","startup"};
 if(!j.good)r={2,"START persistence failed","START",-1,j.error};
 else try {
  if(!Record(j,b,"BEFORE",{0,"read opt-in","marker"}))r={2,"journal failure before marker","marker",-1,j.error};
  else {
   r.stage="marker";r=b.Marker();r.stage="marker";
   if(!Record(j,b,"AFTER",r))r={2,"journal failure after marker","marker",-1,j.error};
  }
  if(r.code==0)for(unsigned i=0;i<sizeof(Stages)/sizeof(*Stages);++i){
   r.stage=Stages[i];
   if(!Record(j,b,"BEFORE",{0,"enter stage",Stages[i]})){r={2,"journal failure before stage",Stages[i],-1,j.error};break;}
   r=b.Step(i);r.stage=Stages[i];
   if(!Record(j,b,"AFTER",r)){r={2,"journal failure after stage",Stages[i],-1,j.error};break;}
   if(r.code)break;
  }
 }catch(...){r={3,"C++ exception",r.stage,0,errno};}
 b.Cleanup(j);
 if(r.code==100)r.code=0;
 if(!Record(j,b,"FINAL",r)) {r={2,"journal persistence failed; FINAL not durable",r.stage,-1,j.error};Record(j,b,"FINAL",r);}
 return r;
}
inline Outcome Execute(Journal& j,Backend& b,const char* path){
 Outcome r=Run(j,b);r=b.Show(r,j,path);
 if(j.fd>=0){int rc=close(j.fd);int error=errno;j.fd=-1;if(rc){r={2,"journal close failed","journal_close",rc,error};Record(j,b,"FINAL",r);}}
 return r;
}
}
