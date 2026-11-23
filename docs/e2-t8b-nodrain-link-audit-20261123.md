# T8b no-drain Switch 2 link audit

Source: `9e7b0024`; accepted archive from E3 `13433aad`, SHA-256
`c1a5eb18d01b7c2f58b963b1a59083c9b2249d96e76b39b4addd2d84414b630e`.
The isolated build used `GFX=1 GFX_BACKEND=videocore HEAP=1 NORING=1`;
MEMTRACE resolved to 0, and its object and malloc wrapper are absent from the
link map. No C runtime source was changed or QEMU gate repeated.

Without `--gc-sections`, the linker retained unreachable sections in
`/opt/devkitpro/portlibs/switch2/lib/libouncevk.a(vulkan.o)` and failed: 58
undefined-reference diagnostics, 16 distinct names. The names are
`_mesa_double_to_float16_rtne_compiler_rs_extern`,
`_mesa_float_to_float16_rtne_compiler_rs_extern`,
`_mesa_half_to_float_compiler_rs_extern`, `nir_impl_last_block_compiler_rs_extern`,
`nir_shader_get_entrypoint_compiler_rs_extern`, `nir_start_block_compiler_rs_extern`,
`chown`, `chroot`, `fchown`, `getppid`, `getrandom`, `lchown`, `mkfifo`,
`pipe`, `pread` and `pwrite`. The JSON alongside this file records every
diagnostic and the exact 46 distinct referencing sections; each appears in
the successful GC link's discarded-input list. This does not establish that
the missing functions could safely be called by other configurations.

With `--gc-sections`, both linker maps contain the same ordered 130 input
contributions to `.init_array` (1040 bytes), and all 130 pointers in the
completed ELF target executable LOAD segments. The no-GC ELF cannot be
compared byte-for-byte because that link fails; addresses differ with layout.
`__ounce_platform` is absolute 2 and the NRO contains the platform-2 `OUN0`
marker. The dispatch table (`recomp_dispatch_rows`) has 75320 entries;
each guest address and resolved function pointer was compared against the
generated source and ELF symbols. These checks establish the listed retention
properties, not complete semantic equivalence of GC and non-GC links.

The NRO is 182411320 bytes, SHA-256
`b49d4a50cd8a94075757dff8f5a62ad632b8ce3ad1f5403f32eac5c3a0530acd`.
`check_nro.py` passed, all six `lift_vc_*` ABI symbols are strong, all 75320
guest functions are defined, and the executable-section scan found zero
`axflag`, `xaflag`, `cntvct_el0`, `gcspr_el0` or `tpidr2_el0` instructions.
No FTP or console execution was performed.

Reproduce from WSL with new output directories:

```
python3 scripts/e2_t8b_switch_verify.py /home/icasula/e2-t8b-nodrain-nogc-audit
python3 scripts/e2_t8b_switch_verify.py /home/icasula/e2-t8b-nodrain-link-audit --gc
python3 scripts/e2_t8b_link_audit.py /home/icasula/e2-t8b-nodrain-nogc-audit /home/icasula/e2-t8b-nodrain-link-audit /home/icasula/e2-t8b-nodrain-link-audit/link-audit.json
```

The first command is expected to fail at link. Complete build logs, maps,
command arguments and local NRO remain in those output directories; the two
JSON files in `docs/` preserve the audit and artifact results.
