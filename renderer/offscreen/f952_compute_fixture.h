// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "f952_compute_memory.h"
#include <fstream>
struct Reader {
  std::ifstream f;
  explicit Reader(const char *p) : f(p, std::ios::binary) {
    if (!f)
      throw std::runtime_error("open fixture");
  }
  template <class T> T get() {
    T v{};
    take(&v, sizeof(v));
    return v;
  }
  void take(void *p, size_t n) {
    if (!f.read(static_cast<char *>(p), n))
      throw std::runtime_error("fixture truncated");
  }
};
struct Fixture {
  std::shared_ptr<std::vector<u8>> source, output, constant, code;
  std::unique_ptr<E3::FrozenGuest> guest;
  Fixture(const char *package, const char *rawcode, u64 code_address = 0) {
    Reader r(package);
    char magic[8];
    r.take(magic, 8);
    if (memcmp(magic, "E3GCN002", 8))
      throw std::runtime_error("package magic");
    auto count = r.get<u32>();
    auto push = r.get<u32>();
    u32 grid[3];
    r.take(grid, sizeof(grid));
    if (count != 3 || push > 4096 || grid[0] != 32640 || grid[1] != 1 ||
        grid[2] != 1)
      throw std::runtime_error("package metadata");
    std::vector<u8> tmp(push);
    r.take(tmp.data(), push);
    guest = std::make_unique<E3::FrozenGuest>();
    for (u32 i = 0; i < count; ++i) {
      auto flags = r.get<u32>();
      auto address = r.get<u64>();
      auto n = r.get<u64>();
      if (n > 16 * 1024 * 1024)
        throw std::runtime_error("package extent");
      auto b = std::make_shared<std::vector<u8>>(n);
      r.take(b->data(), n);
      auto kind = E3::FrozenGuest::Kind::Constant;
      if (address == E3::FrozenGuest::Source) {
        source = b;
        kind = E3::FrozenGuest::Kind::SourceData;
      } else if (address == E3::FrozenGuest::Output) {
        output = b;
        kind = E3::FrozenGuest::Kind::OutputData;
      } else
        constant = b;
      if (flags != (kind == E3::FrozenGuest::Kind::OutputData ? 1u : 0u))
        throw std::runtime_error("fixture resource flags");
      guest->Add(address, b, kind);
    }
    Reader c(rawcode);
    char program_magic[8];
    c.take(program_magic, 8);
    if (memcmp(program_magic, "E3CP0001", 8))
      throw std::runtime_error("program package magic");
    auto recorded_code = c.get<u64>();
    auto recorded_meta = c.get<u64>();
    auto code_size = c.get<u32>();
    auto meta_size = c.get<u32>();
    if ((code_address && code_address != recorded_code) || code_size != 64 ||
        meta_size != 32)
      throw std::runtime_error("program package extents");
    code = std::make_shared<std::vector<u8>>(code_size);
    c.take(code->data(), code_size);
    auto meta = std::make_shared<std::vector<u8>>(meta_size);
    c.take(meta->data(), meta_size);
    if (c.f.peek() != std::char_traits<char>::eof())
      throw std::runtime_error("program package trailing bytes");
    guest->Add(recorded_code, code, E3::FrozenGuest::Kind::Code);
    guest->SetProgramMetadata(recorded_code, recorded_meta, meta);
    guest->FreezeAndMap();
    E3::guest = guest.get();
  }
  void SimulateDispatchFence() {
    guest->Protect(E3::FrozenGuest::Source, E3::FrozenGuest::Bytes, 1);
    guest->Protect(E3::FrozenGuest::Output, E3::FrozenGuest::Bytes, 1);
    guest->RecordDispatch();
    guest->DispatchFenceReached();
  }
};
