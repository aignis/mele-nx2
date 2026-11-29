# T961 delivery to E2

Base: importador 73 / 93f02fbd. Apply this commit onto that base. No runtime,
audio or CPU files change. Rebuild backend.cpp, cache_storage.cpp and
vk_pipeline_serialization.cpp together: the inline T791 observer header must be
shared by all three. Keep the existing T791 prepared library as archive base.

Run `python3 tests/t961/test.py` for state classification, formatting, observer
lifetime, guest-release source-order checks and real HUD-font raster bounds.
Run `python3 tests/t961/build.py` under WSL/ext4 for the three Switch objects and
archive; it reuses the exact preserved 73 recipes/toolchain and checks Windows
C: free space >=20 GiB before each compilation and after delivery. `T961_BASE`
can select the preserved t73/library directory; its sibling t791-prepare supplies
the prepared archive. Existing external include dependencies must remain available.

Delivery is out/t961/{libshadps4_videocore_sw2.a,delivery.json}; the receipt records
base/library/object/header hashes and verifies extracted archive members against
the freshly compiled objects. Do not link only the new backend against old T791
producer objects. Nothing writes or removes console cache files during these tests.

Swapchain construction precedes Rasterizer/WarmUp; its dependencies are only
Instance and Window. The local `next` callback directly uses Scheduler/Swapchain,
never the public ABI mutex. Startup copies use the existing HUD staging, transfer
barriers and acquire/present semaphores; Finish protects staging reuse. Intermediate
progress is limited to 10Hz without inventing counts; final emission always presents.
The callback is disconnected before publishing Context. A presentation failure or
missing final result prevents successful renderer initialization and guest release.
The completed image remains the last presented image until the first guest display;
startup staging is retired after that presentation. No timed delay is introduced.

Searching has no denominator/percentage. Preparing shows the observed done/total.
Complete requires all entries prepared without rejection/failure; otherwise the
screen reports partial, no entries or error from the actual counters/phase.
Profile rejection is an error even with 0/0 entries. Enumeration/uncaught preparation
exceptions are errors (partial if anything was prepared). Unknown variants retain
existing fallback, so complete does not promise coverage of the whole game.

Physical visibility, Switch WSI behavior and first-frame handoff still require the
next NRO test. Host tests are not proof of those physical outcomes. No QEMU or FTP
is used by this delivery.
