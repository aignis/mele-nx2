// SPDX-License-Identifier: GPL-3.0-or-later
#define T8_CACHE_IO_TEST
#include "t8_cache_io.h"
#include <cassert>
#include <fstream>
#include <iostream>
namespace T8::Cache {
const char* failure=""; bool horizon=false, fail_publish=false;
bool Fail(const char* stage){return std::strcmp(stage,failure)==0;}
int Rename(const char* from,const char* to){
 if(horizon && std::filesystem::exists(to)){errno=EEXIST;return -1;}
 if(fail_publish && std::string(from).ends_with(".tmp")){fail_publish=false;errno=EIO;return -1;}
 return std::rename(from,to);
}
}
int main(int argc,char** argv){
 assert(argc==2);std::filesystem::path dir=argv[1];std::filesystem::create_directories(dir);
 auto file=dir/"valid.key";const unsigned char data[]={1,2,3,4};std::vector<unsigned char> out;
 assert(T8::Cache::ReadDetailed(dir/"missing",out)==T8::Cache::ReadStatus::Absent);
 assert(T8::Cache::ReadDetailed(dir,out)==T8::Cache::ReadStatus::IoError);
 assert(T8::Cache::Write(file,data,sizeof(data)));assert(T8::Cache::Read(file,out));assert(out==std::vector<unsigned char>({1,2,3,4}));
 for(auto failure:{"write","flush","sync","close","replace"}){
  T8::Cache::failure=failure;assert(!T8::Cache::Write(file,"BAD!",4));T8::Cache::failure="";
  assert(T8::Cache::Read(file,out) && out==std::vector<unsigned char>({1,2,3,4}));
 }
 T8::Cache::horizon=true;
 for(auto name:{"vkpc.bin","rewrite.key"}) {
  auto dst=dir/name;
  auto foreign=dst;foreign+=".0.tmp";std::ofstream(foreign)<<"foreign";
  for(const char* value:{"first","second","third"}) {
   assert(T8::Cache::Write(dst,value,std::strlen(value)));
   assert(T8::Cache::Read(dst,out));assert(std::string(out.begin(),out.end())==value);
  }
  {std::ifstream existing(foreign);std::string value;existing>>value;assert(value=="foreign");}
  std::ifstream before_file(dst,std::ios::binary);std::string before((std::istreambuf_iterator<char>(before_file)),{});before_file.close();
  T8::Cache::fail_publish=true;assert(!T8::Cache::Write(dst,"failure",7));
  std::ifstream after_file(dst,std::ios::binary);std::string after((std::istreambuf_iterator<char>(after_file)),{});assert(after==before);
 }
 T8::Cache::horizon=false;
 auto bad=dir/"bad.key";
 auto emit=[&](T8::Cache::Header h,size_t payload){FILE* f=std::fopen(bad.c_str(),"wb");assert(f);assert(std::fwrite(&h,1,sizeof(h),f)==sizeof(h));for(size_t i=0;i<payload;i++)std::fputc(1,f);assert(!std::fclose(f));};
 auto h=T8::Cache::MakeHeader(T8::Cache::MaxBlob+1);emit(h,0);assert(T8::Cache::ReadDetailed(bad,out)==T8::Cache::ReadStatus::Size && out.empty());
 h=T8::Cache::MakeHeader(UINT64_MAX);emit(h,0);assert(!T8::Cache::Read(bad,out));
 h=T8::Cache::MakeHeader(10);emit(h,2);assert(!T8::Cache::Read(bad,out));
 h=T8::Cache::MakeHeader(2);emit(h,3);assert(!T8::Cache::Read(bad,out));
 h=T8::Cache::MakeHeader(2);h.identity[0]=h.identity[0]=='0'?'1':'0';emit(h,2);assert(T8::Cache::ReadDetailed(bad,out)==T8::Cache::ReadStatus::Identity);
 std::ofstream(bad,std::ios::binary|std::ios::trunc)<<"short";assert(!T8::Cache::Read(bad,out));
 assert(T8::Cache::Read(file,out));
 std::cout<<"PASS bounded oversized/truncated reads, changed build identity, write/close/replace failures preserve valid cache\n";
}
