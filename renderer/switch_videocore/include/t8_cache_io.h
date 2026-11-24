// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdint>
#include <cerrno>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <vector>
#define XXH_INLINE_ALL
#include <xxhash.h>
#include <unistd.h>
#include <fcntl.h>
#include "t8_cache_identity.h"
namespace T8::Cache {
inline constexpr size_t MaxBlob = 64u * 1024 * 1024;
#ifdef T8_CACHE_IO_TEST
extern bool Fail(const char*);
extern int Rename(const char*,const char*);
#else
inline bool Fail(const char*) { return false; }
inline int Rename(const char* from,const char* to) {
#ifdef T8_CACHE_HORIZON_TEST
 if(std::getenv("T8_TEST_HORIZON_RENAME") && std::filesystem::exists(to)) {
  std::fprintf(stderr,"T8_TEST_RENAME_EEXIST %s\n",to);errno=EEXIST;return -1;
 }
#endif
 return std::rename(from,to);
}
#endif
struct Header { char identity[65]; unsigned char reserved[7]; uint64_t bytes; };
inline Header MakeHeader(size_t bytes) { Header h{}; std::memcpy(h.identity,T8_CACHE_ID,65);h.bytes=bytes;return h; }
inline bool Read(const std::filesystem::path& path,std::vector<unsigned char>& out) {
 out.clear();FILE* f=std::fopen(path.string().c_str(),"rb");if(!f)return false;
 Header h{};bool ok=std::fread(&h,1,sizeof(h),f)==sizeof(h);
 const auto expected=MakeHeader(0);
 ok=ok && !std::memcmp(h.identity,expected.identity,65) && h.bytes && h.bytes<=MaxBlob;
 if(ok){
  ok=std::fseek(f,0,SEEK_END)==0;
  const long total=std::ftell(f);
  ok=ok && total>=0 && static_cast<uint64_t>(total)==sizeof(h)+h.bytes && std::fseek(f,sizeof(h),SEEK_SET)==0;
 }
 if(ok){out.resize(static_cast<size_t>(h.bytes));ok=std::fread(out.data(),1,out.size(),f)==out.size() && !std::ferror(f);}
 if(std::fclose(f))ok=false;
 if(!ok)out.clear();
 return ok;
}
// Destination is never removed. A filesystem unable to replace atomically keeps its old cache.
inline bool Write(const std::filesystem::path& dst,const void* data,size_t bytes) {
 if(!bytes || bytes>MaxBlob)return false;
 std::filesystem::path tmp; int fd=-1;
 for(unsigned n=0;n<100000;n++) {
  tmp=dst;tmp+="."+std::to_string(n)+".tmp";
  fd=::open(tmp.string().c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);
  if(fd>=0)break;
  if(errno!=EEXIST)return false;
 }
 if(fd<0)return false;
 FILE* f=::fdopen(fd,"wb");
 if(!f){::close(fd);std::error_code ec;std::filesystem::remove(tmp,ec);return false;}
 const auto h=MakeHeader(bytes);
 bool ok=std::fwrite(&h,1,sizeof(h),f)==sizeof(h);
 if(ok)ok=!Fail("write") && std::fwrite(data,1,bytes,f)==bytes;
 if(std::fflush(f) || Fail("flush"))ok=false;
 if(::fsync(fileno(f)) || Fail("sync"))ok=false;
 if(std::fclose(f))ok=false;
 if(Fail("close"))ok=false;
 if(ok) {
  if(Fail("replace")) ok=false;
  else if(Rename(tmp.string().c_str(),dst.string().c_str())!=0) {
   ok=false;
   if(errno==EEXIST) {
    for(unsigned n=0;n<100000;n++) {
     auto old=dst;old += ".old-"+std::to_string(n);
     std::error_code ec;
     const auto status=std::filesystem::symlink_status(old,ec);
     if(ec && ec!=std::errc::no_such_file_or_directory)break;
     if(std::filesystem::exists(status))continue;
     if(Rename(dst.string().c_str(),old.string().c_str())!=0) { if(errno==EEXIST)continue; break; }
     if(Rename(tmp.string().c_str(),dst.string().c_str())==0) ok=true;
     else if(Rename(old.string().c_str(),dst.string().c_str())!=0)
      std::fprintf(stderr,"T8 cache restore failed; previous file retained at %s\n",old.string().c_str());
     break;
    }
   }
  }
 }
 if(!ok){std::error_code ec;std::filesystem::remove(tmp,ec);}
 return ok;
}

// Each generation must prove its profile before any shader blob can be read.
inline std::filesystem::path SelectProfile(const std::filesystem::path& root,const void* profile,size_t bytes) {
 if(!profile || !bytes || bytes>MaxBlob)return {};
 const auto hash=XXH3_128bits(profile,bytes);char name[48];
 std::snprintf(name,sizeof(name),"profile-%016llx%016llx",(unsigned long long)hash.high64,(unsigned long long)hash.low64);
 const auto family=root/T8_CACHE_ID/name;std::error_code ec;
 std::filesystem::create_directories(family,ec);if(ec)return {};
 for(unsigned generation=0;generation<4096;generation++) {
  const auto dir=family/("generation-"+std::to_string(generation));
  const bool fresh=std::filesystem::create_directory(dir,ec);if(ec)return {};
  const auto file=dir/"profile.bin";
  if(fresh) {
   if(Write(file,profile,bytes))return dir;
   return {}; // Leave this failed generation quarantined; never populate it.
  }
  std::vector<unsigned char> previous;
  if(Read(file,previous) && previous.size()==bytes && !std::memcmp(previous.data(),profile,bytes))return dir;
 }
 return {}; // Bounded enumeration, never adopt unverified entries.
}
}
