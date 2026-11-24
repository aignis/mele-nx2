# UniqueBuffer real move regression: baseline failure

The test compiles the real f952 `video_core/buffer_cache/buffer.cpp` and includes its real `buffer.h`, using the existing f952 CMake compile database. It links only needed sections and substitutes the VMA destroy boundary with a counting fake; no GPU or exclusive GPU reservation. Real inline move operations, constructor and destructor execute. The fake handle/device/allocator identities test ownership and destruction but do not test Vulkan memory contents, Buffer/SlotVector, live GPU safety or ASan.

Baseline source SHA-256 `ffefc98b0a543fa88d28b87cfd8fb1867ca8d2b9ff5a8365a213276a5b0c0aa2`; header SHA-256 `056a9848da7b6837eea1612958a0c95b4d89937e6b9ebdff41adfffae07d003b`. Both checked before and after compilation; no source was modified.

Reproduce with `python3 scripts/t8b_unique_buffer_move_test.py --compile-commands /home/icasula/e3-t5-f952-20261123/build/compile_commands.json --out /home/icasula/e2-unique-buffer-test-20261124 --expect-broken`. Known baseline: move construction FAIL (device/BDA/source state), occupied move assignment FAIL (old buffer is never destroyed and state not transferred), self-move PASS; source buffers each destroyed once and former destination zero times. Fake destructor validates allocator/allocation/handle identities. Runner returns zero only if this expected broken signature is reproduced.

For a corrected candidate supply its compile database and omit `--expect-broken`: the executable exits 1 until all contracts pass; no baseline hash is imposed in that mode. It remains necessary to add real Vulkan/ASan, data-content and Buffer/SlotVector coverage before claiming full GC acceptance.
