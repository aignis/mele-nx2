# Persistent pipeline cache isolated from dirty-check

Parent commit: 32039a128a9b0987f84409efa81901c72e84bf2d. Accepted O2 archive input: 9bf40f05cabf0ba042785d38c14688000f1c505892921e511850ae9eeff8427f. The prior v4 prototype is preserved and pushed separately as 0007459eae4688a35b31db3b412db2d7f27ba528 on e3/t8b-pipeline-cache; it is not an ancestor of this delivery.

Changes enable directory pipeline keys/SPIR-V persistence and Vulkan pipeline cache persistence, drain the storage queue on shutdown, validate Vulkan header/device/UUID, and reject corrupt/truncated serialized entries. Switch uses sdmc:/me1/t8-cache. A recursive generated cache-mode helper found during separation was corrected; provenance verification includes a mode selection regression without the PC environment override.

No dirty-check sources, epoch hooks or tracker headers are included. Five cache-only objects were rebuilt: backend.cpp.o, platform.o, cache_storage.cpp.o, vk_pipeline_cache.cpp.o and vk_pipeline_serialization.cpp.o. Four change; platform.o is byte-identical. provenance.json records the hashes of every input/output member; buffer_cache and texture_cache remain byte-identical to accepted O2. B1/B2 are excluded rather than declared fixed.

Reproduce in WSL ext4: python3 scripts/t8b_build_pipeline_cache.py ~/NEW_UNUSED_DIRECTORY. This runs actual cache overlays for PC, a fresh three-boot cache test, full flip_2268/flip_1686 submit/readback/poison/invalidation replays, Switch object compilation, whole-archive link bank and full ARM instruction audit. It invokes scripts/t8b_verify_cache_provenance.py; the latter can also be run independently on the output directory. Requires the documented existing upstream/T8/O2 inputs under the home directory.

Final validation directory: ~/e3-t8b-pipeline-cache-o2-v2-20261124. The v1 attempt is preserved but superseded due to its recursive mode helper. No integration, NRO or hardware test is claimed. PC driver emits a 32-byte Vulkan cache blob: this establishes persistence/load and invalid-header handling, not a measurable Switch cache speedup.
