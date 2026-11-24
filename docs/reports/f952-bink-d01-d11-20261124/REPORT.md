# Export f952 d01?d11 and E3 metadata schema

Base `f027a0a0`, adapter schema and parser `31113d79`; exact adapter header SHA-256 is recorded in `batch-summary.json`. The original `C:\Users\halco\e2-f952-bink-20261124\d00` was not written. `d00-preserved.json` records matching hashes of its SPIR-V, metadata and manifest before and after this run.

The original d00 JSON has a correct 120-byte native payload and reflection, but does not parse with E3's schema: its `runtime_info.user_data_mask` is not the accepted `ud_mask`; buffer and flatbuf entries lack explicit `buffer_slot` and all entries lack `format`; flatbuf is described as `storage_buffer` with `guest_va: null`, and sampler has `guest_va: null`. E3's exact adapter independently rejects it first at missing `ud_mask`. The d00 package is unchanged as requested.

New d01?d11 metadata retains original fields and adds schema keys: `push_data.ud_mask`, `ud_regs_offset=16`, `buf_offsets_offset=80`, `runtime_info.code_addr`, `subgroup_size`, `workgroup_size`, all 16 `user_data` words, explicit unique `buffer_slot` for each buffer/flatbuf, canonical `format`, image `width`/`height`, and numeric zero for flatbuf/sampler `guest_va`. Flatbuf is typed explicitly. The 120-byte payload is verified against the PM4 user words and mask, and every buffer-slot byte against its captured alignment offset. Relative to d00 these are schema additions/corrections; resource counts, masks and formats vary by dispatch as below.

| Dispatch | Bindings | Slots | VGPR f952 | UD mask | Im?genes declaradas |
| --- | ---: | --- | ---: | --- | --- |
| d01 | 9 | 0,1,2,3,4,5,6 | 40 | 0x3000 | sampled 2D uint/Unknown RG8_UINT, storage 2D uint/Unknown RG8_UINT |
| d02 | 2 | 0,1 | 32 | 0x0000 | ninguna |
| d03 | 5 | 0,1,2,3 | 32 | 0x0000 | storage 2D uint/Unknown R8_UINT |
| d04 | 5 | 0,1,2,3 | 24 | 0x0000 | storage 2D uint/Unknown RG8_UINT |
| d05 | 6 | 0,1,2,3 | 16 | 0x0000 | sampled 2D uint/Unknown R8_UINT, storage 2D uint/Unknown R8_UINT |
| d06 | 6 | 0,1,2,3 | 20 | 0x0000 | sampled 2D uint/Unknown RG8_UINT, storage 2D uint/Unknown RG8_UINT |
| d07 | 6 | 0,1,2,3 | 16 | 0x0000 | sampled 2D uint/Unknown R8_UINT, storage 2D uint/Unknown R8_UINT |
| d08 | 6 | 0,1,2,3 | 20 | 0x0000 | sampled 2D uint/Unknown RG8_UINT, storage 2D uint/Unknown RG8_UINT |
| d09 | 10 | 0,1,2,3,4,5,6 | 28 | 0x3004 | sampled 2D uint/Unknown R8_UINT, storage 2D uint/Unknown R8_UINT |
| d10 | 9 | 0,1,2,3,4,5,6 | 40 | 0x3000 | sampled 2D uint/Unknown RG8_UINT, storage 2D uint/Unknown RG8_UINT |
| d11 | 2 | 0,1 | 32 | 0x0000 | ninguna |

All 11 SPIR-V modules pass `spirv-val --target-env vulkan1.3`. Reflection reports zero metadata-only and zero SPIR-V-only bindings, checks descriptor storage classes and image sampled/storage types, and independently cross-checks every module using E3's `parse_f952_metadata`, `inspect_spirv_module` and `verify_spirv_image_view` from `31113d79`. `batch-summary.json` records per-dispatch hashes, unique slots, VGPRs and full `OpTypeImage` operands; `independent-check.json` records separate val/payload/slot checks. Each `dispatches/dNN` contains its exact delivered metadata, manifest including all 64 f952 shader object hashes, and adapter log. No SPIR-V binary is committed.

Reproduction: `python3 scripts/f952_bink_batch.py` processes d01?d11 in order, revalidating already existing package directories without overwriting them and exporting absent ones; it requires the f952 build, capture, RTX profile evidence and SPIR-V tools specified by the earlier d00 report. `scripts/f952_bink_export.py --dispatch dNN --out NEW_DIRECTORY` can export a single dispatch. Both use `/home/icasula/e2-f952-d00-20261124` for scratch and require no GPU dispatch. Adapter catalog matching against live bank Vulkan resources was not performed here; it remains part of E3's replay. The `d00` package must not be replaced while E3 is reading it.
