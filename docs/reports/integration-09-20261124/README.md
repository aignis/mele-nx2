# Candidate 09 ? 24 November 2026

Composition: fcc8c970 + 3cce968b, with registered profile source and fatal sinks before guest activation. The fixed affinity provider and session provider each occur once in all four runtime link object lists. Audio worker keeps 2C-0 binding and audio diagnostics. No GC or experimental native runtime was included.

`nro-build.json` is the real build identity and artifact hash; `build-command.sh` and `build.log` record the recipe. Shared copy: `V:\masseffect\me1-sw2\dist\09-ME1-videocore-2c0-profile-oom.nro`; verified after copy against the NRO SHA-256 in the manifest. Existing 07/08 were not touched. `link-audit.json` checks the map and unique key symbols. `check-nro.log` is PASS.

`library-manifest.json` identifies all 185 archive members against the accepted OOM/HUD/#5047 base and nine replaced members. The dependency scan `header-closure.json` checks 117 source-manifest TUs; it found six consumers of the modified inline dirty-scanner header. The initially missing page-manager and shader-HLE consumers were rebuilt with the E1 O2 flags before the final link. The backend and platform objects were also replaced. `scripts/e2_compose_09_library.py` records the recipe.

Host logs cover the profile integration and both fatal callbacks, audio, OOM and B5 teardown. Integration test uses stub snapshot providers and a simulated bridge stop; no actual Switch GPU or Horizon services are executed by these tests.

`isa-audit.json` reports no forbidden instructions including MRS TPIDR_EL0. `isa-comparison.json` checks that all 25 observed SME/SVE opcodes match 08 and that the SME guard is zero in a read-only segment. Five unwinder CNTD opcodes match 08; their reachability is not proven and they are not claimed to be SME-guarded.

QEMU CPU/runtime gate completed at IME in 622.747 s, 3095 flips, no UNMAPPED/BAD_FREE/STACK_CHK; details and command in `qemu-result.json`, build and 466-object corpus in `qemu-build.json`. The runner was launched as `python3 scripts/e2_t8b_gate_run.py /home/icasula/e2-09-qemu-gate-20261124 formal-run`; qemu PID was 144692 and has exited. Full log: `/home/icasula/e2-09-qemu-gate-20261124/formal-run/gate/0/qemu.log`. QEMU uses the VC mock and does not execute Switch renderer, NVK, Horizon SVCs or the Switch audio backend.

Not promoted to integration/me1 and not deployed via FTP. Independent review remains required before FTP.
