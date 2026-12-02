# Headless Vulkan capability probe (Codex P-C4)

Read-only queries of physical-device features, limits, formats, extensions, queue
families and memory heaps. No `VkDevice`, surface, window, swapchain or game data.

Windows build with the already installed LLVM/Vulkan SDK:

```powershell
./scripts/build-vulkan-probe.ps1 -VulkanSdk C:/VulkanSDK/1.4.363.0
./out/codex-vulkan/build/me1_vulkan_probe.exe
./out/codex-vulkan/build/me1_vulkan_probe.exe --validation
```

Both successful commands print JSON to stdout. Driver/validation messages go to
stderr. The validation mode requires the Khronos validation layer and debug-utils
extension already installed; it does not install them or change system settings.
Errors return nonzero and a JSON `error`/`vk_result` (invalid CLI options print usage).
The program retries incomplete enumerations, and emits null when an extension
feature could not be queried, rather than presenting it as supported or unsupported.

Generic desktop CMake build (needs a Vulkan SDK/loader):

```sh
cmake -S renderer/probe -B out/codex-vulkan/cmake
cmake --build out/codex-vulkan/cmake --config Release
```

Queries require Vulkan 1.1. The instance requests up to 1.3, even when the loader
supports a newer version. Extension features are queried only when the effective
API version or advertised extension permits them. Portability enumeration is
enabled when available. The implementation uses the
[official features query API](https://docs.vulkan.org/refpages/latest/refpages/source/vkGetPhysicalDeviceFeatures2.html)
and [timeline feature structure](https://docs.vulkan.org/refpages/latest/refpages/source/VkPhysicalDeviceTimelineSemaphoreFeatures.html).

Published Windows artifacts are in `out/codex-vulkan/`: `windows.json`,
`windows-validation.json`, stderr logs, `reference/` (independent SDK vulkaninfo
outputs) and `verification.json`. Validate a report against a Profiles JSON:

```sh
python renderer/probe/verify_report.py PROBE.json VULKANINFO.json --reference-text vulkaninfo.txt --out verification.json
```

The Windows build and physical-device queries have been tested. Other platforms,
OunceVK loader integration, console startup and Switch 2 hardware remain untested.
`console_validated` is deliberately false: capability queries alone do not prove
that a renderer works. Format bits do not replace testing exact image usages,
sizes, sample counts, synchronization or presentation; heap capacity is not free
memory or a console memory budget.
