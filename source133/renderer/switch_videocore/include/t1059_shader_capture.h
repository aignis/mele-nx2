// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <atomic>
#include <map>
#include <string>
#include <vector>
#include <filesystem>
#include <fstream>
#include <fcntl.h>
#include <unistd.h>
#include "common/sha1.h"
#include "common/serdes.h"
#include "t8_cache_identity.h"
extern "C" const char* lift_session_build(void) __attribute__((weak));
extern "C" const char* lift_session_run(void) __attribute__((weak));
extern "C" const char* lift_session_directory(void) __attribute__((weak));
#ifdef __SWITCH2__
extern "C" uint32_t fsdevCommitDevice(const char*);
#endif
extern "C" int lift_shader_capture_enabled(void) __attribute__((weak));
namespace T1059 {
inline bool SyncDirectory(const std::string& dir) {
#ifdef __SWITCH2__
 // Match lift_session's SD device commit, including directory entries on Horizon.
 return fsdevCommitDevice("sdmc")==0;
#else
 int fd=open(dir.c_str(),O_RDONLY);if(fd<0)return false;
 bool ok=!fsync(fd);if(close(fd))ok=false;return ok;
#endif
}

inline std::atomic<unsigned> serial{};
inline constexpr size_t MaxBytes=1024*1024, MaxReads=4096, MaxCaptures=128;
inline std::string Hash(const void* p,size_t n) {
 sha1::SHA1 h; h.processBytes(p,n); sha1::SHA1::digest8_t d; h.getDigestBytes(d);
 std::string s;constexpr char hex[]="0123456789abcdef";for(auto b:d){s+=hex[b>>4];s+=hex[b&15];}return s;
}
struct Read { uint64_t address; uint32_t kind; bool valid; std::vector<unsigned char> bytes; };
struct Context;
inline thread_local Context* current{};
struct Context {
 Context* previous{}; bool enabled{},closed{},translation{};std::string error,build,run,dir;
 std::vector<unsigned char> code,ud,profile;std::vector<Read> reads;size_t bytes{};
 std::map<uint64_t,unsigned char> memory;std::map<uint64_t,bool> validity;uint64_t base{};
 void Fail(const char* why){if(error.empty())error=why;}
 Context(const void* c,size_t n,const void* u,size_t un,uint64_t b,const void* pr=nullptr,size_t pn=0):previous(current),base(b) {
  current=this;
  if(!lift_session_directory || !lift_session_build || !lift_session_run)return;
  const char* root=lift_session_directory();const char* bi=lift_session_build();const char* ri=lift_session_run();
  if(!root||!bi||!ri||!*bi||!*ri)return;
  std::error_code ec;
  bool opted=lift_shader_capture_enabled ? lift_shader_capture_enabled()!=0 : std::filesystem::exists(std::string(root)+"/shader-inputs.enable",ec);
  if(ec){enabled=true;Fail("opt-in stat failed");return;}
  if(!opted)return;
  enabled=true;build=bi;run=ri;
  dir=root;
  if(n>MaxBytes||un>64||!n){Fail("input limit");return;}
  code.assign((const unsigned char*)c,(const unsigned char*)c+n);ud.assign((const unsigned char*)u,(const unsigned char*)u+un);bytes=n+un;
  if(pn>MaxBytes-bytes){Fail("profile limit");return;}
  if(pn)profile.assign((const unsigned char*)pr,(const unsigned char*)pr+pn);bytes+=pn;
 }
 ~Context(){current=previous;if(enabled&&translation&&!closed)std::fprintf(stderr,"T1059_FAILED %s %s\n",dir.c_str(),error.empty()?"no matching persisted meta":error.c_str());}
 void Record(uint64_t addr,const void* p,size_t n,bool valid,uint32_t kind) {
  if(!enabled||!error.empty())return;
  if(reads.size()>=MaxReads||n>MaxBytes-bytes||addr>UINT64_MAX-n){Fail("read limit");return;}
  const auto* b=(const unsigned char*)p;
  for(size_t i=0;i<n;++i){auto [it,ok]=validity.emplace(addr+i,valid);if(!ok&&it->second!=valid){Fail("conflicting mapping outcome");return;}}
  if(valid)for(size_t i=0;i<n;++i){auto [it,ok]=memory.emplace(addr+i,b[i]);if(!ok&&it->second!=b[i]){Fail("conflicting read");return;}}
  reads.push_back({addr,kind,valid,{b,b+n}});bytes+=n;
 }
 bool Persist(const std::string& name,const std::vector<unsigned char>& data){
  #ifdef T1059_TEST_IO
  extern bool FailPersist(const std::string&);if(FailPersist(name))return false;
  #endif
  std::string path=dir+"/"+name;int fd=open(path.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);if(fd<0)return false;
  size_t off=0;bool ok=true;while(off<data.size()){auto n=write(fd,data.data()+off,data.size()-off);if(n<=0){ok=false;break;}off+=n;}
  if(fsync(fd))ok=false;if(close(fd))ok=false;
  std::ifstream in(path,std::ios::binary);std::vector<unsigned char> check{std::istreambuf_iterator<char>(in),{}};
  return ok&&check==data;
 }
 void Finish(const std::vector<unsigned char>& meta,uint64_t hash,uint64_t idx) {
  if(!enabled||closed)return;
  auto id=serial.fetch_add(1);if(id>=MaxCaptures){Fail("capture limit");return;}
  dir+="/shader-input-"+std::to_string(id);
  std::error_code ec;
  if(!std::filesystem::create_directory(dir,ec)){Fail("directory conflict or I/O failure");return;}
  if(!error.empty()||dir.empty()){std::fprintf(stderr,"T1059_FAILED %s\n",error.c_str());return;}
  if(meta.size()>MaxBytes-bytes){Fail("meta limit");return;}
  // Compare the values consumed by the decoder against the captured code span.
  // The decoder records its return value; this never rereads guest memory.
  for (const auto& r:reads) if(r.valid) for(size_t i=0;i<r.bytes.size();++i) {
      const auto at=r.address+i;
      if(at>=base && at-base<code.size() && code[at-base]!=r.bytes[i]) {Fail("code changed during translation");return;}
  }
  Serialization::Archive ar;Serialization::Writer w{ar};
  w.Write(uint32_t{1});w.Write(build);w.Write(run);w.Write(std::string(T8_CACHE_ID));w.Write(hash);w.Write(idx);w.Write(base);w.Write(code);w.Write(ud);w.Write(profile);
  w.Write(reads.size());for(auto& r:reads){w.Write(r.address);w.Write(r.kind);w.Write(r.valid);w.Write(r.bytes);}
  auto data=ar.TakeOff();std::string manifest="T1059-v1 sha1\ninputs "+Hash(data.data(),data.size())+"\nmeta478 "+Hash(meta.data(),meta.size())+"\n";
  if(!Persist("inputs",data)||!Persist("meta478",meta)||!Persist("hashes",{manifest.begin(),manifest.end()})){Fail("persist inputs/meta/hashes");return;}
  if(!SyncDirectory(dir)){Fail("directory sync");return;}
  if(!Persist("complete",{'1','\n'})){Fail("persist complete");return;}
  if(!SyncDirectory(dir)){unlink((dir+"/complete").c_str());Fail("complete sync");return;}
  closed=true;std::fprintf(stderr,"T1059_COMPLETE %s\n",dir.c_str());
 }
};
inline void Record(uint64_t addr,const void* p,size_t n,bool valid,uint32_t kind=0){if(current)current->Record(addr,p,n,valid,kind);}
}
