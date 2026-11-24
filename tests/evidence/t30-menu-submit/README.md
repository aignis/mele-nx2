# T30: real versus injected submissions in the frozen T27 candidate

Measured with the unchanged `d69cd5b38ac11ad4b2aeb70020bcdecd21c9da38` PC
replay binary, SHA-256 `1db160089e75c0d12fcdb33013bddd5d0969a4002cc088de8a34cff39a25c73b`.
No renderer source, generated overlay, object, library or executable was changed.
Guest execution remains cooperative in the candidate; this bank drives its ABI.

- 1686, main menu: one captured pair replayed, zero asynchronous, one drained.
  Its DCB contains 102 EventWrite, 48 EOS and 10 EOP packets.
- 2268, first-name confirmation / John: one captured pair replayed, zero
  asynchronous, one drained. Its DCB contains 62 EventWrite, 36 EOS and 10 EOP.

In each run, five additional submits belong to the bank: three NOP submits for
saturation, one WriteData/EOP test and one NOP for pending-close validation.
Four are asynchronous and the WriteData/EOP test drains. Their overlap is not
captured game work. InitSequence350 and helper commands are excluded from these
submission counts. Each run logs nine full Context drain completions, including
initialization, probe/callback helpers, real submit, three presents and shutdown;
this is a lifecycle count rather than nine game submissions.

The frozen route marks `guest_dependency` for every EventWrite/EOS/EOP packet,
so each real stream contains sufficient reasons to drain. Both DCBs were parsed
to completion, have no nested indirect PM4 streams and no CCB. These packet
counts are occurrences within one batch, not separate drains. Shader DMA sets
the same boolean: this binary does not distinguish it independently, and the
results do not claim that DMA is absent or that packet reasons are exclusive.
Removing only DMA fallback would still leave all these batches synchronous.

The ABI register/present markers delimit the real captured-submit interval;
classification uses those boundaries rather than subtracting a fixed number.
Per-capture JSON includes source/capture hashes, exact command, environment,
working directory, exit status, event lines, packet counts and output hashes.
The final color target is `0x56420000` in both complete command streams. For
2268 this intentionally follows the captured final render target, rather than
its separately logged VideoOut buffer address. PNGs show first present only;
subsequent presents are invalidation controls. The original guest build is not
identified; these are historical PC snapshots, not console screenshots of 09.

Both runs exited zero (13.54 s and 8.63 s); these are whole-bank elapsed times,
not frame times or FPS. Full logs and RGBA remain in
`/home/icasula/e3-t30-menu-20261125a/{1686,2268}`.

Reproduce with the frozen binary and existing ext4 captures:

```
/usr/bin/python3 /home/icasula/e3-t30-menu-submit/scripts/t30_classify_menu_submits.py --output /home/icasula/e3-t30-menu-NEW
```

For tomorrow, use the shortest repeatable main-menu screen represented by 1686
for correctness and baseline measurement. Neither available scene shows real
asynchronous work with this frozen policy, so neither is evidence for a GPU
overlap/FPS gain. 2268 adds navigation without improving asynchronous coverage.
An overlap comparison needs a real submitted batch without these dependencies,
or a separately reviewed policy change; the candidate remains frozen here.
