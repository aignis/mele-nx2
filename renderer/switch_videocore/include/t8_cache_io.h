// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <vector>
#define XXH_INLINE_ALL
#include <xxhash.h>
#include <unistd.h>
#include "t8_cache_identity.h"
namespace T8::Cache {
inline constexpr size_t MaxBlob = 64u * 1024 * 1024;
#ifdef T8_CACHE_IO_TEST
extern bool Fail(const char*);
#else
inline bool Fail(const char*) { return false; }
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
 auto tmp=dst;tmp+=".tmp";
 FILE* f=std::fopen(tmp.string().c_str(),"wb");if(!f)return false;
 const auto h=MakeHeader(bytes);
 bool ok=std::fwrite(&h,1,sizeof(h),f)==sizeof(h);
 if(ok)ok=!Fail("write") && std::fwrite(data,1,bytes,f)==bytes;
 if(std::fflush(f) || Fail("flush"))ok=false;
 if(::fsync(fileno(f)) || Fail("sync"))ok=false;
 if(std::fclose(f))ok=false;
 if(Fail("close"))ok=false;
 if(ok)ok=!Fail("replace") && std::rename(tmp.string().c_str(),dst.string().c_str())==0;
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
