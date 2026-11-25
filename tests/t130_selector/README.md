# T136 / T130: Shepard selector capture

Two full 1920x1080 PNGs are outside Git under `/home/icasula/e3-t130-bank/png/`: `shepard-male.png` and `shepard-female.png`. Windows paths and SHA256 values are in `results/captures.json`.

Visual review: John is highlighted orange in the first frame and Jane in the second. Both models are present, with head, torso, arms, weapon and legs extending to the bottom edge. Rendering is partial: most of the armor/body is black, with some face/hair detail and weapon lights. This does not establish a correctly shaded complete model on Switch.

The producer is the AArch64 lifted game in the isolated T100 host copy, with the six-core/native-owner flags of the 11 candidate, VC mock, JOBDUMP and diagnostic one-sample input hooks. The original T100 host had no JOBDUMP. The renderer is the separate native x86-64 Vulkan replay from 1d411641, using lavapipe and the captured original shaders. This is a graphical replay, not a live GPU-backed guest or an NRO screenshot. No production renderer/runtime change is made here.

The initial prequeued Cross was consumed during input initialization. A second Cross left Press Any Button; the main menu was visually verified at flip5962. A third Cross opened New Career. Snapshot6407 shows the default John selection. One Down sample (mask0x40, ack4/read681) follows; snapshot6497 shows Jane. No confirmation follows Down. File-control tests include a positive one-Down sequence and a deliberately failing Cross+Down sequence. See `results/pad-file-contract.json` and the bank logs.

JOBDUMP exceeded its 1024 raw range limit in this scene and returned without a file. `frozen_capture.py` therefore temporarily seizes/interrupts all Linux threads of this bank's own QEMU, copies the complete 3.5GiB guest arena plus validated pending PM4, then detaches without delivering guest signals. Both final captures had one pending span, with no retained-span fallback. The replay selects the last PM4 color target and uses registered VideoOut dimensions; GPU history and exact live presentation are not established.

Reproduce in WSL/ext4: run `prepare.py /home/icasula/NEW_BANK`; set T130_BANK to that directory, arrange the QEMU lock/release notice and unique debug port, then run `start.py`. Use `control.py pad MASK` for one-sample input and `frozen_capture.py` for a full snapshot. Run `render.py CAPTURE LABEL`; inspect present-0 only. `start.py` has a 120s no-progress watchdog and an overall hour budget. Touch BANK/stop to stop this instance and release its lock. GDB is used for initial continue and final stacks only: repeated interactive stops corrupt this qemu-user multithread remote session. Failed FIFO/PTY attempts and their logs remain outside Git under bank/attempt1 and attempt2.

The producer and renderer identities, capture hashes, selections, delivered inputs and explicit scope limits are in `results/captures.json`. Raw guest data, shaders, captures, binaries and PNGs are not committed.
