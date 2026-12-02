// SPDX-License-Identifier: GPL-3.0-or-later
#include <cstring>
#include <string>
#include <stdexcept>
#include <cassert>
#include <iostream>
#include "common/serdes.h"
template<class T>void Reject(size_t count){
 std::vector<u8> bytes(sizeof(count));memcpy(bytes.data(),&count,sizeof(count));
 Serialization::Archive ar{std::move(bytes)};Serialization::Reader reader{ar};T out;
 bool caught=false;try{reader.Read(out);}catch(const std::runtime_error&){caught=true;}assert(caught && out.empty());
}
int main(){Reject<std::string>(SIZE_MAX);Reject<std::vector<u32>>(SIZE_MAX);Reject<std::string>(1048577);Reject<std::vector<u32>>(1048577);
 std::vector<u8> bytes(1);Serialization::Archive ar{std::move(bytes)};Serialization::Reader r{ar};u64 value=0;bool caught=false;try{r.Read(value);}catch(const std::runtime_error&){caught=true;}assert(caught);
 std::cout<<"PASS actual generated Reader rejects oversized vectors/strings and truncated scalar before allocation\n";
}
