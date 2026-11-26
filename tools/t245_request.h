#pragma once
#include <cstdint>
namespace T241 {
struct Request {
 char magic[8]={'T','2','4','1','R','E','Q','1'};
 uint32_t stage{},logical{},runtime_size{},profile_size{};
 uint64_t code_words{},hash{},base{},permutation{};
 uint32_t user_words{},binding_size{};
};
static_assert(sizeof(Request)==64);
}
