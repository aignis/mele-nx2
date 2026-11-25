# ME1 offline shader inventory

This is a metadata-only report. Game assets and shader bytecode stay in their
existing local directories; the checked-in tool does not copy or redistribute
them.

Run from WSL:

```sh
python3 tools/shader_inventory.py \
  /home/icasula/e1-shader-prep-local/replay-inventory.json \
  --csv /home/icasula/e1-shader-prep-local/replay-candidates.csv \
  --json /home/icasula/e1-shader-prep-local/replay-summary.json
```

The inventory separates shader programs by the strongest available evidence:
observed in replay references, present in capture memory, or disk-only. The
last category is the useful offline extraction target: it is present in the
two local Orbis shader caches but has no replay reference. The current input
contains 55,076 unique programs: 100 replay-referenced, 54,976 unreferenced,
and four disk-only entries (three PS and one VS). The four candidates are
identified by index, stage, length, source offset, and SHA-256 in the CSV;
the bytecode itself is deliberately not copied.

Batch recipe:

1. Run `tools/shader_inventory.py` to generate the candidate CSV and summary.
2. Feed each candidate's original `file_id` and `code_offset` to the existing
   local `tools/gcn_scan.py`/shader-prep extractor, preserving its source SHA.
3. Translate each extracted blob with the existing local GCN→SPIR-V batch
   compiler; record compiler exit status and output SHA in a local result file.
4. Validate each SPIR-V output with `spirv-val --target-env vulkan1.3` and
   mark it validated only after that command succeeds.

This distinction is intentional: offline translation proves decoding and
SPIR-V validity, not runtime interpolation/fetch state or on-screen output.
