# Runtime OS-thread Horizon review package

Prepared only; no FTP and no Horizon result. Historical cfe8461/ce1c6ad/cc55cb6 and
PC evidence retained. Production runtime_thread, prologue, scheduler and TLS are
linked unchanged; only guest ASM bodies and telemetry are fixtures. Initialization
runs on UI main and guest on libnx threadCreate. The initialized binding is the
scheduler static g_main_cpu (source and linked symbol archived), not a reset copy.

Build ID: `runtime-thread-sd-25c6e1c4af423d15`. Evidence: `out/runtime-thread-sd-review-v3` at project root.
Delivery: `delivery/switch/ME1-RUNTIME-THREAD-{FIXED,QUOTA}-25c6e1c4af423d15.nro`.
Fixed SHA256: `efd7f800228ab733cd0043f8a1ca63b8d0fbfdfe0e1b724f517678b26dc01cdf`.
Quota SHA256: `44d61200d1fe02171e28a080fe3a63f1dd02c5d22f21840795b816d02ccd6782`.
Historical directed NRO remains SHA256
`1a91b093e7d9f1442c2b6dd988495dc90de0805b6e89d139f5d7d7c2c56839d2`.

Hosrun/QEMU: original 22 checks pass in fixed and quota modes; omitting solely the
activation fails 6/22. Quota mode sets the real scheduler quota to one before init
and replaces the worker's explicit yield with lift_quota_tick. Exactly one quota
yield returns through join and the production entry returns 0x1234. This covers
cooperative quota C entry/return, not arbitrary emitted indirect-dispatch register
preservation or OS preemption. Fixed mode retains the original explicit yield.
Unexpected HLE/external dispatch aborts; no fabricated HLE return is linked.

Reuses the directed SD bank's libnx default boot, mounted-SD check, numbered run
directories, independent report/failure files and complete marker after fclose.
Reports contain all 22 checks, distinct OS-thread IDs, fiber visit and entry result;
quota adds yields=1/returned=1. NRO/ELF checks and no-consoleInit pass for all three;
accessor static checks pass for both delivery ELFs. Eight report mutations are
rejected (missing check, failing check, wrong build, wrong run in both modes).
The executed omitted-activation negative is not in delivery.

Build (WSL, devkitpro environment):
```
source /opt/devkitpro/devkita64.sh
export DEVKITPRO=/opt/devkitpro
cd /mnt/v/masseffect/me1-sw2/out/wt-job-memory
python3 scripts/build_runtime_thread_sd.py --out ../NEW-runtime-thread-sd --hosrun /tmp/me1-hos-build/src/hosrun
```

After review and authorized console run, retrieve complete numbered directories
under `/me1-runtime-thread/runtime-thread-sd-25c6e1c4af423d15-NNNN`. Run:
```
python scripts/check_runtime_thread_sd_report.py DIRECTORY --build-id runtime-thread-sd-25c6e1c4af423d15
python scripts/check_runtime_thread_sd_report.py QUOTA_DIRECTORY --build-id runtime-thread-sd-25c6e1c4af423d15 --quota
```
Require exit zero and COMPLETE_RUNTIME_THREAD_REPORT_PASS for each; directory NNNN
must match complete.txt run. Incomplete/missing marker, concrete failing checks,
wrong identity, same OS thread, or nonzero result fails. Record console identity
and environment separately: PC reports are not Horizon evidence.

build-manifest.json identifies sources, cases, commands and no-transfer status;
sources/ snapshots, objects/, raw compile/link/map/hosrun files are retained.
results.json hashes build outputs; review-manifest.json seals later comparator
controls and accessor checks too. Failed first packaging attempt remains under
runtime-thread-sd-review (nested main macro collision, corrected in fixture).
No runtime/corpus promotion or candidate replacement.
