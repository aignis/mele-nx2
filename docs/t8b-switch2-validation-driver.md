# Switch2 T8b six-function validation driver

New artifact, not a replacement for the accepted T8a standalone:
V:\masseffect\me1-sw2\out\wt-e3-t8-videocore\dist\me1-t8b-backend-replay.nro
17,526,840 bytes
SHA256478ee9489a347a4993b9f48ecda8d817887c9ebb697f74d2cfbdfcbf69d8d142

Linked release library, freshly recompiled from unchanged c5daa079 backend:
V:\masseffect\me1-sw2\out\wt-e3-t8-videocore\dist\libshadps4_videocore_sw2.a
259,785,228 bytes
SHA25620693095f1ebafa265c2b83dd8a79ad9a869e28f8a8d892e06dd4ee7c54e397e
Backend normalized source SHA256c9636c34f5a88e6e96099a27058acad7f0e42d7e2d7ae1d7712fc02e27538da5
matches c5daa079 exactly. backend.cpp,video_core and integration/me1 unchanged.
Archive content hash is identical to the previous c5 build despite fresh compilation.
No stubs or mock ABI implementations. Six real exported functions retained in ELF.
The static archive naturally imports316 SDK/runtime symbols; its project closure
is verified through the library bank and the actual NRO ELF, both nm -u EMPTY.
This does not claim nm -u of every individual archive member would be empty.

Build gates executed in WSL/ext4 under ~/ (compiler TMPDIR under driver root):
compile-driver PASS,link PASS,5 guarded libgcc SME/GCS instructions patched,
postpatch ELF nm -u EMPTY,check_nro.py RESULT PASS,all five forbidden instructions0:
axflag,xaflag,cntvct_el0,gcspr_el0,tpidr2_el0. No consoleInit symbol in the ELF.
NRO type/libounce platform2/PIE/RELR/NACP verified by check_nro.py.
SHA/size checked after copying from ext4 to dist and independently with Windows
Get-FileHash. Accepted me1-t8-videocore-replay.nro remains byte-identical:
eb31624024471fb87f42b947194be419326d8f20df44e51b241ba560948fbc0f.
This deliverable has NOT been launched on Switch; no FTP or game NRO built.

What the user will test after review/transfer:
- Launch the NEW driver. Default input sdmc:/me1/flip_1686.me1cap; no eboot needed.
  The SD capture was verified separately by E4 (#436),1,557,078,040 bytes,
  SHA2566062401fa89d769a09d56f332316de177ad32f2fe70891d933de286bc6636809.
  Driver checks the capture header/table/bounds,logs size; it does not rehash the
  entire SD file. Other argv[1] paths require the same documented fixture attributes.
- Driver owns one manually64KiB-aligned guest arena,__nx_heap_size=0,no explicit
  svcSetHeapSize. Parses the file and streams8MiB chunks into the arena without a
  second complete capture copy. Backend only borrows it; no duplicate guest arena.
- Calls real init(nwindowGetDefault,1920,1080,arena,size). Backend performs its
  InitSequence350 and complete GPU drain. Registers index0,target0x56420000,
  A8R8G8B8Srgb,tiled,1920x1080,pitch1920 from the verified T5 fixture metadata.
  No captured packet rewrite. Every full submit is sent through submit_gfx and
  drained before return; command views borrow the arena,which stays alive.
- First present displays the frozen planet/PRESS ANY BUTTON frame if rendering
  succeeds. This is a static replay, not a running game or advancing movie.
- Calls invalidate_memory on4 bytes of the consumed DCB,then presents the same
  image every250ms while polling HID every16ms. This driver proves calls/logging;
  observable dirty re-upload was already tested in PC COLOR_DRAIN.md,not re-proven
  by this no-write invalidation on Switch.
- Press + to leave,or wait30 seconds AFTER the first successful present. Applet
  closure also exits. All paths after successful init run actual shutdown before
  freeing the arena,including C++ exceptions. Main flushes/fsyncs/closes the driver
  log and calls _exit only AFTER shutdown/stack resource cleanup has completed.
- Timeout bounds the viewer loop,not synchronous GPU/SD calls. The six-symbol API
  has no cancellation primitive; a hung init/submit/present/shutdown cannot be
  safely interrupted by this timeout. BEGIN records are fsynced before each call
  to locate such a hang without inventing a successful return.

Files to recover:
sdmc:/me1/t8b-replay.log (append,write-through,fsync at phase boundaries)
sdmc:/me1/t8-upstream.log (existing backend file sink,flushed/fsynced by shutdown)
Primary log includes archive SHA,fixture/path/capture size,allocation/load progress,
BEGIN/END of init,register_buffers,each submit_gfx,each present,invalidate_memory,
shutdown; integer return codes or explicit return=void and per-call milliseconds
using CNTPCT_EL0/CNTFRQ_EL0. Final VIEWER_END gives reason plus/timeout/applet_closed,
then EXIT return code. Review backend T8B_ERROR lines as well: void ABI functions
cannot return an error code to the driver. Periodic presents are not a game FPS
benchmark; per-call timing excludes driver BEGIN/END log fsync overhead.

Readback limitation (logged explicitly): release archive exposes only six C ABI
functions and no VkImage/swapchain/readback handle. With backend.cpp frozen in
review,no supported way exists to obtain a GPU image/hash/PNG from this driver.
No private-object layout hack,no CPU guest target hash passed off as GPU output,
no new callback ABI and no fake PNG were added. Visual validation and real GPU
return/log evidence are therefore the console results to collect in this cut.

Reproduce with existing validated117-object build/support/glslang already present:
1. Check git diff c5daa079 -- renderer/switch_videocore/abi/backend.cpp is empty.
2. Preserve/version ~/e3-t8b-library-20261123 before invoking its existing packager.
   This campaign saved prior output in ~/e3-t8b-library-before-driver-20261123.
3. WSL commands:
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8b_build_library.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8b_inventory.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8b_export.py
python3 /mnt/v/masseffect/me1-sw2/out/wt-e3-t8-videocore/scripts/t8b_build_driver_nro.py
The final script refuses an existing ~/e3-t8b-driver-nro-20261123 output directory;
preserve/version it before a new build. It copies the exact dist archive back to
ext4 with SHA equality,compiles only driver,links release archive+SDK,patches libgcc,
packages,checks all gates,and exports the NEW filename. Backend checksum is pinned.
First driver compilation missed the parser's<iostream> prerequisite; corrected in
driver only. Failed output retained in ~/e3-t8b-driver-nro-compile-attempt1-20261123.

Exact command lines,flags,hashes and gate logs:
V:\masseffect\me1-sw2\out\e3-t8b-driver-nro-20261123\summary.json
Same directory: commands.json,compile-driver.log,link.log,undefined-final.log(empty),
patch-libgcc.log,check-nro.log,instruction-counts.json.
Full ELF/NACP/NRO and copied source inputs remain under ~/e3-t8b-driver-nro-20261123.
