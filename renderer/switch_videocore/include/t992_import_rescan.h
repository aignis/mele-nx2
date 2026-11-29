// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdint>
#include <cstdio>
#include <limits>
#include "t400_metrics.h"
#include "t8_diag_switches.h"
#ifndef T992_IMPORT_RESCAN
#define T992_IMPORT_RESCAN 0
#endif
namespace T992 {
// Diagnostic only: Finish waits for GPU work, never suspends guest writers.
// Scan hashes whole pages; query ownership for the whole page, including edges.
template<class Scanner, class Finish, class GpuModified>
void BeforeQueueFlush(Scanner* scanner, uint64_t addr, uint64_t size,
                      Finish finish, GpuModified gpu_modified) {
    if constexpr (!T992_IMPORT_RESCAN) return;
    if (!scanner || !size || size > std::numeric_limits<uint64_t>::max()-addr) return;
    if (T8::Diag::Get(T8_DIAG_HASH) != T8_HASH_FULL) {
        std::fprintf(stderr,"T992 rejected hash=%u requires=HASH_FULL\n",T8::Diag::Get(T8_DIAG_HASH));
        return;
    }
    finish();
    scanner->AdvanceGen();
    const auto initial = T400::scan_initial.load();
    const auto changed = T400::scan_changed.load();
    const auto invalidations = scanner->GetTotalCounters().invalidations;
    uint64_t excluded=0, scanned=0, accepted_changes=0;
    const uint64_t first=addr & ~Scanner::PageMask;
    const uint64_t last=(addr+size-1) & ~Scanner::PageMask;
    for (uint64_t page=first;;page+=Scanner::PageSize) {
        if (gpu_modified(page,Scanner::PageSize)) {
            ++excluded;
            std::fprintf(stderr,"T992 range=%llx size=%llu action=exclude_gpu\n",
                (unsigned long long)page,(unsigned long long)Scanner::PageSize);
        } else {
            const auto before_changed=T400::scan_changed.load();
            const auto before_invalidations=scanner->GetTotalCounters().invalidations;
            const auto before_initial=T400::scan_initial.load();
            scanner->Scan(page,Scanner::PageSize); // retains GPU-image exclusion
            const auto dc=T400::scan_changed.load()-before_changed;
            const auto di=scanner->GetTotalCounters().invalidations-before_invalidations;
            if(dc) accepted_changes+=di;
            ++scanned;
            std::fprintf(stderr,"T992 range=%llx size=%llu action=scan scan_initial=%llu scan_changed=%llu invalidations=%llu\n",
                (unsigned long long)page,(unsigned long long)Scanner::PageSize,
                (unsigned long long)(T400::scan_initial.load()-before_initial),
                (unsigned long long)dc,(unsigned long long)di);
        }
        if(page==last) break;
    }
    std::fprintf(stderr,"T992 request=%llx size=%llu hash=FULL scanned=%llu excluded_gpu=%llu scan_initial=%llu scan_changed=%llu invalidations=%llu changed_invalidations=%llu\n",
        (unsigned long long)addr,(unsigned long long)size,(unsigned long long)scanned,
        (unsigned long long)excluded,(unsigned long long)(T400::scan_initial.load()-initial),
        (unsigned long long)(T400::scan_changed.load()-changed),
        (unsigned long long)(scanner->GetTotalCounters().invalidations-invalidations),
        (unsigned long long)accepted_changes);
}
}
