# Switch 2 audio backend

`ME1_AUDIO=1` enables audout in `Makefile.runtime-lift`; it is disabled by default and is not built into the host/QEMU runtime. The device is opened lazily, starts with two silent 4096-byte buffers and uses a dedicated libnx thread. Failure to initialize the device leaves the existing nonblocking silent path available. A 16-grain ring carries 256 stereo frames per grain; output is consumed by the audio thread without acquiring runtime locks. A NULL output drains queued audio before returning. A 50 ms device wait bounds shutdown; underruns are filled with zeros and logged.

Supported guest PCM is S16 stereo and S16 8-channel at 48 kHz; the latter uses the GPL-2.0-or-later shadPS4 8-to-2 matrix with per-channel volume and clipping. Other guest formats remain silent. The current ME1 workload uses one 256-frame S16 8-channel port; concurrent producers serialize each ring write with a producer mutex; no mutex is held while yielding or waiting for space. Multiple sources are queued, not mixed. Hardware sound and latency remain to be validated with the audio probe and a later opt-in NRO.

Run `bash tests/e2_audio/run.sh` for host conversion, HLE, ring pacing, device/failure mocks and build-option tests. Run `bash tests/e2_audio/audit_switch.sh` to compile both option variants and audit four devkitA64 objects for forbidden instructions and TPIDR_EL0 reads.
