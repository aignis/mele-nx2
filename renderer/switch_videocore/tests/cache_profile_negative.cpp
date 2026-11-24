// SPDX-License-Identifier: GPL-3.0-or-later
#define T8_CACHE_IO_TEST
#include "t8_cache_io.h"
#include <cassert>
#include <iostream>
namespace T8::Cache {const char* failure="";bool Fail(const char* stage){return !strcmp(stage,failure);} int Rename(const char* a,const char* b){return std::rename(a,b);} }
int main(int argc,char**argv){assert(argc==2);std::filesystem::path root=argv[1];const char a[]="profile-a",b[]="profile-b";std::vector<unsigned char> data;
 auto dir=T8::Cache::SelectProfile(root,a,sizeof(a));assert(!dir.empty());assert(T8::Cache::Write(dir/"old.key","old",3));
 std::filesystem::rename(dir/"profile.bin",dir/"profile.bin.preserved");
 auto next=T8::Cache::SelectProfile(root,a,sizeof(a));assert(next!=dir && !next.empty());assert(!std::filesystem::exists(next/"old.key"));assert(T8::Cache::SelectProfile(root,a,sizeof(a))==next);
 assert(T8::Cache::Read(dir/"old.key",data) && data.size()==3);
 FILE*f=fopen((next/"profile.bin").c_str(),"wb");assert(f);fputs("corrupt",f);assert(!fclose(f));auto third=T8::Cache::SelectProfile(root,a,sizeof(a));assert(third!=next && !third.empty());assert(T8::Cache::SelectProfile(root,a,sizeof(a))==third);
 auto different=T8::Cache::SelectProfile(root,b,sizeof(b));assert(!different.empty() && different.parent_path()!=third.parent_path());assert(T8::Cache::SelectProfile(root,a,sizeof(a))==third);
 T8::Cache::failure="sync";auto unavailable=T8::Cache::SelectProfile(root,"profile-c",10);assert(unavailable.empty());T8::Cache::failure="";auto recovered=T8::Cache::SelectProfile(root,"profile-c",10);assert(!recovered.empty());
 std::cout<<"PASS lost/corrupt profile generations stay isolated over repeated opens; valid profile change separates namespace; failed profile publication stays unpopulated\n";
}
