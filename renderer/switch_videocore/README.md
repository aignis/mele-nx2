# T8 standalone video_core replay (not packaged yet)

This adapter and host bridges are GPL-3.0-or-later. Renderer/shader compiler
input is shadPS4 f952ac205b8b31f52e47c37a15e0b22b9558f2aa, GPL-2.0-or-later,
https://github.com/shadps4-emu/shadPS4/tree/f952ac205b8b31f52e47c37a15e0b22b9558f2aa .
Generated modifications retain upstream code/copyright and conditional PC paths.

Expected future trial, ONLY after NRO packaging/check gates and review:
place flip_1686.me1cap at sdmc:/me1/flip_1686.me1cap, or provide a capture path
as argv[1]. If default1686 is absent,2268 is tried. No game CPU, no consoleInit,
no application svcSetHeapSize override. Libounce uses the loader-provided heap.
The frozen frame should remain visible until Plus; return uses drain/flush/_exit.
Logs sdmc:/me1/t8-videocore.log and t8-upstream.log; raw RGBA and its SHA-256/
nonblack report in t8-readback.rgba and t8-readback.txt. These are raw pixel
hashes, not PNG hashes. Capabilities/robustness2 are logged before loading data.
No Switch execution or image correctness is claimed by a compile result.

Generation/build (all outputs under ~/e3-t8-videocore-20261123):

```
python3 scripts/t8_prepare_overlay.py
python3 scripts/t8_build_objects.py --without-srt
python3 scripts/t8_build_glslang.py
python3 scripts/t8_build_support.py
python3 scripts/t8_build_adapter.py
python3 scripts/t8_symbol_inventory.py
```

SRT design/integration/parity are still pending. Do not use --with-srt until
its implementation replaces the known ARM aborts. After integration, rebuild
ALL affected objects with --with-srt, rebuild adapter/support and run
scripts/t8_link_nro.py. The linker gate rejects missing/stale renderer objects.
No NRO exists from this checkpoint; no FTP or Pending upload candidate.
