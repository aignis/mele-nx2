# Inventario E1 — 24 noviembre 2026

Captura UTC: 2026-11-24T09:13:05.815151+00:00

Inventario de conservación, no autorización de retirada. No se ha borrado nada, creado worktrees/ramas, ejecutado QEMU ni reservado recursos. Las rutas con prefijo E1 identifican la línea de trabajo heredada; no prueban que todo fichero interno sea exclusivo de E1. No se ha comprobado equivalencia por cherry-pick/squash ni respaldo bundle: ninguna ruta queda declarada eliminable. El estado oficial corresponde a `docs/estado-actual.md` (#544); no estaba presente en la raíz compartida al comenzar esta captura. Este archivo es una instantánea de inventario, no otro estado oficial.

## Trabajo activo y niveles

- `/home/icasula/e1-native-compose`: composición nativa experimental separada de cooperativa; revisión aceptada y puerta QEMU a IME superada (#534/#538); sin promoción ni validación de esta composición en consola.
- `/home/icasula/e1-native-wake`: wake-opt implementado, pruebas del componente superadas y revisión aceptada para continuar; puerta de 1200 s sin IME. Comparación A/B incompleta, no promoción.
- `/home/icasula/e1-wake-ab-20261124`: prueba de rendimiento pausada para dar prioridad al candidato 08 de E2. No se reclama QEMU/GPU/FTP.
- Las rutas históricas siguientes son evidencias o fuentes que deben conservarse hasta verificar respaldo y dependencias. Que no tengan proceso no demuestra que sean prescindibles.

## A/B pausado: estado y reanudación

B = wake-opt con dominios fragmentados y `LIFT_NO_YIELD_BEFORE_SLEEP`; A = wake-opt con cesión. Ambos usan `LIFT_WAIT_COUNTERS` y entrada periódica estándar. B PID 50452 fue abortado por orden del Orquestador; `B/abort-state.json` conserva cmdline y /proc/status/stat (no es un checkpoint de memoria). No se puede continuar ese proceso desde el punto interrumpido. `AB-PAUSED.txt` fija la pausa. El driver original quedó sin padre, por lo que no lanzó A automáticamente.

Se conservan `A/` y `B/`: fuentes, ELFs, build.sh/build.log, harness.diff, así como `B/run-gate/qemu.log`, `B/run-gate/command.json`, `B/run-gate.stdout` y `B/gate-driver.log`. No hay evidencia de un par completo de este experimento. El smoke de 70 s y puertas anteriores no cuentan como el par solicitado.

Reanudar solo cuando E2 libere QEMU y se registre reserva con propietario/inicio/límite/PID/log/siguiente usuario. Primero inspeccionar los resultados de ambos lados y reutilizar cualquier corrida completa válida; nunca ejecutar ab_run.sh a ciegas porque recorre B y A y reutiliza las salidas. B actual es parcial: para completar su puerta hay que repetirla desde arranque conservando estos logs en su sitio y usando una salida nueva, y después ejecutar únicamente los lados que falten. No reconstruir los ELFs si siguen íntegros.

Receta: runner `/home/icasula/e1-native-compose/scripts/e1_native_owner_run.py`, `--binary /home/icasula/e1-wake-ab-20261124/{A,B}/build/lift-host`, `--image /home/icasula/e1-step3b-sema-diag/game-gate/guest_image.bin`, salida nueva, `--seconds 1200 --stall-seconds 120 --watchdog-seconds 1210 --no-owner-probe --audio-backpressure 1`. Dependencias de compilación: gate2/build.sh y build-command.json, scripts `.relevo/tmp-e1/ab_build.sh`, `bench_periodic.py`, `wcnt_patch.py`, `wcnt_an.py`, `ab_run.sh`. Imagen común y corpus 466 deben conservarse; gate2/build y las capturas de ELF son necesarios para simbolizar muestras antiguas.

## Estado real de las salidas A/B

```text
/home/icasula/e1-wake-ab-20261124/B/run-gate.stdout
/home/icasula/e1-wake-ab-20261124/B/gate-driver.log
/home/icasula/e1-wake-ab-20261124/B/run-gate/qemu.log
/home/icasula/e1-wake-ab-20261124/B/run-gate/command.json
/home/icasula/e1-wake-ab-20261124/B/build.sh
/home/icasula/e1-wake-ab-20261124/B/abort-state.json
/home/icasula/e1-wake-ab-20261124/B/harness.diff
/home/icasula/e1-wake-ab-20261124/B/build.log
/home/icasula/e1-wake-ab-20261124/B/lift_hle_io.c.orig
/home/icasula/e1-wake-ab-20261124/smoke.stdout
/home/icasula/e1-wake-ab-20261124/A/build.sh
/home/icasula/e1-wake-ab-20261124/A/harness.diff
/home/icasula/e1-wake-ab-20261124/A/build.log
/home/icasula/e1-wake-ab-20261124/A/lift_hle_io.c.orig
/home/icasula/e1-wake-ab-20261124/smoke/results.json
/home/icasula/e1-wake-ab-20261124/smoke/qemu.log
/home/icasula/e1-wake-ab-20261124/smoke/command.json
/home/icasula/e1-wake-ab-20261124/smoke/wait-graph.log
/home/icasula/e1-wake-ab-20261124/AB-PAUSED.txt
```

## Directorios WSL E1 y dependencias locales

Cada entrada incluye rutas hijas directas para localizar fuentes, recetas, logs, corpus y binarios. Los directorios de evidencia dependen de sus fuentes/ELFs homónimos y de los informes publicados en docs/reports; conservar ambos. Los gates dependen de la imagen común de step3b-sema-diag. Las integraciones históricas pertenecen a evidencia de revisión, no autorizan tocar integration/me1 de E2.

### /home/icasula/e1-audio-integration

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `out/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-audio-integration

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 7caaa2fe Record numbered opt-in audio NRO tests fallback and pending hardware validation
branch: e1/t8-audio-integration
status:

stashes:

```

### /home/icasula/e1-audio-integration-evidence

Contenido directo: `backup02.json`, `build-command.json`, `build-exit.json`, `build.log`, `check-final-path.log`, `check-nro.log`, `default-opt-in.json`, `io-aarch64-compile.log`, `io-aarch64.log`, `io-host-compile.log`, `io-host.log`, `io-off-aarch64`, `io-off-host`, `io-results.json`, `library/`, `push-verified.json`, `push.log`, `result.json`, `test-0.log`, `test-1.log`, `test-2.log`, `test-3.log`, `test-results.json`

### /home/icasula/e1-cache-integration

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `out/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-cache-integration

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 6c096415 Integrate accepted drain and persistent cache library as numbered 04 NRO
branch: e1/t8-cache-integration
status:

stashes:

```

### /home/icasula/e1-cache-integration-evidence

Contenido directo: `build-command.json`, `build-exit.json`, `build.log`, `check-nro.log`, `e2_audio.log`, `e2_pthread_stack.log`, `e2_window_chord.log`, `elf-sysregs.json`, `isa-audit.json`, `preserved.json`, `symbols-CacheStorage.txt`, `symbols-PipelineCache.txt`, `symbols-Rename.txt`, `symbols-Serialize.txt`, `symbols-audoutInitialize.txt`, `symbols-fsdev_mkdir.txt`, `symbols-lift_audio_drain.txt`, `symbols-lift_audio_open.txt`, `symbols-lift_audio_submit.txt`, `symbols-lift_vc.txt`, `symbols-mkdir.txt`, `symbols-nwindowSetCrop.txt`, `symbols-nwindowSetDimensions.txt`, `symbols-rename.txt`, `symbols-wrap_pthread_create.txt`, `symbols.txt`, `tests.json`, `undefined.txt`

### /home/icasula/e1-console-crash

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-console-crash

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 3fd3ce25 Console crash 24-nov 08:10: VMA ErrorOutOfDeviceMemory assert in shadPS4 buffer.cpp:89 (06 NRO)
branch: e1/console-crash-20261124
status:

stashes:

```

### /home/icasula/e1-dirty-integration

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `out/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-dirty-integration

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 1227c8e7 Integrate accepted dirty scanner as numbered 06 NRO
branch: e1/t8-dirty-integration
status:

stashes:

```

### /home/icasula/e1-dirty-integration-evidence

Contenido directo: `.log`, `before-sha256.txt`, `bink-four-frames/`, `bink-four-frames.log`, `build.log`, `build.sh`, `cache-negative-fixtures/`, `cache-negative.log`, `cache-negativeiw0xn9qy/`, `check-nro.log`, `close.py`, `dirty-regressions/`, `dirty-regressions.log`, `e2_audio.log`, `e2_pthread_stack.log`, `e2_window_chord.log`, `graphics-tests.json`, `indirect-contract.log`, `isa-audit.json`, `profile-negative-fixtures/`, `profile-negative.log`, `profile-negative50npstvy/`, `run-graphics.py`, `selected-source-delta.patch`, `serdes-negative.log`, `undefined.txt`

### /home/icasula/e1-indirect-review-20261124

Contenido directo: `cache-contract.log`, `cache-switch-stats.dis`, `cache-switch-stats.o`, `cache-switch.dis`, `cache-switch.o`, `checks.json`, `push-verified.json`, `src/`

### /home/icasula/e1-native-1core-gate-20261124

Contenido directo: `build/`, `build-command.json`, `build.log`, `build.sh`, `gate-driver.log`, `run-gate/`, `run-gate.stdout`

### /home/icasula/e1-native-1core-gate2-20261124

Contenido directo: `build/`, `build-command.json`, `build.log`, `build.sh`, `gate-driver.log`, `harness.diff`, `lift_hle_io.c.orig`, `run-gate/`, `run-gate.stdout`, `src/`

### /home/icasula/e1-native-compose

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-native-compose

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: ac24d72a CPU perf analysis: native 1-core vs cooperative from captured gate logs
branch: e1/t8-native-1core-compose
status:

stashes:

```

### /home/icasula/e1-native-compose-evidence

Contenido directo: `build-host/`, `build-host.log`, `build-host.sh`, `build-host2/`, `build-host2.log`, `build-host2.sh`, `e2_audio.log`, `e2_audio2.log`, `e2_audio3.log`, `hle_reentry.log`, `indirect_cache.log`, `indirect_run.py.log`, `indirect_run_memory.py.log`, `indirect_run_shim.py.log`, `lift_sync.log`, `lift_sync_sw.log`, `native_1core_config.log`, `native_guest.log`, `native_guest_join.log`, `native_guest_join_neg.log`, `native_sema.log`, `native_sema_audit.log`, `native_waits.log`, `o-devkita64-audit/`, `o-devkita64-audit2/`, `o-indirect-run.py/`, `o-indirect-run_memory.py/`, `o-indirect-run_shim.py/`, `o-lift_sync/`, `o-lift_sync_sw/`, `o-native_guest/`, `o-native_guest-join/`, `o-native_guest-join-neg/`, `o-native_sema/`, `o-native_waits/`, `o-reentry/`, `o-sema_audit/`, `o-service_locks/`, `o-service_locks_sw/`, `o-spin_yield/`, `o-vc-run/`, `o-vc-run2/`, `o-vc-run3/`, `o-vc-run_requirements/`, `o2-devkita64-audit/`, `o2-lift_sync/`, `o2-native_sema/`, `o2-native_waits/`, `o2-sema_audit/`, `o2-service_locks/`, `r2_audit.log`, `r2_cache.log`, `r2_lift_sync.log`, `r2_native_sema.log`, `r2_native_waits.log`, `r2_sema_audit.log`, `r2_service_locks.log`, `service_locks.log`, `service_locks_sw.log`, `spin_yield.log`, `tests_hle_reentry_run.py.log`, `tests_lift_sync_run.py.log`, `tests_native_guest_run.py.log`, `tests_native_guest_run_sema.py.log`, `tests_native_waits_run.py.log`, `tests_service_locks_run.py.log`, `tests_spin_yield_run_contract.py.log`, `vc_requirements.log`, `vc_run.log`, `vc_run_nofast.log`, `vc_run_nofast.sh`, `vc_run_requirements.log`, `vc_run_sync.log`, `vc_test_link_flags.log`

### /home/icasula/e1-native-wake

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-native-wake

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 26ba793f Record A/B pause and release QEMU for candidate 08
branch: e1/t8-native-wake-opt
status:

stashes:

```

### /home/icasula/e1-native-wake-evidence

Contenido directo: `audio.log`, `audio_isa.log`, `build-host/`, `build-host.log`, `build-host.sh`, `cache.log`, `devkit_audit.log`, `hle_reentry.log`, `lift_sync.log`, `lift_sync_sw.log`, `native_guest.log`, `native_waits.log`, `o-devkit-audit/`, `o-lift_sync/`, `o-lift_sync_sw/`, `o-native_guest/`, `o-native_waits/`, `o-reentry/`, `o-sema_audit/`, `o-service_locks/`, `o-service_locks_sw/`, `o-spin_yield/`, `sema-new.log`, `sema-new2/`, `sema-new2.log`, `sema-old/`, `sema-old.log`, `sema-tsan/`, `sema-tsan.log`, `sema_audit.log`, `service_locks.log`, `service_locks_sw.log`, `spin_yield.log`

### /home/icasula/e1-native-wake-gate-20261124

Contenido directo: `build/`, `build.log`, `build.sh`, `gate-driver.log`, `harness.diff`, `lift_hle_io.c.orig`, `perf-profile.json`, `run-gate/`, `run-gate.stdout`, `src/`

### /home/icasula/e1-o2-integration

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `out/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-o2-integration

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: b8b38b4c Record numbered O2 NRO with pinned reviewed library and closure evidence
branch: e1/t8-o2-integration
status:

stashes:

```

### /home/icasula/e1-o2-integration-evidence

Contenido directo: `build-command.json`, `build-exit.json`, `build.log`, `check-final-path.log`, `check-nro.log`, `fetch-o2.log`, `legacy-compile.log`, `legacy-run.log`, `library/`, `library-preflight.json`, `push-verified.json`, `push.log`, `requirements/`, `result.json`, `test-0.log`, `test-1.log`, `test-2.log`, `test-3.log`, `test-results.json`, `videoout-legacy`

### /home/icasula/e1-review-o2-dirty-20261124

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-review-o2-dirty-20261124

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 46304692 Review scanner dirty-check design against B1 B2 and upstream Disabled semantics
branch: e1/review-o2-dirty-20261124
status:

stashes:

```

### /home/icasula/e1-review2-81575e60

Contenido directo: `runtime/`, `scripts/`, `tests/`

### /home/icasula/e1-sema-priority-evidence

Contenido directo: `hle-reentry/`, `hle_reentry-final-runner.log`, `lift-sync/`, `lift-sync-v2/`, `lift_sync-extra-runner.log`, `lift_sync-final-runner.log`, `native-guest/`, `native-waits/`, `native_guest-extra-runner.log`, `native_guest-runner.log`, `native_waits-runner.log`, `regressions-extra.json`, `regressions-final.json`, `regressions.json`, `sema-fixed/`, `sema-fixed-v2/`, `service-locks/`, `service-locks-v2/`, `service_locks-final-runner.log`, `service_locks-runner.log`, `switch-audit/`, `tsan-base/`, `tsan-fixed/`, `tsan-fixed-v2/`, `tsan-smoke`, `tsan-smoke.c`, `tsan-smoke.log`

### /home/icasula/e1-spin-fastpath

Contenido directo: `ab/`, `contract-build-check/`, `contract-final/`, `contract-v1/`, `contract-v2/`, `delivery-push-verified.json`, `integration-gate/`, `src/`, `switch-object/`

## Git /home/icasula/e1-spin-fastpath/src

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: cc08692b Validate spin fast and slow state contracts and record paired ext4 benchmark
branch: e1/t1-spin-yield-fastpath
status:

stashes:

```

### /home/icasula/e1-stack-trampoline

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-stack-trampoline

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 598bd3a6 Preserve active-context binding semantics through nested HLE returns
branch: e1/t8-step1-stack-trampoline
status:

stashes:

```

### /home/icasula/e1-stack-trampoline-evidence

Contenido directo: `api-short-0.log`, `api-short-1.log`, `api-short-2.log`, `bare-consumer-syntax.log`, `build-v1/`, `build-v2/`, `fast-contract/`, `fast-contract-v2/`, `final-detection.log`, `final-fast/`, `final-gate/`, `final-gate-driver.log`, `final-link-manifest.json`, `final-setup.log`, `final-short-0.log`, `final-short-1.log`, `final-short-2.log`, `final-short-results.json`, `final-spin/`, `final-t4/`, `libm-test`, `production-gate/`, `production-gate-driver.log`, `production-setup.log`, `reentry-rebind-before/`, `reentry-rebind-before.log`, `reentry-v1/`, `reentry-v2/`, `reentry-v3/`, `reentry-v4/`, `reentry-v5/`, `setup-v1.log`, `setup-v2.log`, `short-0.log`, `short-1.log`, `short-results.json`, `spin-contract/`, `switch-objects/`, `write_final_report.py`

### /home/icasula/e1-step2-integration

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-step2-integration

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 5f5dfbf0 Record passing step2 locks and synchronous videocore integration gate
branch: e1/t8-step2-on-integration
status:

stashes:

```

### /home/icasula/e1-step2-integration-evidence

Contenido directo: `game-gate/`, `game-gate-corpus.map`, `gate-command.json`, `gate-driver-result.json`, `gate-driver.log`, `gate-driver.py`, `locks-v1/`, `locks-v2/`, `locks-v3/`, `protected-files.json`, `push-verified.json`, `rebuild-command.json`, `rebuild.log`, `reentry/`, `report.py`, `sdk-results.json`, `sdk-run-0.log`, `sdk-run-1.log`, `sdk-run.py`, `sdk-services/`, `sdk-subsystems/`, `services/`, `setup.log`, `spin/`, `sync-prototype-check.log`, `unit-0.log`, `unit-1.log`, `unit-2.log`, `unit-3.log`, `unit-results.json`, `unit-run.py`, `vc-requirements/`

### /home/icasula/e1-step2a-evidence

Contenido directo: `compat-0.log`, `compat-1.log`, `compat-results.json`, `contracts-final/`, `contracts-top-fix/`, `contracts-v1/`, `contracts-v2/`, `corrected-game-driver.log`, `cpp-linkage-control/`, `fast-libc-final/`, `final-host-token-proof.json`, `game-driver.log`, `game-gate/`, `game-setup.log`, `heap-before-top-fix.c`, `heap-top-fix-build.log`, `one-object-top-fix-proof.json`, `push-verified.json`, `switch-final-c-cpp/`, `switch-objects-final/`, `switch-objects-top-fix/`, `switch-objects-v1/`, `t4-final/`

### /home/icasula/e1-step2a-locks

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-step2a-locks

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 5f72c605 Record ordered-lock contracts and successful ME1 QEMU gate
branch: e1/t8-step2a-subsystem-locks
status:

stashes:

```

### /home/icasula/e1-step2b-evidence

Contenido directo: `build-v1/`, `compat-0.log`, `compat-1.log`, `compat-results.json`, `contracts-final/`, `contracts-v1/`, `contracts-v2/`, `contracts-v3/`, `contracts-v4/`, `contracts-v5/`, `fast-final/`, `final-unit-0.log`, `final-unit-1.log`, `final-unit-2.log`, `final-unit-results.json`, `game-driver.log`, `game-gate/`, `game-setup.log`, `push-verified.json`, `reentry-final/`, `sdk-v1/`, `sdk-v2/`, `setup-v1.log`, `spin-final/`, `t4-final/`

### /home/icasula/e1-step2b-locks

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-step2b-locks

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 651f3687 Record FIOS synchronization contracts and passing unified QEMU gate
branch: e1/t8-step2b-fios-pthread-locks
status:

stashes:

```

### /home/icasula/e1-step3a-evidence

Contenido directo: `checks.py`, `cpu-0.log`, `cpu-1.log`, `cpu-checks.py`, `cpu-results.json`, `final-native-sdk.py`, `game-gate/`, `game-gate-corpus.map`, `gate-driver.log`, `locks-final/`, `native-final/`, `native-final2/`, `native-final3/`, `native-release/`, `native-v1/`, `native-v2/`, `protected-files.json`, `push-verified.json`, `reentry-v1/`, `release-0.log`, `release-1.log`, `release-results.json`, `remaining-0.log`, `remaining-1.log`, `remaining-2.log`, `remaining-3.log`, `remaining-checks.py`, `remaining-results.json`, `report.py`, `sdk-0.log`, `sdk-1.log`, `sdk-results.json`, `sdk-services/`, `sdk-services-final/`, `sdk-services-final2/`, `sdk-services-release/`, `sdk-subsystems/`, `sdk-tls-symbols.txt`, `services-final/`, `services-host-v1/`, `setup.log`, `spin-v1/`

### /home/icasula/e1-step3a-tls-condvar

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-step3a-tls-condvar

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 52df22bb Record passing native-wait contracts SDK TLS audit and cooperative IME gate
branch: e1/t8-step3a-tls-condvar
status:

stashes:

```

### /home/icasula/e1-step3b-audio-ab

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-step3b-audio-ab

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: 867b114a Progress gate README: HLE activity during pauses does not establish their cause
branch: e1/t8-step3b-audio-ab-prep
status:

stashes:

```

### /home/icasula/e1-step3b-audio-ab-20261124

Contenido directo: `Makefile.patch`, `Makefile.patch.log`, `build-off/`, `build-off.log`, `build-on/`, `build-on.log`, `build-results.json`, `commands.json`, `corpus-manifest.json`, `lift_hle_io.c.patch`, `lift_hle_io.c.patch.log`, `object-comparison.json`, `off-undefined.txt`, `on-undefined.txt`, `plan.json`, `shared-sources.json`, `src/`

### /home/icasula/e1-step3b-audio-ab-tests

Contenido directo: `contract`, `contract.log`, `default-disabled-io.json`, `new-io.log`, `new-io.o`, `old-io.c`, `old-io.log`, `old-io.o`

### /home/icasula/e1-step3b-audio-control-20261124

Contenido directo: `Makefile.patch`, `Makefile.patch.log`, `analyze.stdout`, `build-legacy/`, `build-legacy.log`, `build-results.json`, `build-sink/`, `build-sink.log`, `commands.json`, `comparison.json`, `corpus-manifest.json`, `legacy-undefined.txt`, `lift_hle_io.c.patch`, `lift_hle_io.c.patch.log`, `object-comparison.json`, `pair-driver.log`, `plan.json`, `run-instant/`, `run-instant.stdout`, `run-paced/`, `run-paced.stdout`, `shared-sources.json`, `sink-assertion-refs.txt`, `sink-undefined.txt`, `src/`

### /home/icasula/e1-step3b-audio-control-tests

Contenido directo: `analysis.log`, `legacy`, `legacy-default-equivalence.json`, `legacy.log`, `native/`, `new-io.log`, `new-io.o`, `old-io.c`, `old-io.log`, `old-io.o`, `owner`, `owner.log`, `same-sink.log`

### /home/icasula/e1-step3b-diag

Contenido directo: `driver.log`, `driver.py`, `game-gate/`, `gate-results.json`, `native-run-group.py`, `push-verified.json`, `rebuild-cmd.txt`, `rebuild.log`, `sample-analysis.json`

### /home/icasula/e1-step3b-evidence

Contenido directo: `checks-0.log`, `checks-1.log`, `checks-2.log`, `checks-3.log`, `checks-4.log`, `checks-final.py`, `checks-results.json`, `control-stop.json`, `game-driver-policy.log`, `game-driver-policy.py`, `game-driver.py`, `game-gate/`, `game-gate-corpus.map`, `gate-results-control.json`, `gate-results.json`, `io-build.log`, `io-test`, `io-test.log`, `locks/`, `native-guest-final/`, `native-guest-v1/`, `native-lifecycle/`, `native-live-snapshot.json`, `native-policy/`, `native-primitives/`, `native-release/`, `native-release-driver.log`, `native-run-group.py`, `policy-rebuild-command.json`, `policy-rebuild.log`, `protected-files.json`, `push-verified.json`, `push.log`, `reentry/`, `reentry-final/`, `root-context-snapshot.json`, `sdk-native/`, `sdk-native-preflight/`, `sdk-policy/`, `sdk-services/`, `sdk-services-final/`, `sdk-services-v1/`, `sdk-subsystems/`, `sema-audit-v1/`, `sema-c1c2-v1/`, `sema-fix-v1/`, `sema-fix-v2/`, `sema-fix-v3/`, `sema-regress-v1/`, `sema-regress-v2/`, `services/`, `setup.log`, `spin/`, `unit-0.log`, `unit-1.log`, `unit-2.log`, `unit-3.log`, `unit-driver.py`, `unit-results.json`

### /home/icasula/e1-step3b-native-threads

Contenido directo: `.git`, `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `out/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

## Git /home/icasula/e1-step3b-native-threads

```text
common-dir: /home/icasula/e1-spin-fastpath/src/.git
HEAD: db39412a Capture Bink guest mutex owner and bounded audio callback chain
branch: e1/t8-step3b-pm4-native-pump
status:

stashes:

```

### /home/icasula/e1-step3b-offline-20261124

Contenido directo: `bink-audio.asm`, `host-symbols.txt`, `io-worker.asm`, `producer-paths.asm`, `rip-references.json`

### /home/icasula/e1-step3b-owner-20261124

Contenido directo: `audio-availability.asm`, `audio-consumer.asm`, `audio-worker-callchain.asm`, `build/`, `build-command.json`, `build-exit.json`, `build.log`, `callback-head.asm`, `callback-tail.asm`, `run/`, `src/`

### /home/icasula/e1-step3b-owner-tests

Contenido directo: `contract`, `contract.log`, `default-disabled.json`, `graph`, `graph.log`, `native-contract/`, `new-lift_sync.log`, `new-lift_sync.o`, `new-main.log`, `new-main.o`, `old-lift_sync.log`, `old-lift_sync.o`, `old-main.log`, `old-main.o`

### /home/icasula/e1-step3b-progress-gate-20261124

Contenido directo: `build-sink/`, `build-sink.log`, `build.sh`, `commands.json`, `gate-driver.log`, `limits.diff`, `object-comparison.json`, `run-gate/`, `run-gate.stdout`, `src/`

### /home/icasula/e1-step3b-pump-evidence

Contenido directo: `coreN360.log`, `game-driver-coreN360.py`, `game-driver-pump.py`, `game-driver.log`, `game-gate/`, `gate-results.json`, `lift-sync-host/`, `native-run-group.py`, `rebuild-cmd.txt`, `rebuild.log`

### /home/icasula/e1-step3b-sema-base

Contenido directo: `.gitattributes`, `.gitignore`, `.relevo-sentinel`, `LICENSE`, `Makefile`, `PROGRESS.md`, `README.md`, `bench/`, `ci/`, `data/`, `dist/`, `docs/`, `loader/`, `probe/`, `renderer/`, `runtime/`, `scripts/`, `tests/`, `third_party/`, `tools/`, `verify/`

### /home/icasula/e1-step3b-sema-diag

Contenido directo: `diagnostic-analysis.json`, `driver.log`, `driver.py`, `game-gate/`, `gate-results.json`, `guest-wait-6da477.dis`, `last-thread-samples-corrected.json`, `native-run-group.py`, `push-verified.json`, `rebuild-cmd.txt`, `rebuild.log`, `summary.json`, `wait-domains.py`, `wait-domains.txt`

### /home/icasula/e1-step3b-waitgraph

Contenido directo: `build/`, `build-command.json`, `build-exit.json`, `build-full/`, `build-full-command.json`, `build-full-exit.json`, `build-full.log`, `build.log`, `default-check/`, `graph-unit-build.log`, `graph-unit-final-build.log`, `graph-unit-final.json`, `graph-unit-final.log`, `graph-unit.json`, `graph-unit.log`, `guest_image.bin`, `native-waits-diag/`, `root-samples.txt`, `run/`, `run-analysis.json`, `run-full/`, `run-full-analysis.json`, `run-full-samples.json`, `run-samples.json`, `src/`, `unit-driver.py`

### /home/icasula/e1-wake-ab-20261124

Contenido directo: `A/`, `AB-PAUSED.txt`, `B/`, `smoke/`, `smoke.stdout`

## Worktrees del repositorio WSL compartido

```text
worktree /home/icasula/e1-spin-fastpath/src
HEAD cc08692b94775af3365ab0701a71d59cc6c43072
branch refs/heads/e1/t1-spin-yield-fastpath

worktree /home/icasula/e1-audio-integration
HEAD 7caaa2fec77c11e1d0f71ad183cfb0ac5e9e17cf
branch refs/heads/e1/t8-audio-integration

worktree /home/icasula/e1-cache-integration
HEAD 6c096415bd7db4aa142b64d90590eeaecb09fd98
branch refs/heads/e1/t8-cache-integration

worktree /home/icasula/e1-console-crash
HEAD 3fd3ce2599d288feb64d89997b3c8c27c9dfc119
branch refs/heads/e1/console-crash-20261124

worktree /home/icasula/e1-dirty-integration
HEAD 1227c8e790a847cee439e9d31a9dfeacd9105892
branch refs/heads/e1/t8-dirty-integration

worktree /home/icasula/e1-native-compose
HEAD ac24d72ac15f78f105b1b438a46f49a2e23de2d6
branch refs/heads/e1/t8-native-1core-compose

worktree /home/icasula/e1-native-wake
HEAD 26ba793f88f205f61b6cdb227e58dfd8d217a277
branch refs/heads/e1/t8-native-wake-opt

worktree /home/icasula/e1-o2-integration
HEAD b8b38b4c63292e103d4f33d32954f1b13c1048a2
branch refs/heads/e1/t8-o2-integration

worktree /home/icasula/e1-review-o2-dirty-20261124
HEAD 463046925066fb026bdc34890e681b569db6c382
branch refs/heads/e1/review-o2-dirty-20261124

worktree /home/icasula/e1-stack-trampoline
HEAD 598bd3a66671543a0c267d0504358210a235c1ca
branch refs/heads/e1/t8-step1-stack-trampoline

worktree /home/icasula/e1-step2-integration
HEAD 5f5dfbf0d55826c32d07b679c57739d9c53b0270
branch refs/heads/e1/t8-step2-on-integration

worktree /home/icasula/e1-step2a-locks
HEAD 5f72c605e7c3971ad61b361ab24166351396688b
branch refs/heads/e1/t8-step2a-subsystem-locks

worktree /home/icasula/e1-step2b-locks
HEAD 651f3687a66b0ad2aae1500aeab264b389f1ff37
branch refs/heads/e1/t8-step2b-fios-pthread-locks

worktree /home/icasula/e1-step3a-tls-condvar
HEAD 52df22bbd5d4d61d055faae022f2268c215b340c
branch refs/heads/e1/t8-step3a-tls-condvar

worktree /home/icasula/e1-step3b-audio-ab
HEAD 867b114a5a23a0ff6ecd36034ac47962f8899252
branch refs/heads/e1/t8-step3b-audio-ab-prep

worktree /home/icasula/e1-step3b-native-threads
HEAD db39412a5dfde5578976b2657480deee935710f0
branch refs/heads/e1/t8-step3b-pm4-native-pump

worktree /home/icasula/e2-audio-float-headroom
HEAD 50cb9f168b5cb320cf14501e4be9443cbbbe356c
branch refs/heads/e2/t8-audio-float-headroom

worktree /home/icasula/e2-cache-plus-dirty
HEAD 4c3aa21da8a6e1c14695864861d2788e175a3769
branch refs/heads/e2/t8b-cache-plus-dirty-sw2

worktree /home/icasula/e2-f952-bink-source
HEAD e1c18eb3cdcaba46152ad96cb096290d6030f5ba
branch refs/heads/e2/f952-bink-d00-export

worktree /home/icasula/e2-gcn-windows-recipe
HEAD 837fcbf3b3114904aa6152c182951ec9c58434b9
branch refs/heads/e2/t8-gcn-windows-recipe

worktree /home/icasula/e2-host-silent-audio
HEAD a09e720f06f0e9ca8011ebcb34114483ba9d557e
branch refs/heads/e2/t8-host-silent-audio

worktree /home/icasula/e2-icache-integration
HEAD 7a302dff797fd661b46d570f18dc1a74825ff49c
branch refs/heads/e2/t8-integration-icache

worktree /home/icasula/e2-integration-07-hud-audio
HEAD bbceac06162b74d53a2adcdde35a024abaef86ed
branch refs/heads/e2/integration-07-hud-audio

worktree /home/icasula/e2-integration-08-force-general
HEAD c4e3bc2c80dd90fa82fe462cac30b766a4153a52
branch refs/heads/e2/integration-08-force-general

worktree /home/icasula/e4-buffer-gc
HEAD ba0a517ffab865a5393d284ab63002c2c6ed6e92
branch refs/heads/e4/t8b-buffer-gc

worktree /home/icasula/e4-vc-5047-build
HEAD ee2c3a280786e19a03ee4bd40fc8a1b35ae3c41e
branch refs/heads/e4/t8b-force-general-shaderwrite
```

## Ramas E1 locales y remotas WSL (referencias locales, sin fetch)

```text
refs/heads/e1/console-crash-20261124 3fd3ce2599d288feb64d89997b3c8c27c9dfc119 origin/e1/console-crash-20261124
refs/heads/e1/review-o2-dirty-20261124 463046925066fb026bdc34890e681b569db6c382 origin/e1/review-o2-dirty-20261124
refs/heads/e1/t1-spin-yield-fastpath cc08692b94775af3365ab0701a71d59cc6c43072 origin/e1/t1-spin-yield-fastpath
refs/heads/e1/t8-audio-integration 7caaa2fec77c11e1d0f71ad183cfb0ac5e9e17cf 
refs/heads/e1/t8-cache-integration 6c096415bd7db4aa142b64d90590eeaecb09fd98 
refs/heads/e1/t8-dirty-integration 1227c8e790a847cee439e9d31a9dfeacd9105892 origin/integration/me1
refs/heads/e1/t8-native-1core-compose ac24d72ac15f78f105b1b438a46f49a2e23de2d6 origin/integration/me1
refs/heads/e1/t8-native-wake-opt 26ba793f88f205f61b6cdb227e58dfd8d217a277 
refs/heads/e1/t8-o2-integration b8b38b4c63292e103d4f33d32954f1b13c1048a2 
refs/heads/e1/t8-step1-stack-trampoline 598bd3a66671543a0c267d0504358210a235c1ca origin/e1/t8-step1-stack-trampoline
refs/heads/e1/t8-step2-on-integration 5f5dfbf0d55826c32d07b679c57739d9c53b0270 origin/e1/t8-step2-on-integration
refs/heads/e1/t8-step2a-subsystem-locks 5f72c605e7c3971ad61b361ab24166351396688b origin/e1/t8-step2a-subsystem-locks
refs/heads/e1/t8-step2b-fios-pthread-locks 651f3687a66b0ad2aae1500aeab264b389f1ff37 origin/e1/t8-step2b-fios-pthread-locks
refs/heads/e1/t8-step3a-tls-condvar 52df22bbd5d4d61d055faae022f2268c215b340c origin/e1/t8-step3a-tls-condvar
refs/heads/e1/t8-step3b-audio-ab-prep 867b114a5a23a0ff6ecd36034ac47962f8899252 origin/e1/t8-step3b-audio-ab-prep
refs/heads/e1/t8-step3b-native-threads edf8b0ce60566dff66a17b0a6ba364d3d5fc4462 origin/e1/t8-step3b-native-threads
refs/heads/e1/t8-step3b-pm4-native-pump db39412a5dfde5578976b2657480deee935710f0 origin/e1/t8-step3b-pm4-native-pump
refs/remotes/origin/e1/combined-candidate 6ad10537706be40cb6738c32da77873e30f88b38 
refs/remotes/origin/e1/combined-diag de0f002a2db144b8f5de2292c5a7c06542ef83d5 
refs/remotes/origin/e1/combined-hle-stall-nro-20261123 18e12c2cdbd2485daf598adece2c6c31ce1cd7cd 
refs/remotes/origin/e1/combined-log-hardening f21e63723e1669332e60282b214473edb2485618 
refs/remotes/origin/e1/combined-runtime-corpus-nro d50a0ea8c4c53c570682a7897c2248de4a3d2b5a 
refs/remotes/origin/e1/combined-shepard-movie 32148940cb7fec83a162c96fe50e1dabb1eda2cd 
refs/remotes/origin/e1/combined-stall-diagnostic-nro faa29a2a700f1b95555627bbd155c5a399b6eea9 
refs/remotes/origin/e1/combined-stall-observability 89272a727746b0d96b12a3e567b75dca678c10f6 
refs/remotes/origin/e1/console-crash-20261124 3fd3ce2599d288feb64d89997b3c8c27c9dfc119 
refs/remotes/origin/e1/crt-bounded-investigation 4b06d00551dd247bc9c651bcc6a9258d75b43362 
refs/remotes/origin/e1/hle-active-fiber-20261123 9ad92c78c162ee5caf4f3224e9e19bca68d8e4a2 
refs/remotes/origin/e1/hle-stall-active-diagnosis-20261123 1c5ace3cec9d550687f4d1efa8b79839b2f62fc3 
refs/remotes/origin/e1/hle-stall-local-discriminator-20261123 38451cd131dd541f6d5f4887fe927e582040f3ec 
refs/remotes/origin/e1/hle-yield-correlated-discriminator-20261123 f11c974bc6e2a04971e2cb82ad5afa6845432563 
refs/remotes/origin/e1/integrated-ui-movie d01139b055b67ecbc6681e658f0d4123c0214ba2 
refs/remotes/origin/e1/job-memory 7f00399bee0138854fd3e0480e254b582d1cf329 
refs/remotes/origin/e1/jump-table-metadata 22786c64418cfda61c44bbfc6aea6abd336e2d7f 
refs/remotes/origin/e1/live-pm4-single db0b73fbecd8221123f1d46ec03daffdf67c2dbd 
refs/remotes/origin/e1/movie-direct 0714ea6a2fa3aef718064b06394bee4b9c6e51d5 
refs/remotes/origin/e1/movie-ps-fingerprint 59361d54bed4cfbd5cca594a5f1705e4c3cf1cc6 
refs/remotes/origin/e1/name-entry-candidate-forensics-20261123 f0922815cc0b6a5e2a48ed5b6bc1354bea43bc44 
refs/remotes/origin/e1/perf-compact-gpu 038e1e6e54347ac339d85f351187951c94373a87 
refs/remotes/origin/e1/pfof-candidate 54a0ccb6d98f54e840bece9d368899baa8841329 
refs/remotes/origin/e1/pfof-directed-nro 19a75179228a50472df76ee18dcb1f01a499b707 
refs/remotes/origin/e1/pfof-pc-evaluation cc55cb61f34e71e4d3047b2b7d4b5dd4d20fe79c 
refs/remotes/origin/e1/pfof-review-fix f4350bd70fdb6370678e77f63a242a003f947660 
refs/remotes/origin/e1/pm4-sparse-state 6b7b70e8d1227cfb759197c6f64362243267f091 
refs/remotes/origin/e1/readme-translation-status-20261123 0e0c72c57252d2f2321130cfecc5347adf1287ab 
refs/remotes/origin/e1/review-o2-dirty-20261124 463046925066fb026bdc34890e681b569db6c382 
refs/remotes/origin/e1/run26-offline-quota-plan-20261123 8ee5891692c3325c165174337e5fe4c5c5abda39 
refs/remotes/origin/e1/runtime-thread-horizon 71566a687a501b27821906b491c85d93391958ff 
refs/remotes/origin/e1/runtime-thread-report-serialized 457b5528001afa7d86e0b2142aa04130be1eed1d 
refs/remotes/origin/e1/shepard-cadence 23fa9f1d7538e8d6a36fb1a6f0ee59ef010c032c 
refs/remotes/origin/e1/shepard-contour-sample 15dfe856c90a698d03c34953c9b312bedb026d2b 
refs/remotes/origin/e1/shepard-probe 7d3b9072a06faaf5d8ce99ab84e8a4719a386f6d 
refs/remotes/origin/e1/stall-active-diagnosis-20261123 3c062e604d399431caef1ac7f23cbe5d69012707 
refs/remotes/origin/e1/stall-host-static-20261123 e328f26d2e55e49213e2a984a4402eb8eac96310 
refs/remotes/origin/e1/stall-quota-input-recipe-20261123 9f7222c99d6347029709875709a7e30b2ed19d94 
refs/remotes/origin/e1/switch-flip-dumps 1627338dc891c012282a71b43869cdf18408fbeb 
refs/remotes/origin/e1/t1-abi2-unit-20261123 1b8b3f3235ec5566452742872f270d3fd867a8be 
refs/remotes/origin/e1/t1-fp-isolated-20261123 f3bbcd67c75dd4205ae0b298ac4ba119032e6bd7 
refs/remotes/origin/e1/t1-spin-yield-fastpath cc08692b94775af3365ab0701a71d59cc6c43072 
refs/remotes/origin/e1/t8-native-1core-compose ac24d72ac15f78f105b1b438a46f49a2e23de2d6 
refs/remotes/origin/e1/t8-native-wake-opt dcee7f71e1de0c2eab40d4694c538cc9002570a6 
refs/remotes/origin/e1/t8-step1-stack-trampoline 598bd3a66671543a0c267d0504358210a235c1ca 
refs/remotes/origin/e1/t8-step2-on-integration 5f5dfbf0d55826c32d07b679c57739d9c53b0270 
refs/remotes/origin/e1/t8-step2a-subsystem-locks 5f72c605e7c3971ad61b361ab24166351396688b 
refs/remotes/origin/e1/t8-step2b-fios-pthread-locks 651f3687a66b0ad2aae1500aeab264b389f1ff37 
refs/remotes/origin/e1/t8-step3a-tls-condvar 52df22bbd5d4d61d055faae022f2268c215b340c 
refs/remotes/origin/e1/t8-step3b-audio-ab-prep 867b114a5a23a0ff6ecd36034ac47962f8899252 
refs/remotes/origin/e1/t8-step3b-native-threads edf8b0ce60566dff66a17b0a6ba364d3d5fc4462 
refs/remotes/origin/e1/t8-step3b-pm4-native-pump db39412a5dfde5578976b2657480deee935710f0 
refs/remotes/origin/e1/ui-texture-uploads 51f1eb82f613c3320a86e6f53197936c4997b9c9 
refs/remotes/origin/e1/upstream-switch-experiment 433e4c517ccf309616fa4ca1646b2ad2e465bed3 
refs/remotes/origin/e1/yield-stall-persistence-20261123 ef01485229a948fec4107d26e828125131863505
```

## Remotos del repositorio WSL

```text
origin	https://github.com/aignis/mele-nx2.git (fetch)
origin	https://github.com/aignis/mele-nx2.git (push)
```

## Stashes WSL compartidos

```text

```

## Ramas E1 locales y remotas Windows (referencias locales)

```text
refs/heads/e1/combined-candidate 6ad10537706be40cb6738c32da77873e30f88b38 
refs/heads/e1/combined-diag de0f002a2db144b8f5de2292c5a7c06542ef83d5 
refs/heads/e1/combined-hle-stall-nro-20261123 18e12c2cdbd2485daf598adece2c6c31ce1cd7cd origin/e1/combined-hle-stall-nro-20261123
refs/heads/e1/combined-log-hardening f21e63723e1669332e60282b214473edb2485618 
refs/heads/e1/combined-runtime-corpus-nro d50a0ea8c4c53c570682a7897c2248de4a3d2b5a 
refs/heads/e1/combined-shepard-movie 32148940cb7fec83a162c96fe50e1dabb1eda2cd 
refs/heads/e1/combined-stall-diagnostic-nro faa29a2a700f1b95555627bbd155c5a399b6eea9 origin/e1/combined-stall-diagnostic-nro
refs/heads/e1/combined-stall-observability 89272a727746b0d96b12a3e567b75dca678c10f6 
refs/heads/e1/crt-bounded-investigation 4b06d00551dd247bc9c651bcc6a9258d75b43362 
refs/heads/e1/hle-active-fiber-20261123 9ad92c78c162ee5caf4f3224e9e19bca68d8e4a2 origin/e1/hle-active-fiber-20261123
refs/heads/e1/hle-stall-active-diagnosis-20261123 1c5ace3cec9d550687f4d1efa8b79839b2f62fc3 origin/e1/hle-stall-active-diagnosis-20261123
refs/heads/e1/hle-stall-local-discriminator-20261123 38451cd131dd541f6d5f4887fe927e582040f3ec origin/e1/hle-stall-local-discriminator-20261123
refs/heads/e1/hle-yield-correlated-discriminator-20261123 f11c974bc6e2a04971e2cb82ad5afa6845432563 origin/e1/hle-yield-correlated-discriminator-20261123
refs/heads/e1/integrated-ui-movie d01139b055b67ecbc6681e658f0d4123c0214ba2 
refs/heads/e1/job-memory 7f00399bee0138854fd3e0480e254b582d1cf329 
refs/heads/e1/jump-table-metadata 22786c64418cfda61c44bbfc6aea6abd336e2d7f 
refs/heads/e1/live-pm4-single db0b73fbecd8221123f1d46ec03daffdf67c2dbd 
refs/heads/e1/movie-direct 0714ea6a2fa3aef718064b06394bee4b9c6e51d5 
refs/heads/e1/movie-ps-fingerprint 59361d54bed4cfbd5cca594a5f1705e4c3cf1cc6 
refs/heads/e1/name-entry-candidate-forensics-20261123 f0922815cc0b6a5e2a48ed5b6bc1354bea43bc44 origin/e1/name-entry-candidate-forensics-20261123
refs/heads/e1/perf-compact-gpu 038e1e6e54347ac339d85f351187951c94373a87 
refs/heads/e1/pfof-candidate 54a0ccb6d98f54e840bece9d368899baa8841329 
refs/heads/e1/pfof-directed-nro 19a75179228a50472df76ee18dcb1f01a499b707 
refs/heads/e1/pfof-pc-evaluation cc55cb61f34e71e4d3047b2b7d4b5dd4d20fe79c 
refs/heads/e1/pfof-review-fix f4350bd70fdb6370678e77f63a242a003f947660 
refs/heads/e1/pm4-sparse-state 6b7b70e8d1227cfb759197c6f64362243267f091 
refs/heads/e1/readme-translation-status-20261123 0e0c72c57252d2f2321130cfecc5347adf1287ab origin/e1/readme-translation-status-20261123
refs/heads/e1/run26-offline-quota-plan-20261123 8ee5891692c3325c165174337e5fe4c5c5abda39 origin/e1/run26-offline-quota-plan-20261123
refs/heads/e1/runtime-thread-horizon 71566a687a501b27821906b491c85d93391958ff 
refs/heads/e1/runtime-thread-report-serialized 457b5528001afa7d86e0b2142aa04130be1eed1d 
refs/heads/e1/shepard-cadence 23fa9f1d7538e8d6a36fb1a6f0ee59ef010c032c 
refs/heads/e1/shepard-contour-sample 15dfe856c90a698d03c34953c9b312bedb026d2b 
refs/heads/e1/shepard-probe 7d3b9072a06faaf5d8ce99ab84e8a4719a386f6d origin/master
refs/heads/e1/stall-active-diagnosis-20261123 3c062e604d399431caef1ac7f23cbe5d69012707 origin/e1/stall-active-diagnosis-20261123
refs/heads/e1/stall-host-static-20261123 e328f26d2e55e49213e2a984a4402eb8eac96310 origin/e1/stall-host-static-20261123
refs/heads/e1/stall-quota-input-recipe-20261123 9f7222c99d6347029709875709a7e30b2ed19d94 origin/e1/stall-quota-input-recipe-20261123
refs/heads/e1/switch-flip-dumps 1627338dc891c012282a71b43869cdf18408fbeb 
refs/heads/e1/t1-abi2-unit-20261123 1b8b3f3235ec5566452742872f270d3fd867a8be origin/e1/t1-abi2-unit-20261123
refs/heads/e1/t1-fp-isolated-20261123 f3bbcd67c75dd4205ae0b298ac4ba119032e6bd7 origin/e1/t1-fp-isolated-20261123
refs/heads/e1/ui-texture-uploads 51f1eb82f613c3320a86e6f53197936c4997b9c9 
refs/heads/e1/upstream-switch-experiment 433e4c517ccf309616fa4ca1646b2ad2e465bed3 
refs/heads/e1/yield-stall-persistence-20261123 ef01485229a948fec4107d26e828125131863505 origin/e1/yield-stall-persistence-20261123
refs/remotes/origin/e1/combined-candidate 6ad10537706be40cb6738c32da77873e30f88b38 
refs/remotes/origin/e1/combined-diag de0f002a2db144b8f5de2292c5a7c06542ef83d5 
refs/remotes/origin/e1/combined-hle-stall-nro-20261123 18e12c2cdbd2485daf598adece2c6c31ce1cd7cd 
refs/remotes/origin/e1/combined-log-hardening f21e63723e1669332e60282b214473edb2485618 
refs/remotes/origin/e1/combined-runtime-corpus-nro d50a0ea8c4c53c570682a7897c2248de4a3d2b5a 
refs/remotes/origin/e1/combined-shepard-movie 32148940cb7fec83a162c96fe50e1dabb1eda2cd 
refs/remotes/origin/e1/combined-stall-diagnostic-nro faa29a2a700f1b95555627bbd155c5a399b6eea9 
refs/remotes/origin/e1/combined-stall-observability 89272a727746b0d96b12a3e567b75dca678c10f6 
refs/remotes/origin/e1/crt-bounded-investigation 4b06d00551dd247bc9c651bcc6a9258d75b43362 
refs/remotes/origin/e1/hle-active-fiber-20261123 9ad92c78c162ee5caf4f3224e9e19bca68d8e4a2 
refs/remotes/origin/e1/hle-stall-active-diagnosis-20261123 1c5ace3cec9d550687f4d1efa8b79839b2f62fc3 
refs/remotes/origin/e1/hle-stall-local-discriminator-20261123 38451cd131dd541f6d5f4887fe927e582040f3ec 
refs/remotes/origin/e1/hle-yield-correlated-discriminator-20261123 f11c974bc6e2a04971e2cb82ad5afa6845432563 
refs/remotes/origin/e1/integrated-ui-movie d01139b055b67ecbc6681e658f0d4123c0214ba2 
refs/remotes/origin/e1/job-memory 7f00399bee0138854fd3e0480e254b582d1cf329 
refs/remotes/origin/e1/jump-table-metadata 22786c64418cfda61c44bbfc6aea6abd336e2d7f 
refs/remotes/origin/e1/live-pm4-single db0b73fbecd8221123f1d46ec03daffdf67c2dbd 
refs/remotes/origin/e1/movie-direct 0714ea6a2fa3aef718064b06394bee4b9c6e51d5 
refs/remotes/origin/e1/movie-ps-fingerprint 59361d54bed4cfbd5cca594a5f1705e4c3cf1cc6 
refs/remotes/origin/e1/name-entry-candidate-forensics-20261123 f0922815cc0b6a5e2a48ed5b6bc1354bea43bc44 
refs/remotes/origin/e1/perf-compact-gpu 038e1e6e54347ac339d85f351187951c94373a87 
refs/remotes/origin/e1/pfof-candidate 54a0ccb6d98f54e840bece9d368899baa8841329 
refs/remotes/origin/e1/pfof-directed-nro 19a75179228a50472df76ee18dcb1f01a499b707 
refs/remotes/origin/e1/pfof-pc-evaluation cc55cb61f34e71e4d3047b2b7d4b5dd4d20fe79c 
refs/remotes/origin/e1/pfof-review-fix f4350bd70fdb6370678e77f63a242a003f947660 
refs/remotes/origin/e1/pm4-sparse-state 6b7b70e8d1227cfb759197c6f64362243267f091 
refs/remotes/origin/e1/readme-translation-status-20261123 0e0c72c57252d2f2321130cfecc5347adf1287ab 
refs/remotes/origin/e1/review-o2-dirty-20261124 463046925066fb026bdc34890e681b569db6c382 
refs/remotes/origin/e1/run26-offline-quota-plan-20261123 8ee5891692c3325c165174337e5fe4c5c5abda39 
refs/remotes/origin/e1/runtime-thread-horizon 71566a687a501b27821906b491c85d93391958ff 
refs/remotes/origin/e1/runtime-thread-report-serialized 457b5528001afa7d86e0b2142aa04130be1eed1d 
refs/remotes/origin/e1/shepard-cadence 23fa9f1d7538e8d6a36fb1a6f0ee59ef010c032c 
refs/remotes/origin/e1/shepard-contour-sample 15dfe856c90a698d03c34953c9b312bedb026d2b 
refs/remotes/origin/e1/shepard-probe 7d3b9072a06faaf5d8ce99ab84e8a4719a386f6d 
refs/remotes/origin/e1/stall-active-diagnosis-20261123 3c062e604d399431caef1ac7f23cbe5d69012707 
refs/remotes/origin/e1/stall-host-static-20261123 e328f26d2e55e49213e2a984a4402eb8eac96310 
refs/remotes/origin/e1/stall-quota-input-recipe-20261123 9f7222c99d6347029709875709a7e30b2ed19d94 
refs/remotes/origin/e1/switch-flip-dumps 1627338dc891c012282a71b43869cdf18408fbeb 
refs/remotes/origin/e1/t1-abi2-unit-20261123 1b8b3f3235ec5566452742872f270d3fd867a8be 
refs/remotes/origin/e1/t1-fp-isolated-20261123 f3bbcd67c75dd4205ae0b298ac4ba119032e6bd7 
refs/remotes/origin/e1/t1-spin-yield-fastpath cc08692b94775af3365ab0701a71d59cc6c43072 
refs/remotes/origin/e1/t8-native-1core-compose bcfac47040c104b4da18543395b9a0f0a2625685 
refs/remotes/origin/e1/t8-native-wake-opt 348aa34a314a007261c3a51f2cd5626b4eaf0a8c 
refs/remotes/origin/e1/t8-step1-stack-trampoline 598bd3a66671543a0c267d0504358210a235c1ca 
refs/remotes/origin/e1/t8-step2-on-integration 5f5dfbf0d55826c32d07b679c57739d9c53b0270 
refs/remotes/origin/e1/t8-step2a-subsystem-locks 5f72c605e7c3971ad61b361ab24166351396688b 
refs/remotes/origin/e1/t8-step2b-fios-pthread-locks 651f3687a66b0ad2aae1500aeab264b389f1ff37 
refs/remotes/origin/e1/t8-step3a-tls-condvar 52df22bbd5d4d61d055faae022f2268c215b340c 
refs/remotes/origin/e1/t8-step3b-native-threads edf8b0ce60566dff66a17b0a6ba364d3d5fc4462 
refs/remotes/origin/e1/t8-step3b-pm4-native-pump 62af29543d1dfe5f897a360df97fb699536bf150 
refs/remotes/origin/e1/ui-texture-uploads 51f1eb82f613c3320a86e6f53197936c4997b9c9 
refs/remotes/origin/e1/upstream-switch-experiment 433e4c517ccf309616fa4ca1646b2ad2e465bed3 
refs/remotes/origin/e1/yield-stall-persistence-20261123 ef01485229a948fec4107d26e828125131863505
```

## Worktrees Windows E1 o de atribución E1 probable

```text
worktree V:/masseffect/me1-sw2/out/wt-bisect-e1
HEAD b469dd918f80cf2f04130b655d3b56d3fb216da6
detached
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-combined-candidate
HEAD 6ad10537706be40cb6738c32da77873e30f88b38
branch refs/heads/e1/combined-candidate
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-combined-diag
HEAD de0f002a2db144b8f5de2292c5a7c06542ef83d5
branch refs/heads/e1/combined-diag
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-combined-shepard-movie
HEAD 32148940cb7fec83a162c96fe50e1dabb1eda2cd
branch refs/heads/e1/combined-shepard-movie
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-e1-integrated-ui-movie
HEAD d01139b055b67ecbc6681e658f0d4123c0214ba2
branch refs/heads/e1/integrated-ui-movie
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-e1-integration
HEAD 181e9d8f9f1458ccd479e9e5ec6e2b57dd41ed37
branch refs/heads/e2/t8-audio-sw2
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-e1-readme-status
HEAD 0e0c72c57252d2f2321130cfecc5347adf1287ab
branch refs/heads/e1/readme-translation-status-20261123
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-e1-t1-abi2
HEAD 1b8b3f3235ec5566452742872f270d3fd867a8be
branch refs/heads/e1/t1-abi2-unit-20261123
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-e1-t1-fp
HEAD f3bbcd67c75dd4205ae0b298ac4ba119032e6bd7
branch refs/heads/e1/t1-fp-isolated-20261123
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-e1-ui-texture-uploads
HEAD 51f1eb82f613c3320a86e6f53197936c4997b9c9
branch refs/heads/e1/ui-texture-uploads
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-job-memory
HEAD 9f7222c99d6347029709875709a7e30b2ed19d94
branch refs/heads/e1/stall-quota-input-recipe-20261123
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-live-pm4-single
HEAD db0b73fbecd8221123f1d46ec03daffdf67c2dbd
branch refs/heads/e1/live-pm4-single
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-movie-direct
HEAD 0714ea6a2fa3aef718064b06394bee4b9c6e51d5
branch refs/heads/e1/movie-direct
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-movie-ps-fingerprint
HEAD 59361d54bed4cfbd5cca594a5f1705e4c3cf1cc6
branch refs/heads/e1/movie-ps-fingerprint
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-perf-compact-gpu
HEAD 038e1e6e54347ac339d85f351187951c94373a87
branch refs/heads/e1/perf-compact-gpu
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-pm4-sparse-state
HEAD 6b7b70e8d1227cfb759197c6f64362243267f091
branch refs/heads/e1/pm4-sparse-state
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-shepard
HEAD 23fa9f1d7538e8d6a36fb1a6f0ee59ef010c032c
branch refs/heads/e1/shepard-cadence
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-shepard-contour
HEAD 15dfe856c90a698d03c34953c9b312bedb026d2b
branch refs/heads/e1/shepard-contour-sample
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-switch-flip-dumps
HEAD 1627338dc891c012282a71b43869cdf18408fbeb
branch refs/heads/e1/switch-flip-dumps
prunable gitdir file points to non-existent location

worktree V:/masseffect/me1-sw2/out/wt-upstream-experiment
HEAD 433e4c517ccf309616fa4ca1646b2ad2e465bed3
branch refs/heads/e1/upstream-switch-experiment
prunable gitdir file points to non-existent location

worktree V:/masseffect/wt-e1-native-compose
HEAD bcfac47040c104b4da18543395b9a0f0a2625685
detached
prunable gitdir file points to non-existent location
```

Los worktrees de Relevo (relevo/* bajo AppData) son de la app: no se retiran manualmente ni se atribuyen a E1 solo por compartir el repositorio. `/mnt/v/masseffect/me1-sw2` es la raíz compartida; `/mnt/v/masseffect/wt-e1-native-compose` es un worktree Windows detenido en bcfac470, no la composición WSL actual. `/mnt/v/masseffect/wt-e1-native-compose-out` es evidencia/build auxiliar que debe conservarse.

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-bisect-e1

```text
 M runtime/switch/source/lift_threads.c
 M runtime/switch/source/runtime_lift.c
```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-combined-candidate

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-combined-diag

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-combined-shepard-movie

```text
UU PROGRESS.md
M  renderer/replay/me1_replay.cpp
UU runtime/switch/source/lift_diag.h
UU runtime/switch/source/lift_nro_io.c
UU runtime/switch/test/test_movie_fallback.c
```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-e1-integrated-ui-movie

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-e1-integration

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-e1-readme-status

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-e1-t1-abi2

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-e1-t1-fp

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-e1-ui-texture-uploads

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-job-memory

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-live-pm4-single

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-movie-direct

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-movie-ps-fingerprint

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-perf-compact-gpu

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-pm4-sparse-state

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-shepard

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-shepard-contour

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-switch-flip-dumps

```text

```

## Cambios /mnt/v/masseffect/me1-sw2/out/wt-upstream-experiment

```text

```

## Cambios /mnt/v/masseffect/wt-e1-native-compose

```text

```

## Stashes Windows compartidos (no atribuidos a E1)

```text
stash@{0}: On relevo/e2-filelist-core-index: E2 host FIOS index and Core assertion
stash@{1}: On (no branch): E2 FIOS index and Core QEMU investigation
```

## Cambios de raíz compartida (solo lectura)

```text
 M PROGRESS.md
 M dist/probe.nro
 M runtime/host/host_libc_patch.sed
 M runtime/switch/source/lift_threads.c
?? .sentry-native/
?? compile.txt
?? docs/limpieza-20261124/
?? runtime/host/test_heap.c
?? runtime/switch/source/lift_heap.c
?? runtime/switch/source/lift_heap_core.c
?? runtime/switch/source/lift_heap_core.h
```

## Los diez elementos sueltos de la raíz

| Elemento | Atribución y conservación |
| --- | --- |
| PROGRESS.md | El bloque añadido «Ventana 256-821 s de combo5» está firmado E1 y referencia out/scan/e1_win*.py: se conserva su delta exacto en el PROGRESS.md de esta rama, sin editar la raíz. |
| `runtime/switch/source/lift_heap.c` | Desconocida: preexistente al relevo; no hay prueba suficiente de autoría en este contexto. No tocado ni incluido en commit. |
| `runtime/switch/source/lift_heap_core.c` | Desconocida: preexistente al relevo; no hay prueba suficiente de autoría en este contexto. No tocado ni incluido en commit. |
| `runtime/switch/source/lift_heap_core.h` | Desconocida: preexistente al relevo; no hay prueba suficiente de autoría en este contexto. No tocado ni incluido en commit. |
| `runtime/host/test_heap.c` | Desconocida: preexistente al relevo; no hay prueba suficiente de autoría en este contexto. No tocado ni incluido en commit. |
| `runtime/switch/source/lift_threads.c` | Desconocida: preexistente al relevo; no hay prueba suficiente de autoría en este contexto. No tocado ni incluido en commit. |
| `runtime/host/host_libc_patch.sed` | Desconocida: preexistente al relevo; no hay prueba suficiente de autoría en este contexto. No tocado ni incluido en commit. |
| `.sentry-native/installation_id` | Desconocida: preexistente al relevo; no hay prueba suficiente de autoría en este contexto. No tocado ni incluido en commit. |
| `compile.txt` | Desconocida: preexistente al relevo; no hay prueba suficiente de autoría en este contexto. No tocado ni incluido en commit. |
| `dist/probe.nro` | Desconocida: preexistente al relevo; no hay prueba suficiente de autoría en este contexto. No tocado ni incluido en commit. |

No atribuyo los cambios de semáforos a E1 solo por el rol actual. No se expone el contenido del installation_id. El número diez agrupa cuatro modificaciones y seis elementos sin seguimiento tal como aparecen en git status; no implica diez cambios de autoría conocida.

## Evidencias y recetas Windows fuera de Git

- `.relevo/tmp-e1/`: recetas/patches de composición, gate2, wake-opt, A/B y análisis. Sin estos parches la puerta puede perder PAD_PERIODIC y no llegar a IME. No eliminar.
- `out/console/crash-20261124-0930/`: originales descargados por FTP y README, publicados también en rama e1/console-crash-20261124 (3fd3ce2). Evidencia del OOM; no borrar originales.
- `out/scan/e1_win*.py` y `out/console/run19/combo5.log`: dependencias del bloque heredado de PROGRESS.md. No borrar.
- Worktrees históricos `out/wt-*` listados arriba: fuentes y builds para informes antiguos. Presencia o nombre no certifican ausencia de trabajo exclusivo.

## Procesos relevantes al capturar

```text

```

No se lanzó ni se terminó ningún proceso durante este inventario. El PID de B ya estaba abortado; los QEMU ajenos que aparezcan en la captura pertenecen al trabajo de su ruta, no a E1. No hay reserva E1 activa.

## Límites de limpieza y entrega

No se generó bundle ni se verificó equivalencia de ramas integradas: no propongo borrar ninguna todavía. Las ramas remotas solo se inventarían, nunca se eliminan. Los stashes compartidos no se aplican ni se descartan. Este commit conserva únicamente el inventario y el bloque PROGRESS.md atribuible a E1. No incluye ficheros de otros autores.

Comprobación de Windows: los estados anteriores se obtuvieron con Git nativo de Windows para evitar falsos cambios masivos por finales de línea al consultar NTFS desde Git WSL.

## Dependencia crítica de los metadatos Git

Los worktrees WSL consultados comparten `/home/icasula/e1-spin-fastpath/src/.git`. No retirar esa ruta aunque la rama spin-fastpath parezca antigua: sostiene también compose, wake-opt y worktrees ajenos del mismo repositorio. El listado worktree --porcelain incluye los de otros agentes solo para dejar constancia de esta dependencia; no implica propiedad E1.

## Identidad de los artefactos que se retomarían

```text
A/build/lift-host: 300334696 bytes SHA256=bfea850f9acc1430b11a70553955dcdef18eb761b0fe605e6c83f19e29695264
B/build/lift-host: 300334392 bytes SHA256=bd62e6ed737be31d3b96131273caf08ee1d036b878b3a2f5226139a9641a88a1
A/harness.diff: 1078 bytes SHA256=eeeca951017ce0cc4d083e9b1b4e989f154d4bc523d32baf72245c8762308dfa
B/harness.diff: 1078 bytes SHA256=87eb1905d62c9658edeb65ecafbc858847153e15bd196161932a81486e571a1e
B/run-gate/qemu.log: 2943708 bytes SHA256=74e0863f1e6c970e180f97ecf7039f70415523a7329bd379d4d00c57d82738b4
B/abort-state.json: 2800 bytes SHA256=e9f51b8dd2c7cb1d3ea8d3840fdc330ee2f78d08cf9579b18f7b622e6825c708
```

Cambios sin commit encontrados en otros worktrees E1 quedan inventariados, pero su autoría exacta no queda probada por el nombre del directorio. No se han absorbido ni alterado. Se conserva el trabajo exclusivo potencial y no se declara inactivo.
