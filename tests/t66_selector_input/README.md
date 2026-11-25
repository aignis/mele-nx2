# T66: input contract checked; selector capture blocked

Base: 4d323e05. Branch: e3/t66-shepard-input. No runtime or renderer files changed.

The real 09 lift_hle_io.c is compiled unchanged with overlay.c and the small
pad_sequence.c bank. A controlled HLE clock drives ME1_PAD_SCRIPT, through the
default mailbox sampler and actual me1_io_hle scePadRead/ReadState routes.
The observed samples are neutral, Down 0x40, release, neutral: exactly one Down
rising edge, one Down sample, zero confirmation samples. The 120-byte pad record,
connected flag, return values and following guard bytes are checked.
A negative adds Cross to Down; the same checker detects the confirmation and
mismatched sample and exits 42. Positive exits 0.

This is an input HLE contract test. It does not execute UE3, open the selector,
advance a model selection or generate a game PM4 frame. The synthetic sample
indices and controlled clock must never be presented as game frame correlation.
A real-time one-second hold could repeat in the game; this fixture does not
authorize using such a hold as proof of exactly one selection change.

## Exact scene-capture blocker

The located full lifted-guest host is the retained 09 QEMU gate, identified in
results/blocker.json by build manifest, exact ELF hash and symbols.
Its manifest names a working source revision rather than the frozen commit;
the four overlay hashes are compared explicitly against 4d323e05.
It embeds its asset root under /mnt/v/.../ME1, outside the /home/icasula paths
required by team decision #630. No runnable alternate asset/input bank under
/home/icasula was identified. No game was launched with those paths.

That bank was also compiled without JOBDUMP=1. Its ELF has me1_io_hle and
me1_pad_set_buttons but no jobdump_write/selected/pad_edge helpers. It cannot
emit the new selector .me1cap pair as built. This compile-time limitation can
be fixed in an isolated host build once the intended ext4 input/asset bank is
identified; it is not a video_core rendering defect.

tools/send_pad_input.py targets the bare QEMU gdb mailbox. The x86 Vulkan ABI
replay consumes previously captured PM4 and has no running game/scePad frontend.
It cannot generate the missing selection states by changing a replay option.
The prior T25 evidence is preserved: 2066 is CLASSIFIED transition; 2268 is
John name confirmation. Neither supplies the initial selector/female pair,
and the recorded run contains Options and Cross but no Down.

Required to proceed: the intended runnable cooperative-09 input bank and
assets under /home/icasula; a capture-enabled host with build/run/input/flip
correlation; a verified initial selector followed by one consumed Down and
release without confirmation. Then both captures can be replayed through the
09 Vulkan bank and compared draw/resource by draw/resource.

No male/female completeness result, first divergent draw/resource, new selector
PNG or renderer fix is claimed. This publishes the exact blocker, not a pass
for milestone #18.

## Reproduce the input-only check

From WSL, invoke:
python3 /home/icasula/e3-t66-shepard-input/tests/t66_selector_input/run.py /home/icasula/e3-t66-pad-NEW

Use a new output directory. The runner records commands, source/build hashes,
the positive log and the expected-failure negative. Published results came
from /home/icasula/e3-t66-pad-20261125a.
