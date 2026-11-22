// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "common/types.h"
#include "guest_memory.h"
#include <algorithm>
#include <array>
#include <atomic>
#include <cstdio>
#include <iomanip>
#include <map>
#include <mutex>
#include <sstream>
#include <string>
#include <xxhash.h>
namespace E3::HashDetail {
// SHA implementation is reused; replay phase accounting has no scope in this
// bank.
enum class WorkPhase { Hash };
struct WorkScope {
  explicit WorkScope(WorkPhase) {}
};
#include "../replay/sha256.h"
} // namespace E3::HashDetail

namespace E3 {
inline std::string Digest(std::span<const u8> bytes) {
  HashDetail::Sha256 sha(true);
  sha.update(bytes.data(), bytes.size());
  return sha.hexdigest();
}
class FrozenGuest {
public:
  static constexpr u64 DomainEnd = 1ULL << 32, Source = 0x7cb68000,
                       Output = 0x7c370000, Bytes = 0x7f8000;
  static constexpr const char *Expected =
      "06884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253";
  enum class Kind { Code, Constant, SourceData, OutputData };
  struct Event {
    u64 address, size;
    u32 perms;
  };

private:
  struct Region {
    u64 address;
    Kind kind;
    std::shared_ptr<std::vector<u8>> original, backing;
    u64 page;
    std::string input_hash, frozen_hash;
  };
  Me1::GuestMemory memory;
  std::shared_ptr<std::vector<u8>> metadata_original, metadata_owned;
  u64 metadata_code = 0, metadata_address = 0;
  std::string metadata_hash;
  std::vector<Region> regions;
  std::vector<Event> protections;
  std::map<u64, u32> protected_pages;
  std::vector<std::pair<u64, u64>> host_spans;
  bool frozen = false, submitted = false, dispatch_fence = false,
       download_fence = false, download_authorized = false;
  u64 written = 0;
  mutable std::recursive_mutex lock;
  static void Range(u64 a, u64 n) {
    if (!n || a >= DomainEnd || n > DomainEnd - a)
      throw std::runtime_error("guest range crosses 2^32 or is empty");
  }
  static bool Inside(u64 a, u64 n, u64 base, u64 size) {
    return n && a >= base && n <= size && a - base <= size - n;
  }
  static void Increment(std::atomic<u64> &v) {
    auto n = v.load();
    for (;;) {
      if (n == UINT64_MAX)
        throw std::runtime_error("counter overflow rejected");
      if (v.compare_exchange_weak(n, n + 1))
        return;
    }
  }

public:
  std::atomic<u64> reads{}, writes{}, watch_changes{}, obtains{}, binds{},
      dispatches{}, compiles{};
  void Add(u64 a, std::shared_ptr<std::vector<u8>> data, Kind kind) {
    std::scoped_lock lk(lock);
    if (frozen || !data)
      throw std::runtime_error("fixture already frozen or missing");
    Range(a, data->size());
    const u64 end = a + data->size(), page = a & ~u64(16383),
              limit = (end + 16383) & ~u64(16383);
    for (auto &r : regions) {
      const auto rend =
          r.page +
          ((r.address - r.page + r.original->size() + 16383) & ~u64(16383));
      if (page < rend && r.page < limit)
        throw std::runtime_error("fixture aliases 4/16 KiB page or code/data");
      const u64 h = reinterpret_cast<u64>(data->data()),
                rh = reinterpret_cast<u64>(r.original->data());
      if (h <= rh ? rh - h < data->size() : h - rh < r.original->size())
        throw std::runtime_error("fixture host aliases code/data");
    }
    if ((kind == Kind::SourceData && (a != Source || data->size() != Bytes)) ||
        (kind == Kind::OutputData && (a != Output || data->size() != Bytes)))
      throw std::runtime_error("fixture source/output extent");
    regions.push_back({a, kind, std::move(data), {}, page, {}, {}});
  }
  void SetProgramMetadata(u64 code, u64 address,
                          std::shared_ptr<std::vector<u8>> bytes) {
    std::scoped_lock lk(lock);
    Range(address, bytes ? bytes->size() : 0);
    if (frozen || metadata_original || !bytes || bytes->size() != 32)
      throw std::runtime_error("invalid program metadata registration");
    metadata_code = code;
    metadata_address = address;
    metadata_original = std::move(bytes);
  }
  void FreezeAndMap() {
    std::scoped_lock lk(lock);
    if (frozen || regions.size() != 4)
      throw std::runtime_error(
          "fixture requires code, constant, source, output");
    if (!metadata_original)
      throw std::runtime_error("missing original BinaryInfo");
    metadata_hash = Digest(*metadata_original);
    if (metadata_hash !=
        "8b3eb091adebb68214379cbdc03cc9b3c283067d278fa79f6504ecc75e9ceec2")
      throw std::runtime_error("original BinaryInfo hash");
    metadata_owned = std::make_shared<std::vector<u8>>(*metadata_original);
    unsigned counts[4]{};
    // Hash every external input before publishing any mapping.
    for (auto &r : regions) {
      ++counts[unsigned(r.kind)];
      r.input_hash = Digest(*r.original);
      if (r.kind == Kind::Code &&
          (r.original->size() != 64 ||
           r.input_hash != "79c8da4b17e864dce55e1e842e51aca77e65af6bb384a164251"
                           "5717d898e1c60"))
        throw std::runtime_error("original GCN code hash");
      if (r.kind == Kind::Code) {
        u32 header[2];
        memcpy(header, r.original->data(), 8);
        const u64 offset = (u64(header[1]) + 1) * 8;
        if (header[0] != 0xbeeb03ff || r.address != metadata_code ||
            offset > DomainEnd - r.address ||
            metadata_address != r.address + offset)
          throw std::runtime_error("BinaryInfo header/address mismatch");
      }
      if (r.kind == Kind::Constant &&
          (r.address != 0x4fcf1080 || r.original->size() != 1152 ||
           r.input_hash != "136403572fd008b1012eb2211c2b3e602931ed875cddbb61e9a"
                           "0cc06d05ae7f6"))
        throw std::runtime_error("constant fixture hash/extent");
      if (r.kind == Kind::SourceData && r.input_hash != Expected)
        throw std::runtime_error("source fixture hash");
      if (r.kind == Kind::OutputData &&
          !std::all_of(r.original->begin(), r.original->end(),
                       [](u8 v) { return v == 0xcd; }))
        throw std::runtime_error("output sentinel");
    }
    for (auto c : counts)
      if (c != 1)
        throw std::runtime_error("fixture duplicate kind");
    for (auto &r : regions) {
      const u64 offset = r.address - r.page;
      auto backing = std::make_shared<std::vector<u8>>(
          (offset + r.original->size() + 16383) & ~u64(16383), 0xa5);
      std::copy(r.original->begin(), r.original->end(),
                backing->begin() + offset);
      if (reinterpret_cast<u64>(backing->data()) < DomainEnd)
        throw std::runtime_error("host backing lies in guest domain");
      if (r.kind == Kind::Code) {
        if (metadata_address < r.page ||
            metadata_address - r.page >
                backing->size() - metadata_owned->size())
          throw std::runtime_error("BinaryInfo outside registered code page");
        std::copy(metadata_owned->begin(), metadata_owned->end(),
                  backing->begin() + (metadata_address - r.page));
      }
      r.backing = backing;
      r.frozen_hash = Digest(*backing);
      memory.Map(r.page, backing);
      printf("FROZEN_MAP guest=0x%llx bytes=%zu kind=%u sha256=%s\n",
             (unsigned long long)r.address, r.original->size(),
             unsigned(r.kind), r.input_hash.c_str());
    }
    frozen = true;
  }
  void CheckFrozen() const {
    std::scoped_lock lk(lock);
    if (!frozen)
      throw std::runtime_error("fixture not frozen");
    if (!metadata_original || !metadata_owned ||
        Digest(*metadata_original) != metadata_hash ||
        Digest(*metadata_owned) != metadata_hash)
      throw std::runtime_error("original program metadata mutated");
    for (auto &r : regions) {
      if (Digest(*r.original) != r.input_hash)
        throw std::runtime_error("external fixture mutated after freeze");
      if (r.kind != Kind::OutputData) {
        if (Digest(*r.backing) != r.frozen_hash)
          throw std::runtime_error("mapped fixture mutated after freeze");
      } else {
        const auto offset = r.address - r.page;
        for (u64 i = 0; i < r.backing->size(); ++i)
          if ((i < offset || i >= offset + Bytes) && (*r.backing)[i] != 0xa5)
            throw std::runtime_error("output guard changed");
      }
    }
  }
  bool Valid(u64 a, u64 n = 1) const {
    std::scoped_lock lk(lock);
    try {
      Range(a, n);
      memory.Segments(a, n);
      return frozen;
    } catch (...) {
      return false;
    }
  }
  void Read(u64 a, void *out, u64 n) {
    std::scoped_lock lk(lock);
    Range(a, n);
    const auto host = reinterpret_cast<u64>(out);
    if (host < DomainEnd || n > UINT64_MAX - host)
      throw std::runtime_error("invalid host read destination");
    CheckFrozen();
    if (submitted && a < Output + Bytes && Output < a + n && written != Bytes)
      throw std::runtime_error("premature guest output read");
    if (!memory.Read(a, out, n))
      throw std::runtime_error("bounded guest read rejected");
    Increment(reads);
  }
  void RequireHost(const void *ptr, u64 n) const {
    std::scoped_lock lk(lock);
    const u64 a = reinterpret_cast<u64>(ptr);
    if (a < DomainEnd || !n || n > UINT64_MAX - a)
      throw std::runtime_error("guest pointer cannot use host memcpy");
    for (auto [base, size] : host_spans)
      if (Inside(a, n, base, size))
        return;
    throw std::runtime_error("unregistered host pointer range");
  }
  void PushHost(const void *ptr, u64 n) {
    std::scoped_lock lk(lock);
    const u64 a = reinterpret_cast<u64>(ptr);
    if (a < DomainEnd || !n || n > UINT64_MAX - a)
      throw std::runtime_error("invalid host span");
    host_spans.emplace_back(a, n);
  }
  void PopHost() {
    std::scoped_lock lk(lock);
    if (host_spans.empty())
      std::terminate();
    host_spans.pop_back();
  }
  void Write(u64 a, const void *in, u64 n) {
    std::scoped_lock lk(lock);
    Range(a, n);
    CheckFrozen();
    if (!dispatch_fence || !download_authorized || !download_fence ||
        !Inside(a, n, Output, Bytes) || a != Output + written)
      throw std::runtime_error(
          "writeback outside output/sequence or before fence");
    RequireHost(in, n);
    if (!memory.Write(a, in, n))
      throw std::runtime_error("GuestMemory write rejected");
    written += n;
    Increment(writes);
  }
  void MapEvent(u64 a, u64 n, bool unmap) {
    std::scoped_lock lk(lock);
    Range(a, n);
    if (!frozen || !Valid(a, n) ||
        (unmap && (!download_fence || written != Bytes)))
      throw std::runtime_error("invalid map/unmap lifetime");
    printf("PAGE_MAP guest=0x%llx bytes=%llu unmap=%u\n", (unsigned long long)a,
           (unsigned long long)n, unsigned(unmap));
  }
  void Protect(u64 a, u64 n, u32 perms) {
    std::scoped_lock lk(lock);
    Range(a, n);
    CheckFrozen();
    if (a % 4096 || n % 4096 || !Valid(a, n) || (perms != 1 && perms != 3))
      throw std::runtime_error("invalid Protect extent or permissions");
    if (perms == 3 && (!dispatch_fence || !download_fence || written != Bytes))
      throw std::runtime_error("premature unprotect");
    for (u64 p = a; p < a + n; p += 4096) {
      if (perms == 1 && protected_pages.contains(p))
        throw std::runtime_error("duplicate Read Protect");
      protected_pages[p] = perms;
    }
    protections.push_back({a, n, perms});
    Increment(watch_changes);
    printf("PROTECT guest=0x%llx bytes=%llu perms=%u fence=%u\n",
           (unsigned long long)a, (unsigned long long)n, perms,
           unsigned(dispatch_fence));
  }
  void CheckRequiredProtection() const {
    std::scoped_lock lk(lock);
    for (u64 base : {Source, Output}) {
      u64 count = 0;
      for (u64 p = base; p < base + Bytes; p += 4096) {
        auto it = protected_pages.find(p);
        if (it == protected_pages.end() || it->second != 1)
          throw std::runtime_error("source/output not exactly Read protected");
        ++count;
      }
      if (count != Bytes / 4096)
        throw std::runtime_error("Protect coverage");
    }
  }
  void RecordDispatch() {
    std::scoped_lock lk(lock);
    CheckFrozen();
    CheckRequiredProtection();
    if (submitted)
      throw std::runtime_error("unexpected duplicate dispatch");
    submitted = true;
    Increment(dispatches);
  }
  void DispatchFenceReached() {
    std::scoped_lock lk(lock);
    CheckFrozen();
    CheckRequiredProtection();
    if (!submitted || dispatches != 1)
      throw std::runtime_error("fence without real dispatch");
    dispatch_fence = true;
  }
  void AuthorizeDownload() {
    std::scoped_lock lk(lock);
    if (!dispatch_fence)
      throw std::runtime_error("premature download");
    download_authorized = true;
  }
  void DownloadFenceReached() {
    std::scoped_lock lk(lock);
    if (!download_authorized || !dispatch_fence)
      throw std::runtime_error("unsolicited download");
    download_fence = true;
  }
  std::vector<std::pair<u64, u64>> MappedRanges() const {
    std::scoped_lock lk(lock);
    if (!frozen)
      throw std::runtime_error("fixture not frozen");
    std::vector<std::pair<u64, u64>> out;
    for (auto &r : regions)
      out.emplace_back(r.page, r.backing->size());
    return out;
  }
  void CountObtain() { Increment(obtains); }
  void CountBind() { Increment(binds); }
  void CountCompile() { Increment(compiles); }
  std::vector<u8> Result() const {
    std::scoped_lock lk(lock);
    CheckFrozen();
    if (!dispatch_fence || !download_fence || written != Bytes)
      throw std::runtime_error("incomplete synchronized GuestMemory output");
    std::vector<u8> out(Bytes);
    if (!memory.Read(Output, out.data(), Bytes))
      throw std::runtime_error("result read");
    if (Digest(out) != Expected)
      throw std::runtime_error("GuestMemory output hash mismatch/sentinel");
    std::vector<u8> source(Bytes);
    if (!memory.Read(Source, source.data(), Bytes) || source != out)
      throw std::runtime_error("same-run GuestMemory source/output mismatch");
    return out;
  }
  std::span<const u32> Program(u64 a) const {
    std::scoped_lock lk(lock);
    CheckFrozen();
    for (auto &r : regions)
      if (r.kind == Kind::Code && r.address == a) {
        auto b = memory.Translate(a, r.original->size());
        if (b.size() % 4)
          throw std::runtime_error("code extent");
        return {reinterpret_cast<const u32 *>(b.data()), b.size() / 4};
      }
    throw std::runtime_error("unregistered guest program");
  }
  std::span<const u8> ProgramMetadata(u64 a) const {
    std::scoped_lock lk(lock);
    CheckFrozen();
    if (a != metadata_code || !metadata_owned)
      throw std::runtime_error("program metadata extent");
    return memory.Translate(metadata_address, metadata_owned->size());
  }
  u64 ProgramBase(u64 host) const {
    std::scoped_lock lk(lock);
    for (auto &r : regions)
      if (r.kind == Kind::Code &&
          reinterpret_cast<u64>(r.backing->data() + r.address - r.page) == host)
        return r.address;
    throw std::runtime_error("program base outside registered extents");
  }
};
inline FrozenGuest *guest{};
struct HostSpanScope {
  HostSpanScope(const void *p, u64 n) { guest->PushHost(p, n); }
  ~HostSpanScope() { guest->PopHost(); }
  HostSpanScope(const HostSpanScope &) = delete;
};
inline std::span<const u32> Program(u64 a) {
  if (!guest)
    throw std::runtime_error("guest not attached");
  return guest->Program(a);
}
inline u64 GuestProgramBase(u64 a) { return guest->ProgramBase(a); }
} // namespace E3
