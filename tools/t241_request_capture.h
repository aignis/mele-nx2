// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include "t245_request.h"
namespace T241 {
inline bool selected=false;
inline std::filesystem::path root;
inline void Write(const char* file,const void* p,size_t n) {
 std::ofstream f(root/file,std::ios::binary);f.write(static_cast<const char*>(p),n);if(!f)std::abort();
}
inline bool Before(const Shader::Info& info,const Shader::RuntimeInfo& runtime,const Shader::Profile& profile,
 std::span<const u32> code,size_t permutation,const Shader::Backend::Bindings& bindings) {
 const auto* env=std::getenv("ME1_T241_REQUEST");if(!env || !*env)return false;
 std::fprintf(stderr,"T241_BIND before stage=%u logical=%u hash=%llx permutation=%zu bindings=%u,%u,%u\n",unsigned(info.stage),unsigned(info.l_stage),(unsigned long long)info.pgm_hash,permutation,bindings.unified,bindings.buffer,bindings.user_data);
 if(selected || info.stage!=Shader::Stage::Vertex || !bindings.unified || permutation)return false;
 selected=true;root=env;std::filesystem::create_directories(root);
 Request request;request.stage=unsigned(info.stage);request.logical=unsigned(info.l_stage);request.runtime_size=sizeof(runtime);request.profile_size=sizeof(profile);request.code_words=code.size();request.hash=info.pgm_hash;request.base=info.pgm_base;request.permutation=permutation;request.user_words=info.user_data.size();request.binding_size=sizeof(bindings);
 std::ofstream f(root/"request.bin",std::ios::binary);
 const auto append=[&](const void* p,size_t n){f.write(static_cast<const char*>(p),n);};
 append(&request,sizeof(request));append(&bindings,sizeof(bindings));append(&runtime,sizeof(runtime));append(&profile,sizeof(profile));append(info.user_data.data(),info.user_data.size_bytes());append(code.data(),code.size_bytes());if(!f)std::abort();
 std::ofstream index(root/"memory.tsv");
 for(auto [address,size]:std::array{
#include "t241_ranges.inc"
 }) {
  char filename[64];std::snprintf(filename,sizeof(filename),"range-%llx.bin",(unsigned long long)address);
  const uint64_t prefix=address&4095;std::ofstream memory(root/filename,std::ios::binary);
  const std::array<char,4096> zero{};memory.write(zero.data(),prefix);memory.write(reinterpret_cast<const char*>(address),size);if(!memory)std::abort();
  index<<address<<'\t'<<size<<'\t'<<prefix<<'\t'<<filename<<'\n';
 }
 std::fprintf(stderr,"T241_REQUEST selected hash=%llx base=%llx stage=%u bindings=%u,%u,%u\n",(unsigned long long)request.hash,(unsigned long long)request.base,request.stage,bindings.unified,bindings.buffer,bindings.user_data);return true;
}
inline void After(bool capture,const Shader::Info& info,const Shader::RuntimeInfo& runtime,const Shader::Backend::Bindings& bindings,std::span<const u32> spv) {
 if(!std::getenv("ME1_T241_REQUEST"))return;
 std::fprintf(stderr,"T241_BIND after stage=%u logical=%u hash=%llx bindings=%u,%u,%u\n",unsigned(info.stage),unsigned(info.l_stage),(unsigned long long)info.pgm_hash,bindings.unified,bindings.buffer,bindings.user_data);
 if(!capture)return;
 Write("expected.bindings",&bindings,sizeof(bindings));Write("expected.runtime",&runtime,sizeof(runtime));Write("expected.spv",spv.data(),spv.size_bytes());
}
}
