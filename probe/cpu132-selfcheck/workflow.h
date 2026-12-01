// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
namespace Selfcheck132 {
struct Outcome { int code; const char* reason; };
struct Journal {
 int fd=-1; bool good=false;
 int (*sync)(int)=nullptr;
 explicit Journal(const char* path, int (*s)(int)=nullptr):sync(s){
  fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
  good=fd>=0;
  if(good) Put("START");
 }
 bool Put(const char* text){
  if(!good)return false;
  const char* parts[]={text,"\n"};
  for(auto part:parts){size_t n=strlen(part);while(n){ssize_t r=write(fd,part,n);if(r<0&&errno==EINTR)continue;if(r<=0){good=false;return false;}part+=r;n-=r;}}
  good=(sync?sync(fd):fsync(fd))==0;return good;
 }
 ~Journal(){if(fd>=0)close(fd);}
};
inline Outcome ReadMarker(const char* path){
 FILE* f=fopen(path,"rb");
 if(!f)return {100,"OFF marker unavailable"};
 char bytes[4]{};size_t n=fread(bytes,1,sizeof bytes,f);bool error=ferror(f);int close_rc=fclose(f);
 return n==2&&bytes[0]=='1'&&bytes[1]=='\n'&&!error&&!close_rc?Outcome{0,"ON exact 31 0a"}:Outcome{100,"OFF marker invalid or read/close failure"};
}
struct Backend {
 virtual ~Backend()=default;
 virtual Outcome Marker()=0; // 0 ON, 100 OFF (not a measurement failure).
 virtual Outcome Step(unsigned)=0;
 virtual void Cleanup(Journal&)=0;
 virtual void Show(Outcome,const char*)=0;
};
inline constexpr const char* Stages[]={"create_instance","count_devices","enumerate_devices","count_queues","select_queue","count_extensions","enumerate_extensions","create_device","mkdir_results","measure"};
inline Outcome Run(Journal& j,Backend& b){
 if(!j.good)return {2,"START persistence failed"};
 Outcome r{0,"complete"};
 try {
  if(!j.Put("BEFORE marker"))r={2,"journal failure before marker"};
  else {
   r=b.Marker();
   char line[256];snprintf(line,sizeof line,"AFTER marker code=%d reason=%s",r.code,r.reason);
   if(!j.Put(line))r={2,"journal failure after marker"};
  }
  if(r.code==0)for(unsigned i=0;i<sizeof(Stages)/sizeof(*Stages);++i){
   char line[256];snprintf(line,sizeof line,"BEFORE %s",Stages[i]);
   if(!j.Put(line)){r={2,"journal failure before stage"};break;}
   r=b.Step(i);
   snprintf(line,sizeof line,"AFTER %s code=%d reason=%s",Stages[i],r.code,r.reason);
   if(!j.Put(line)){r={2,"journal failure after stage"};break;}
   if(r.code)break;
  }
 }catch(...){r={3,"C++ exception"};}
 // Vulkan cleanup precedes consoleInit: the console owns GSV.
 b.Cleanup(j);
 if(r.code==100)r.code=0;
 char line[256];snprintf(line,sizeof line,"FINAL code=%d reason=%s",r.code,r.reason);
 if(!j.Put(line))r={2,"journal persistence failed; FINAL not durable"};
 return r;
}
inline Outcome Execute(Journal& j,Backend& b,const char* path){
 Outcome r=Run(j,b);if(j.fd>=0){int rc=close(j.fd);j.fd=-1;if(rc)r={2,"journal close failed"};}b.Show(r,path);return r;
}
}
