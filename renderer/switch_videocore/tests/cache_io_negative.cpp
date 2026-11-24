// SPDX-License-Identifier: GPL-3.0-or-later
#define T8_CACHE_IO_TEST
#include "t8_cache_io.h"
#include <cassert>
#include <fstream>
#include <iostream>
namespace T8::Cache { const char* failure=""; bool Fail(const char* stage){return std::strcmp(stage,failure)==0;} }
int main(int argc,char** argv){
 assert(argc==2);std::filesystem::path dir=argv[1];std::filesystem::create_directories(dir);
 auto file=dir/"valid.key";const unsigned char data[]={1,2,3,4};std::vector<unsigned char> out;
 assert(T8::Cache::Write(file,data,sizeof(data)));assert(T8::Cache::Read(file,out));assert(out==std::vector<unsigned char>({1,2,3,4}));
 for(auto failure:{"write","flush","sync","close","replace"}){
  T8::Cache::failure=failure;assert(!T8::Cache::Write(file,"BAD!",4));T8::Cache::failure="";
  assert(T8::Cache::Read(file,out) && out==std::vector<unsigned char>({1,2,3,4}));
 }
 auto bad=dir/"bad.key";
 auto emit=[&](T8::Cache::Header h,size_t payload){FILE* f=std::fopen(bad.c_str(),"wb");assert(f);assert(std::fwrite(&h,1,sizeof(h),f)==sizeof(h));for(size_t i=0;i<payload;i++)std::fputc(1,f);assert(!std::fclose(f));};
 auto h=T8::Cache::MakeHeader(T8::Cache::MaxBlob+1);emit(h,0);assert(!T8::Cache::Read(bad,out) && out.empty());
 h=T8::Cache::MakeHeader(UINT64_MAX);emit(h,0);assert(!T8::Cache::Read(bad,out));
 h=T8::Cache::MakeHeader(10);emit(h,2);assert(!T8::Cache::Read(bad,out));
 h=T8::Cache::MakeHeader(2);emit(h,3);assert(!T8::Cache::Read(bad,out));
 h=T8::Cache::MakeHeader(2);h.identity[0]=h.identity[0]=='0'?'1':'0';emit(h,2);assert(!T8::Cache::Read(bad,out));
 std::ofstream(bad,std::ios::binary|std::ios::trunc)<<"short";assert(!T8::Cache::Read(bad,out));
 assert(T8::Cache::Read(file,out));
 std::cout<<"PASS bounded oversized/truncated reads, changed build identity, write/close/replace failures preserve valid cache\n";
}
