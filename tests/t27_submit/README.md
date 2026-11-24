# T27: bounded GPU completion overlap over candidate 09

Base: `4d323e05`. No guest scheduler, worker count or affinity changes.

`T27_ASYNC_SUBMIT=1` enables the variant before first backend initialization;
`0` (and an unset variable) selects synchronous completion. E2 must set the
variable before `lift_vc_init` when composing the asynchronous NRO.

Liverpool retains its existing command queue and processing thread. The ABI
owns every PM4 pair and waits for CP consumption before releasing its copies.
This also captures descriptors, shaders, indirect inputs and resource uploads
while the cooperative guest is stopped. Only GPU execution overlaps the guest;
this change does **not** claim concurrent CP/guest execution.

The scheduler already retains staging/device resources and deferred deletions
by timeline tick. Two outstanding GPU submission tickets are allowed; admission
waits for the oldest tick rather than dropping a submit. All pairs retain order.
Present and shutdown still drain. A failed drain retains the existing fatal
shutdown policy rather than destroying live resources.

DMA fault callbacks can discover buffers and read guest memory after GPU
completion. DMA shader batches therefore retain synchronous completion and
retire their normal callbacks before returning. EOP/EOS, ReleaseMem, EventWrite
and WriteData also require a full drain before the cooperative guest resumes,
so labels cannot advertise completion ahead of preceding GPU work. Buffer and
texture downloads write guest memory synchronously in **both** comparison modes.
After retiring fault callbacks, a second finish drains uploads they recorded.
This keeps all guest-writing priority callbacks out of the asynchronous window.

Build and run in WSL ext4 using the shadPS4 CI clang-19/libc++ installation:

```
python3 scripts/t27_build_test.py /home/icasula/e3-t27-submit-NEW
python3 scripts/t27_build_switch.py /home/icasula/e3-t27-submit-NEW
```

The first command generates the real overlay, links the production ABI against
video_core and uses lavapipe/Xvfb. Test-only code is appended to a private
backend copy; it is absent from the Switch archive. The tests use a Vulkan
timeline gate to keep work outstanding, rewrite guest backing, prove return
before GPU completion, fill the two-ticket window and verify third-submit
backpressure. A real BufferCache upload and GPU readback must preserve exactly
64 bytes in every mode. Ordered callbacks must execute once; actual WriteData
and EOP packets must publish `4433221188776655` only after submit's drain. Close
is exercised with a queued submission and an independently released GPU gate.

The captured menu frame 1686 is replayed synchronously, asynchronously, with
resource rewriting in each mode and with an additional synchronous repeat.
The overlap witness is ABI-producer progress against a held GPU gate; the PC
bank does not execute lifted game code. All RGBA bytes are compared and
differences are reported individually. This
archive's established PC raster tolerance is 40 pixels and one channel unit
(see `scripts/t8b_build_drain.py`); it is not a bit-exact render oracle. The
64-byte transfer and label tests are exact. No FPS gain or console parity is
inferred from these tests. In particular, a captured batch containing a fence
or DMA falls back to synchronous operation, so this variant can have no gain
for that batch. CP overlap would additionally require resource snapshots or a
complete guest write barrier; command copying alone is insufficient.

The Switch builder starts from the exact 09 archive SHA-256
`95376f42a46b9068630e18a283ae27152323340c1fad4d965f6c097431ac6168`,
replaces only seven affected consumers, verifies unchanged members and runs the
TLS audit. It retains the 09 OOM, HUD and B5 objects outside this delta.
E2 owns final runtime composition, NRO/ELF checks and console validation.

Recorded outputs and hashes are in `results/`; full binaries, RGBA buffers,
commands and build logs remain under the recorded WSL run directory.

The recorded run rewrote 470,962,800 guest bytes. Rewritten sync/async images
were bit exact. Stable mode differed by 11 pixels at delta 1, exactly the
variation observed on the synchronous repeat. The real captured submit used
synchronous fallback; overlap was demonstrated by the controlled resource bank.
