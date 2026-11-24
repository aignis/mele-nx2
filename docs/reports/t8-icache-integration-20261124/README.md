# 05 indirect dispatch cache integration

Base integration/me1 6c096415; cherry-picked accepted 6a53c210 (functional commit 764f161) with no conflicts. The full ext4 formal QEMU gate already reached IME in 598.311892 s / flip 3221, 0 errors and violations, on identical cooperative guest CPU base; not repeated.

The linked archive is the accepted 6f0e7a95 cache+drain O2 archive, supplied via whole-archive; audio=1, 1080p/GetExtent, Plus+Minus and default 4 MiB thread stack retained. `bare_dispatch_guest.o` defines `recomp_indirect_cache`, with LDP lookup and branches, and map identifies cache table; ELF and NRO hashes, previous artifacts, exact paths and sizes are in manifest.json. Recipe is build.sh. NRO/ELF load segments match byte for byte except NRO header.

Indirect cache contract PASS with optional stats OFF and ON; audio, stack and window/chord host tests PASS. check_nro PASS on final NRO and ELF, nm -u empty. Full 50,896,688-line LLVM audit reports zero MRS TPIDR_EL0 and zero instructions of established forbidden set; two SMSTOP hints are inherited from 03/04, at 0xa38b374 and 0xa38b488, behind immutable `__aarch64_have_sme` byte zero at 0xa89ef98. Existing patcher modified five guarded instructions without changing the SMSTOP hints.

No NRO or library included in Git. 01?04 unchanged. No FTP; two independent integration reviews and hardware test remain pending.
