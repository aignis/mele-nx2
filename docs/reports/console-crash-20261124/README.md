# Switch 2 crash 24-nov-2026 08:10 — cinematic after the character selector

Data pulled read-only by FTP from 192.168.1.36:5000, one connection at a time, at 09:23. Nothing
was deleted or overwritten. FTP does not report mtimes (all files show `Jan 1`), so files are
dated by the timestamps inside them.

## Which NRO

- `/switch/06-ME1-videocore-dirty.nro` (179.589.176 B, the newest numbered NRO on the SD; #528)
  is the last one deployed. 07/08 were not uploaded.
- The upstream logger (`sdmc:/me1/t8-upstream.log`) has a session starting at
  `2026-11-24 08:01:40` (line 1000), after the build of 06 (04:23) and the #537 test.
- The NRO itself does not write `sdmc:/06-ME1-videocore-dirty.partial|.log` because diag is off by
  default (`lift_nro_io.c:118`, `write_partial` only writes on errors or with diag). So there is no
  runtime log of the guest. `ME1-integration-videocore*.{log,partial}` and
  `runtime-lift*.crumbs*` are from older builds (startup only, or IME tests at flip 1970).
- There is no system crash report: no `atmosphere/crash_reports` on this SD (no Atmosphère), and
  nothing comparable under `kaihen/` (`nro-cleanup.txt` refers to hbmenu). `Nintendo/Album` was not read.

## Last live state (`me1_t8-upstream.log`)

- Session 08:01:40 → last line 08:10:31.292, about 8 min 51 s.
- 153 graphics pipelines compiled in the session. The last 2 s (08:10:29–08:10:31) are a dense burst
  of new fs/vs + graphics pipelines (new scene / cinematic shot).
- Line 1630–1631, thread `shadPS4:GpuCommandProcessor`:
  `buffer.cpp:89 Create: Assertion Failed! Failed allocating buffer with error ErrorOutOfDeviceMemory`.
- Last flip, last HLE call and last load phase are not available: diag is off, and the logger
  records neither flips nor HLE calls.

## Probable cause

This is a runtime crash, not a guest crash and not a manual exit. `UniqueBuffer::Create`
(`src/video_core/buffer_cache/buffer.cpp:71-89`, shadPS4) asks VMA for a buffer with
`VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT`. It fails with `VK_ERROR_OUT_OF_DEVICE_MEMORY`, and
`ASSERT_MSG` aborts the process.

- NVK on Switch 2 does not expose `VK_EXT_memory_budget` (`t8-upstream.log:46`, "unavailable").
  So VMA uses its heuristic budget: 80 % of the heap.
- The heap is 9.496.231.936 B (`e2-t4-vulkan-heaps-0000.txt`), so the budget is about 7,6 GB of
  VMA blocks in total. The same probe measured real failures from about 6,0–8,1 GB.
- So the videocore's GPU allocations, mostly buffer cache, textures and staging, grew until they
  hit the budget during the cinematic. It may be a genuine peak of the scene or a leak / missing
  eviction. These data do not separate the two.

## Minimal instrumentation needed

1. Every N flips and in the failure path (before the ASSERT), log `vmaGetHeapBudgets` /
   `vmaCalculateStatistics` (usage and budget per heap, block and allocation counts). On failure,
   also log the size and usage of the buffer that failed.
2. On that same line, log the flip counter, the last HLE call and the last file opened (the
   last loading phase), so we can tell a leak (linear growth with flips) from a scene peak.
3. Optional mitigation to test: on failure, release staging / evict and retry once before the
   ASSERT, or drop `WITHIN_BUDGET` when the budget is only heuristic.

Files: `me1_t8-upstream.log` (key), `me1_t8-videocore.log`, `e2-t4-vulkan-heaps-0000.txt`,
plus the older crumbs/partials for context. No game data or dumps were pulled.
