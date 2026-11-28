#!/usr/bin/env python3
"""Prueba63: isolated SubmitExecution gate; no NRO/FTP.

Composition for E2 AFTER 64: retain exact62=412c7477 defaults (EOS Immediate,
PREALLOC64 off and all other options). Apply scripts/t63_submit_overlay.py's
transform AFTER t662_eos_overlay.transform to the generated Liverpool Switch
branch. Rebuild Liverpool, scheduler, master semaphore, backend, t8_oom_diag,
t8_diag_switches, lift_overlay and lift_session from one tree with depfiles.
No shared runtime_info/info/vk_pipeline_common ABI headers change.

Run: python3 tests/t63/run.py ; python3 tests/t63/switch_build.py <fresh-output-name>
Host/QEMU use production gate, Wait and tracker bodies with a mock Vulkan device;
FIOS uses the actual dispatcher and table with fixture file bytes. No physical
GPU/game claim. Source audit: python3 tests/t63/audit.py.

Physical procedure after E2 composition: keep EOS Immediate. Start Off, open
Avanzado (long ZL+ZR+Minus), select final row Espera .bik, left/right toggles.
Read req/active/effective in each SAMPLER in the existing profile log. During
movie handles: active=1 even Off; On must increase wait and returned on submitted
ticks, row_tick==wait_tick, row_wait=1, row_attempts>=1. DCB begin/end and
row_live/dcb_submit/dcb_wait establish submissions inside resumed DCB lifetimes.
The DCB id is the most recently started coroutine, NOT unique attribution if
DCBs overlap. A fixed 64-row ring bounds retained tick records; SAMPLER publishes
latest row plus lifetime totals. cached success is a logical Wait completion,
not a Vulkan wait call. attempts includes retries and cached success; timeout=2
and error<0 remain distinct; returned increases only after Wait returns.

Turn Off mid-movie: requested/effective=0, wait stops increasing while submits
continue. Turn On again: wait resumes. Close final movie handle: active/effective
must return 0 and wait stop even with On. A last movie NAME in fatal diagnostics
is NOT activity. Activate on first positive FHRead/FHPread .bik result, not open,
EOF, zero read, failed open or suffix of a different file. Multiple handles are
counted until last FHClose; handle reuse is checked. FIOS Terminate remains the
base62 no-op and does NOT close handles: if guest omits FHClose, eligibility
persists. This is existing open/read-handle scope, not decoder/playback scope.

Restore defaults: Off unless T537_BINK_FINISH_DEFAULT override was compiled in;
startup/backend reset and overlay reset restore that override, not hardcoded 0.
Counter totals survive resets. There are no extra waits, no wait timeout change,
no EOS/EOP changes and no changes to productive Finish calls/counters.
"""
print(__doc__)
