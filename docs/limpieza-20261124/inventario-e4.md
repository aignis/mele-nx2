# Inventario E4 — limpieza 2026-11-24

Inventario realizado sin retirar clones, worktrees, ramas, builds ni overlays.

Clones/worktrees propios en `/home/icasula`:

- `e4-vc-5047-build`: worktree `e4/t8b-force-general-shaderwrite`, HEAD `ee2c3a28`; limpio en Git respecto a archivos versionados, pero conserva builds y logs no versionados (`build-5047*`). Es el backport #5047 aceptado.
- `e4-buffer-gc`: worktree `e4/t8b-buffer-gc`, HEAD `ba0a517f`, remoto configurado y sin cambios; contiene el overlay del GC y el ajuste del arnés.
- `e4-vc-5047-overlay` y `overlay2`…`overlay7`: snapshots/overlays auxiliares no asociados a worktrees Git activos; 2,0 MB cada uno, regenerables por las recetas `t8_prepare_overlay.py` y `t8_cache_harden.py` con sus entradas documentadas.

Builds y artefactos:

- `e4-vc-5047-build/build-5047e`: 4,5 GB, biblioteca 155.076.684 B, SHA-256 `d871ef2be8cf048b34717a35a6d66f6bd86391f06a2b9c56740aded17f3a65be`; regenerable con `scripts/t8b_build_o2.py` y las entradas `e3-t8*` fijadas por la receta.
- `build-5047f`: 4,8 MB, corrida intermedia/log; regenerable con la misma receta.
- `build-5047g`: 4,5 GB, biblioteca 155.076.684 B, SHA-256 `af3a2c331d0fc48ef313805d6e0aa95e44e5eda1063a82dd9dc743acd40c1c54`; build final aceptado de #5047, regenerable con `t8b_build_o2.py`/`t8b_build_library.py`.
- `/home/icasula/e4-gc-build`: 101 MB, overlay y arnés PC hasta `native-run-2268.log`; no contiene biblioteca final. Es regenerable desde `e4-buffer-gc/scripts/t8b_build_o2.py`.
- `build-gc` dentro de `e4-buffer-gc` fue un directorio intermedio de generación y ya no existe al comenzar este inventario; la salida equivalente queda reproducible con `T8_OVERLAY_ROOT` y `t8_prepare_overlay.py`.

Procesos y cambios:

- No hay `t8b_build_o2`, compiladores ni `native-run` activos. Permanece un `Xvfb :99` (PID 413) del arnés; no se retira aquí.
- Los diez ficheros sueltos de la raíz Windows (`.sentry-native/installation_id`, `compile.txt`, `dist/probe.nro`, `PROGRESS.md`, `runtime/host/host_libc_patch.sed`, `test_heap.c`, `lift_heap_core.c/.h`, `lift_heap.c`, `lift_threads.c`) no fueron creados ni modificados por E4.
- No se tocaron `integration/me1`, NROs ni límites de presupuesto.

Construcciones regenerables: los overlays, objetos, bibliotecas y logs anteriores se regeneran mediante las recetas versionadas, pero los resultados aceptados deben conservarse hasta verificar bundles/hashes antes de cualquier limpieza autorizada. No se propone borrar nada en este paso.
