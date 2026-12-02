# Replay log overlay

`replay.nro` keeps a separate 20-line ASCII ring while writing its normal log.
The producer appends under a small lock; presentation copies a snapshot under the
same lock and builds bitmap runs after releasing it. Long lines wrap at 80
columns; unsupported bytes become `?`. The Switch presentation uses a Vulkan
load pass after the blit, drawing an opaque black backdrop and white bitmap
runs with `vkCmdClearAttachments`. It does not call `consoleInit`.

Build with `make -f Makefile.replay all` in the Switch environment and run
`python scripts/check_nro.py dist/replay.nro`. The build validates and patches
five feature-guarded libgcc 15.2 SME/GCS sysreg instructions in a separate ELF
copy; it fails if the expected instructions, guards or disabled SME flag change.
The original linked ELF is retained for diagnostics.

On the host, `python tests/overlay/test_overlay.py` compiles the shared ring and
bitmap code, tests ring wrap, writes `out/overlay-test/overlay.ppm`, and compares
the image byte for byte with an independent bitmap rasterizer. Set `CC` to a C
compiler if `clang` is not on PATH. This verifies glyph geometry, not a Vulkan
driver or the console presentation path.
