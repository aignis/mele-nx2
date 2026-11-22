// SPDX-License-Identifier: GPL-2.0-or-later
// Host boundary tests only. Fences/dispatch are explicitly simulated, not GPU
// evidence.
#include "f952_compute_fixture.h"
#include "f952_compute_memory.h"
#include <fstream>
#include <functional>
int main(int argc, char **argv) {
  setvbuf(stdout, nullptr, _IONBF, 0);
  if (argc != 3)
    return 2;
  try {
    unsigned negatives = 0;
    auto reject = [&](const char *name, auto fn, const char *marker) {
      bool rejected = false;
      try {
        fn();
      } catch (const std::exception &e) {
        if (!strstr(e.what(), marker))
          throw;
        rejected = true;
        printf("BOUNDARY_NEGATIVE name=%s reason=%s\n", name, e.what());
      }
      if (!rejected)
        throw std::runtime_error(name);
      ++negatives;
    };
    {
      Fixture f(argv[1], argv[2]);
      (*f.source)[0] ^= 1;
      reject("source-mutated", [&] { f.guest->CheckFrozen(); }, "mutated");
    }
    {
      Fixture f(argv[1], argv[2]);
      reject("premature-read", [&] { f.guest->Result(); }, "incomplete");
      reject(
          "premature-download", [&] { f.guest->AuthorizeDownload(); },
          "premature");
      f.guest->Protect(E3::FrozenGuest::Source, E3::FrozenGuest::Bytes, 1);
      f.guest->Protect(E3::FrozenGuest::Output, E3::FrozenGuest::Bytes, 1);
      reject(
          "omitted-dispatch", [&] { f.guest->DispatchFenceReached(); },
          "without real dispatch");
      reject(
          "unprotect-before-fence",
          [&] { f.guest->Protect(E3::FrozenGuest::Source, 4096, 3); },
          "premature");
      reject(
          "cross-domain",
          [&] {
            u8 b[4];
            f.guest->Read(0xfffffffe, b, 4);
          },
          "crosses");
      reject(
          "guest-host-fallback",
          [&] {
            f.guest->RequireHost(
                reinterpret_cast<void *>(E3::FrozenGuest::Source), 4);
          },
          "guest pointer");
      u8 host[4];
      reject(
          "unregistered-host", [&] { f.guest->RequireHost(host, 4); },
          "unregistered host");
    }
    {
      Fixture f(argv[1], argv[2]);
      f.SimulateDispatchFence();
      f.guest->AuthorizeDownload();
      f.guest->DownloadFenceReached();
      E3::HostSpanScope host(f.source->data(), f.source->size());
      reject(
          "write-outside-output",
          [&] { f.guest->Write(E3::FrozenGuest::Source, f.source->data(), 4); },
          "outside output");
      f.guest->Write(E3::FrozenGuest::Output, f.source->data(),
                     f.source->size());
      auto result = f.guest->Result();
      if (result != *f.source)
        throw std::runtime_error("host A/B");
      puts("BOUNDARY_SIMULATED_FENCE_COPY_PASS gpu_executed=0");
    }
    {
      Fixture f(argv[1], argv[2]);
      f.SimulateDispatchFence();
      f.guest->AuthorizeDownload();
      f.guest->DownloadFenceReached();
      E3::HostSpanScope host(f.output->data(), f.output->size());
      f.guest->Write(E3::FrozenGuest::Output, f.output->data(),
                     f.output->size());
      reject("sentinel-result", [&] { f.guest->Result(); }, "hash mismatch");
    }
    {
      E3::FrozenGuest g;
      g.Add(0x100040, std::make_shared<std::vector<u8>>(4),
            E3::FrozenGuest::Kind::Code);
      reject(
          "page-alias-code-data",
          [&] {
            g.Add(0x102000, std::make_shared<std::vector<u8>>(4),
                  E3::FrozenGuest::Kind::Constant);
          },
          "aliases");
    }
    printf("HOST_BOUNDARY_PASS negatives=%u gpu_executed=0\n", negatives);
    E3::guest = nullptr;
    return 0;
  } catch (const std::exception &e) {
    printf("HOST_BOUNDARY_FAIL %s\n", e.what());
    return 1;
  }
}
