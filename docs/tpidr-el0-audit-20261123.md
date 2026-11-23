# Hardware TLS read audit

The text of `ME1-integration-videocore.nro`, SHA-256
`042c73fdb68cdaa97cd127d5df67c52380bfdc91eafd00583ef5161e398d7837`,
contains two `mrs ..., tpidr_el0` instructions:

- `0x9cae1bc`: `glslang::SetThreadPoolAllocator`, `mrs x1`,
  `.text._ZN7glslang22SetThreadPoolAllocatorEPNS_14TPoolAllocatorE`.
- `0x9cae380`: `glslang::GetThreadPoolAllocator`, `mrs x3`,
  `.text._ZN7glslang22GetThreadPoolAllocatorEv`.

Both are from `PoolAlloc.o` in `libshadps4_videocore_sw2.a`, an external
glslang component, not project, crt0, libnx or libounce code. The text of
`ME1-integration-ceiling.nro`, SHA-256
`b9118d54e632a60cc05e87201929f3f4636f4eadabd02c92ee1c2e0c088d3194`,
contains zero such instructions. Neither examined NRO has a legitimate crt0,
libnx or libounce read to exempt. The NRO text bytes after the container
header were checked against each patched ELF's executable LOAD; targeted
objdump output and exact map provenance are in the adjacent JSON files.
The full aligned text scan is conservative when text embeds data.

`check_nro.py` now rejects every MRS TPIDR_EL0 encoding, for all 32 target
registers, with no exceptions; existing MSR behavior and TPIDRRO_EL0 remain
unchanged. On the actual files the new checker rejects the old videocore NRO
at the two addresses above and passes CEILING. The test suite passed 18 tests
(three unavailable real-artifact tests skipped); an end-to-end synthetic NRO
also verifies rejection.

Reproduce the two audits with `scripts/audit_tpidr_el0.py` and the NRO, patched
ELF and map paths recorded in each JSON. Run `python scripts/test_check_nro.py`
and `python scripts/check_nro.py <nro>`. No QEMU, rebuild or FTP was used.
For the future relink, `scripts/e2_t8b_switch_verify.py` accepts `--library`
and `--library-sha`; the archive is hash-checked before use and the resulting
NRO is checked by the updated `check_nro.py`.
