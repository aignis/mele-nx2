T101 seals the exact T100 candidate 11-ME1-09-six-core-t100.nro (52169a0f...).

The six-core profile and B6 port are source-byte-equivalent to E1's build.
E1 owns the only QEMU battery. Writers/ASC changes are deferred under #637.
The delivery manifest deliberately remains gated on E1's five passing seeds and
single review; the first seed reached IME but its original verdict is FAIL due
the final GDB capture timeout. Logs/verdicts were preserved, not reclassified.

capture_runtime.py recreates objects into E2-owned paths and requires exact hashes.
It records the link plan, but does not execute the expensive link. verify_inputs.py
validates provenance with an explicit nonfinal status and a 3 GiB memory limit.
finish_link.py waits for E1's batch release, uses the shared flock without running
QEMU, and closes the exact raw/postlinked ELF with --no-keep-memory and a 3 GiB cap.
Its output basename must match the candidate: --nx-module-name embeds it.
Every link and compiler input is pinned; all55 rebuilt objects matched exactly.

The ABI inventory now distinguishes 184 unchanged accepted 09 project members from
SDK exceptions. The renderer boundary is frozen against 5a78fcad (14 headers,
26 sources); lift_2c0.h is consumed only by rebuilt platform.cpp. New private-member,
header and consumer controls fail closed. All affected runtime consumers were
rebuilt; source identity, dependencies and actual layout flags were checked.
Inputs-only verification cannot satisfy the final gate, as the negative controls
show. binary_components.py proves actual ELF/map provider and ordering witnesses,
not new semantic or Horizon ordering guarantees. Eight map-ownership tests and
seven inheritance controls passed. The ISA audit retains the same 25 observations
as 09; the inherited unwinder cntd limitations remain unchanged.

Reproduction paths/commands/receipts and byte hashes are in evidence/. Large
receipts/catalogs are gzip-compressed losslessly; ELF/NRO binaries stay in their
recorded /home paths. No old NRO, integration state document or FTP target was
modified by these verification steps.
