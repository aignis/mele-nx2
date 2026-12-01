# Inventario E3 ? 24 de noviembre de 2026

Este documento inventar?a propiedad y evidencia para #543?#545; no sustituye el estado can?nico `docs/estado-actual.md`. Ese archivo todav?a no existe en el checkout compartido `master` al tomar esta fotograf?a; su consolidaci?n corresponde a E2. No se infiere estado de despliegue de un nombre de rama o de un binario en `dist/`.

## Alcance y protecci?n

No se ha creado ning?n worktree, lanzado prueba exclusiva, borrado archivo/rama ni editado `state.json`. No se retira nada con este inventario. Las evidencias originales, capturas, corpus, volcados, binarios de referencia y clones modificados se conservan. Igualdad con remoto acredita respaldo remoto de commits, pero NO reemplaza un bundle local verificado ni prueba equivalencia de squash/cherry-pick. No hay elementos declarados listos para borrar. E2 decide la limpieza tras verificar inactividad, exclusividad y bundle. Worktrees Relevo: solo mecanismo de la app; ninguno se retira aqu?.

Para publicar este inventario se contin?a la rama E3 existente `e3/windows-d09-fallback-20261124` en el repositorio experimental ext4, con un commit exclusivo de documentaci?n. No se abre rama ni l?nea nueva, no se toca `integration/me1` ni se confirma ning?n cambio ajeno de `master`.

## Los diez archivos sueltos de la ra?z

Ninguno de estos diez cambios es atribuible a E3 en esta sesi?n ni se reclama para limpieza. Ya estaban presentes al relevo; no se han modificado ni incluido en el commit. No se atribuyen a otro agente sin evidencia:

- `.sentry-native/installation_id`
- `compile.txt`
- `dist/probe.nro`
- `PROGRESS.md`
- `runtime/host/host_libc_patch.sed`
- `runtime/host/test_heap.c`
- `runtime/switch/source/lift_heap_core.c`
- `runtime/switch/source/lift_heap_core.h`
- `runtime/switch/source/lift_heap.c`
- `runtime/switch/source/lift_threads.c`

El ?nico archivo nuevo de E3 en la ra?z compartida para esta tarea es el presente inventario. Los otros archivos E3 de esta sesi?n est?n en sus directorios `out/e3-*` y repositorios ext4.

## Worktrees registrados de E3

Se comprobaron HEAD, rama y `git status --porcelain` incluyendo archivos no seguidos normales. Todos los 17 siguientes est?n limpios; esta comprobaci?n no declara sus dependencias o builds prescindibles.

| Ruta | Rama | HEAD | Cambios |
|---|---|---|---|
| `V:/masseffect/me1-sw2/out/wt-e3-f952-images` | `e3/f952-image-readback` | `5d5c640e649b0046cf996ae81a81f705cd897fcc` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8-videocore` | `e3/t8b-videocore-library` | `8b8deacfc4fd79e2f72aa2e0ba039093cd85cb5e` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-cache-after-drain` | `e3/t8b-cache-after-drain` | `2a9b88763a9f157c5a379bdad4a6a7d027eaebec` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-diag` | `e3/t8b-switch-diag` | `43951f20baae98ca7d09ca51fd7271a8c705d1e2` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-dirty-check` | `e3/t8b-dirty-check` | `ad6e62e9c571389ea930152e879dba2081e9605f` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-dirty-scanner-xxh3` | `e3/t8b-dirty-scanner-xxh3` | `90f6e6f8a448030e54d816a263187a00ed802062` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-drain-completion` | `e3/t8b-drain-completion` | `6e3ed8d2fc7bc2f74eb3f1a661353d37661b4d89` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-extentfix` | `e3/t8b-swapchain-extent-fix` | `096528e2e1b28d126ec86b91ce9e505f9117c4a0` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-fetchfix` | `e3/t8b-fetch-shader-addr-fix` | `1fa45bbec1b7a1e6e737521dd1866c00ebcbd56b` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-hangtrace` | `e3/t8b-hang-trace` | `c9b57c4c61d786cf18017e9c7e7fc1b4750c696f` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-nodrain` | `e3/t8b-invalidate-nodrain` | `13433aad73030e740a13d0170a7e182427e99505` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-o2` | `e3/t8b-videocore-o2` | `32039a128a9b0987f84409efa81901c72e84bf2d` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-pipeline-cache` | `e3/t8b-pipeline-cache` | `0007459eae4688a35b31db3b412db2d7f27ba528` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-pipeline-cache-o2` | `e3/t8b-pipeline-cache-o2` | `098097857eda810a0a7d938e396e2881bd676a2c` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-t8b-tlsfix` | `e3/t8b-switch-tls-fix` | `628346e30980fb4be54ebcebfe3fc99c0d1221c1` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-vcore` | `e3/upstream-switch-experiment` | `6e87364cd0a55882efdecd843089aee385561dad` | limpio |
| `V:/masseffect/me1-sw2/out/wt-e3-video-plane-ab` | `e3/video-plane-ab` | `79ec64df8c6f25b9fe25ccefbd7f4a8a700813de` | limpio |

## Ramas locales E3 y respaldo remoto observado

Comparaci?n directa de puntas con `git ls-remote --heads origin e3/*`; no se usa una suposici?n de integraci?n por nombre. No se borran ni proponen borrados remotos en esta entrega.

| Rama local | HEAD | Punta remota | Exclusividad |
|---|---|---|---|
| `e3/bink-bank-deterministic-20261124` | `88f51d41d4e9e23967427969cc604324f95a4507` | `88f51d41d4e9e23967427969cc604324f95a4507` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/bink-diag-20261124-69796647` | `69796647ac973c4b8600603039ca5d4952cb8b2c` | `69796647ac973c4b8600603039ca5d4952cb8b2c` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/bink-fallback-ablation-20261124` | `ba16d9de692cf205976f7204aaf60d974abcfcf8` | `ba16d9de692cf205976f7204aaf60d974abcfcf8` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/bink-wave64-reviewed-20261124` | `93ebbb13c4f0f639e0528505e10f517296215898` | `93ebbb13c4f0f639e0528505e10f517296215898` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/f952-image-readback` | `5d5c640e649b0046cf996ae81a81f705cd897fcc` | `5d5c640e649b0046cf996ae81a81f705cd897fcc` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/subgroup32-capability-20261124` | `d1f38f3aa332d83daa6617eb51b23d8f4e597743` | `d1f38f3aa332d83daa6617eb51b23d8f4e597743` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8-fps-hud-overlay` | `5cee2930360ff22775dd69d9f8d023ed661d0846` | `5cee2930360ff22775dd69d9f8d023ed661d0846` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8-videocore-switch2-nro` | `89622c2ac0d28b8d6581005bb99e1fb21ea06c33` | `89622c2ac0d28b8d6581005bb99e1fb21ea06c33` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-cache-after-drain` | `2a9b88763a9f157c5a379bdad4a6a7d027eaebec` | `2a9b88763a9f157c5a379bdad4a6a7d027eaebec` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-dirty-check` | `ad6e62e9c571389ea930152e879dba2081e9605f` | `ad6e62e9c571389ea930152e879dba2081e9605f` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-dirty-scanner-xxh3` | `90f6e6f8a448030e54d816a263187a00ed802062` | `90f6e6f8a448030e54d816a263187a00ed802062` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-drain-completion` | `6e3ed8d2fc7bc2f74eb3f1a661353d37661b4d89` | `6e3ed8d2fc7bc2f74eb3f1a661353d37661b4d89` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-fetch-shader-addr-fix` | `1fa45bbec1b7a1e6e737521dd1866c00ebcbd56b` | `1fa45bbec1b7a1e6e737521dd1866c00ebcbd56b` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-hang-trace` | `c9b57c4c61d786cf18017e9c7e7fc1b4750c696f` | `c9b57c4c61d786cf18017e9c7e7fc1b4750c696f` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-invalidate-nodrain` | `13433aad73030e740a13d0170a7e182427e99505` | `13433aad73030e740a13d0170a7e182427e99505` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-pipeline-cache` | `0007459eae4688a35b31db3b412db2d7f27ba528` | `0007459eae4688a35b31db3b412db2d7f27ba528` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-pipeline-cache-o2` | `098097857eda810a0a7d938e396e2881bd676a2c` | `098097857eda810a0a7d938e396e2881bd676a2c` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-swapchain-extent-fix` | `096528e2e1b28d126ec86b91ce9e505f9117c4a0` | `096528e2e1b28d126ec86b91ce9e505f9117c4a0` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-switch-diag` | `43951f20baae98ca7d09ca51fd7271a8c705d1e2` | `43951f20baae98ca7d09ca51fd7271a8c705d1e2` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-switch-tls-fix` | `628346e30980fb4be54ebcebfe3fc99c0d1221c1` | `628346e30980fb4be54ebcebfe3fc99c0d1221c1` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-videocore-library` | `8b8deacfc4fd79e2f72aa2e0ba039093cd85cb5e` | `8b8deacfc4fd79e2f72aa2e0ba039093cd85cb5e` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/t8b-videocore-o2` | `32039a128a9b0987f84409efa81901c72e84bf2d` | `32039a128a9b0987f84409efa81901c72e84bf2d` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/upstream-switch-experiment` | `6e87364cd0a55882efdecd843089aee385561dad` | `6e87364cd0a55882efdecd843089aee385561dad` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/video-plane-ab` | `79ec64df8c6f25b9fe25ccefbd7f4a8a700813de` | `79ec64df8c6f25b9fe25ccefbd7f4a8a700813de` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/wave64-reduction-micro-20261124` | `ad9383df2c231990fc1504117efb70aff089872c` | `ad9383df2c231990fc1504117efb70aff089872c` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/windows-bank-aa-20261124` | `d990a1d82c4776c682f4239c12541182052fd273` | `d990a1d82c4776c682f4239c12541182052fd273` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/windows-bank-firstcut-20261124` | `76938fe4e4f4c9042ba601c51781f368127bf38c` | `76938fe4e4f4c9042ba601c51781f368127bf38c` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/windows-d09-fallback-20261124` | `c7ffaabef6ca67cd998b86125b45fb48cc1b9228` | `c7ffaabef6ca67cd998b86125b45fb48cc1b9228` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/windows-f952-d00-prep` | `31113d79e604bc47d9bbe4087b64628bafbb0cf4` | `31113d79e604bc47d9bbe4087b64628bafbb0cf4` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/windows-f952-d00-run` | `193cb144cb8e4e90430f108e701cd856467ec767` | `193cb144cb8e4e90430f108e701cd856467ec767` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/windows-f952-d01-d11-sweep` | `63267d1f5a9e49f3149f163994ab52719a49a27c` | `63267d1f5a9e49f3149f163994ab52719a49a27c` | 0 commits exclusivos respecto a esa misma punta remota |
| `e3/windows-f952-native-r8` | `b0c257a468c4b8d6ee2d977dfe69b3579e7a3f93` | `b0c257a468c4b8d6ee2d977dfe69b3579e7a3f93` | 0 commits exclusivos respecto a esa misma punta remota |

## Directorios atribuibles en `out/`

Rutas relativas a `V:/masseffect/me1-sw2`. No se han recorrido binarios/corpus para estimar tama?o en NTFS. Los `wt-e3-*` est?n detallados arriba; los siguientes son builds, revisiones y evidencias, NO se consideran clones por su nombre.

- `out/e3-bink-ablation-20261124-0530/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-bink-bankfix-20261124-0556/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-bink-handoff-20261124/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-bink-wave64-reviewed-20261124-0625/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-color-glitches/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-combined-f21-review/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-combined-independent-review/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-f952-image-readback/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-f952-linux/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-fastclear-cmake/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-fps-hud-20261124/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-runtime-thread-serialized-review/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-subgroup32-capability-20261124/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t5-ci-audit/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t5-fullcap-png-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t5-generic-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t5-png-v1/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t5-submit-fault-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t5-target1-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t5-terminal-v1/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8-srt-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8-videocore-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-color-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-driver-diag-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-driver-diag-members-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-driver-nro-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-flip001-diag-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-glslang-audit-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-library-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-native-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-nodrain-color-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-nodrain-library-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-pair-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-spans-tests-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-t8b-tlsfix-library-20261123/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-thread-contracts/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-wave64-reduction-micro-20261124/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-windows-bank-20261124-0645/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.
- `out/e3-windows-f952-d00-20261124/` ? conservar; artefactos/evidencia E3, sin criterio de retirada completado.

Dependencias compartidas que E3 usa pero NO reclama como propias: `out/wt-movie-direct` (E1), `out/jobdump/run-20261122-movie`, corpus recompilado, capturas originales, `C:/Users/halco/e2-gcn-windows-20261124` y paquetes f952 de E2. Deben conservarse y coordinarse con sus propietarios. La preparaci?n Windows de E3 es `out/e3-windows-bank-20261124-0645`; contiene ejecutables, captura y volcados pesados ausentes del Git ligero.

## Bancos gr?ficos ?tiles y alcance de la evidencia

Los seis niveles son: implementado; pruebas del componente superadas; revisi?n aceptada; integrado y construido; desplegado; validado en consola. Un PASS de PC no se eleva al sexto nivel.

| Banco / referencias | Evidencia comprobada en PC | Nivel y l?mite Switch/NVK |
|---|---|---|
| Bink corregido `88f51d41`, `out/e3-bink-bankfix-20261124-0556`, ext4 `bankfix-20261124-0556` | 25 recursos completos A/A id?nticos, alias Y/UV real, inicializaci?n capturada, 72 SPIR-V v?lidos y validaci?n Vulkan limpia; negativos rechazan bytes ausentes | Componente y revisi?n #530; no acredita fidelidad PS4 ni correcci?n visual NVK. Conservar v3; v2 no es evidencia v?lida |
| Ablaci?n antigua `ba16d9de` | Control normal divergente antes del arreglo del banco | Evidencia negativa: NO interpretar causalmente ni reutilizar como baseline |
| Wave64 en llvmpipe8 `93ebbb13`, micro `ad9383df` | Flag d09 modifica resultados en8; lowering real publica dos slots donde se leen ocho; sentinel/CPU OR demuestran el fallo local | Solo or?culo local/subgrupo8; NO demuestra fallo de video_core f952 de Switch |
| Consulta `d1f38f3a` | llvmpipe admite rango8?8; required32 no soportado con esa configuraci?n | Evita fingir32 cambiando solo perfil; no es una prueba NVK |
| Windows RTX32 `d990a1d8` y `c7ffaabe`, `out/e3-windows-bank-20261124-0645` | Shader confirma32 y2 subgrupos; OR/ReadLane40=1040; A/A25 recursos; normal frente fallback SOLO d09:25/25 iguales,108 SPIR-V v?lidos,0 errores | Referencia nueva GPU/driver/SO; #533 descarta seguir parcheando EXEC/wave64. No atribuir causalidad solo al tama?o ni afirmar controlar cach? interna NVIDIA |
| f952 real frente or?culo `193cb144`, barrido `63267d1f`, paquetes E2 `a3c415ed`, `out/e3-windows-f952-d00-20261124` | d00..d11:62 recursos completos id?nticos, A/A d11,390 validaciones SPIR-V,0 errores Vulkan (#535) | Componente/revisi?n; descarta diferencia de salidas de traducci?n en esa captura/RTX32. Falta coherencia/barreras/lifetime y repetici?n en NVK real |
| Vistas nativas `b0c257a4` sobre el mismo banco | R8_UINT/R8G8_UINT frente RGBA32_UINT:62/62 id?nticos,222 validaciones SPIR-V,0 errores (#536) | Solo RTX; no valida pol?ticas de layout, memoria/driver NVK ni replay en consola |
| SubmitGfx/fullcap f952: `out/e3-t5-fullcap-png-20261123`, `out/e3-f952-linux`, ext4 `e3-t5-f952-20261123` | Capturas completas, adaptadores, targets y PNGs de diagn?stico; revisar informes/manifiestos antes de elegir variante; intentos fallidos quedan conservados | Prototipo PC. No sustituye validaci?n visual en consola; clone upstream tiene cambios locales que deben conservarse |
| O2 `32039a12`, drain `6e3ed8d2`, dirty scanner `90f6e6f8` y composici?n E2 `4c3aa21d` | Auditor?as/contratos/paridad de replay documentados; bibliotecas conservadas | Integrados en06 por E2. #537 valida1080p/mando en consola, pero06 reproduce OOM y Bink verde; NO versi?n estable ni prueba de GC |
| HUD `5cee2930`, `out/e3-fps-hud-20261124`, ext4 `e3-t8-fps-hud-20261124` | Harness Vulkan de overlay con validaci?n y PNGs; backend ISA auditado (#540) | Componente/revisi?n; integrado/construido en07 (#542), sin inferir validaci?n del HUD en consola |
| Revisi?n GC E4 y #5047 | Revisi?n est?tica y evidencias separadas; #541 acepta barreras force_general | GC no cuenta como funcional hasta validaci?n con presupuesto reducido y posterior NVK/Switch. Sin promoci?n por mera compilaci?n |

No hay una prueba GPU/QEMU/FTP exclusiva de E3 reservada en esta tarea. Se inspeccionan procesos existentes y se informa abajo; no se abortan pruebas de otros agentes.

## Directorios ext4 `/home/icasula/e3-*`

Tama?o asignado `du -sk` en KiB, observado en esta tarea. Ning?n directorio de primer nivel de esta lista es repositorio Git; se detallan los repositorios internos despu?s. La falta de Git NO prueba que no haya trabajo exclusivo: todos estos builds/snapshots y evidencias quedan conservados.

| Directorio | KiB asignados | Clasificaci?n |
|---|---|---|
| `/home/icasula/e3-bink-diag-20261124` | 4286436 | bancos Bink, m?dulos, capturas, volcados y repositorio experimental interno; conservar |
| `/home/icasula/e3-review348aa34a-20261124-0905` | 17812 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t5-f952-20261123` | 9234356 | clone upstream interno, builds, adaptadores fullcap, captura original; conservar |
| `/home/icasula/e3-t8-fps-hud-20261124` | 2268 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8-srt-parity-20261123` | 311116 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8-videocore-20261123` | 829532 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-cache-after-drain-v1-20261124` | 785580 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-cache-harden-v1-20261124` | 214892 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-cache-harden-v2-20261124` | 250596 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-cache-harden-v3-20261124` | 251276 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-cache-harden-v4-20261124` | 251276 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-cache-harden-v5-20261124` | 557232 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-cache-profile-v1-20261124` | 252188 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-check-20261123` | 1644 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-check-v2-20261123` | 408800 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v1-20261124` | 1604 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v10-20261124` | 4703000 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v2-20261124` | 3916 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v3-20261124` | 4668 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v4-20261124` | 4656 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v5-20261124` | 204888 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v6-20261124` | 204920 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v7-20261124` | 204916 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v8-20261124` | 204916 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-dirty-scanner-v9-20261124` | 4489812 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-drain-v1-20261124` | 313052 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-drain-v2-20261124` | 2128 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-drain-v3-20261124` | 662960 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-driver-diag-20261123` | 342236 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-driver-diag-members-20261123` | 512572 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-driver-diag-v2-20261123` | 496908 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-driver-nro-20261123` | 491348 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-driver-nro-compile-attempt1-20261123` | 253780 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-extentfix-20261123` | 133776 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-extentfix-v2-20261123` | 133764 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-extentfix-v3-20261123` | 133764 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-extentfix-v4-20261123` | 591676 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-fetchfix-20261123` | 411264 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-flip001-diag-20261123` | 37912 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-hangtrace-20261123` | 425896 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-library-20261123` | 420768 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-library-before-driver-20261123` | 420768 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-library-before-indexfix-20261123` | 420604 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-library-before-metadata-alignment-20261123` | 420476 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-library-before-videoout-copy-20261123` | 420668 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-library-before-zeroframe-20261123` | 420668 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-library-link-attempt1-20261123` | 352208 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-native-20261123` | 180660 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-nodrain-library-20261123` | 423172 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-nodrain-native-20261123` | 170184 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-o2-20261123` | 171632 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-o2-v2-20261123` | 434512 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-pair-20261123` | 162768 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-pipeline-cache-20261123` | 3832 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-pipeline-cache-o2-v1-20261124` | 520308 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-pipeline-cache-o2-v2-20261124` | 520952 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-pipeline-cache-v2-20261123` | 142176 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-pipeline-cache-v3-20261123` | 457488 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-pipeline-cache-v4-20261123` | 520344 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-spans-tests-20261123` | 2056 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-tlsfix-20261123` | 400236 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-tlsfix-audit-20261123` | 736 | build/snapshot/evidencias sin Git propio; conservar |
| `/home/icasula/e3-t8b-tlsfix-library-20261123` | 422940 | build/snapshot/evidencias sin Git propio; conservar |

## Repositorios/clones internos y cambios exclusivos

- `/home/icasula/e3-bink-diag-20261124/experiment-20261124-0519`: repositorio experimental de diagn?sticos, rama existente `e3/windows-d09-fallback-20261124`, HEAD previo a este inventario `c7ffaabef6ca67cd998b86125b45fb48cc1b9228`, limpio antes de escribir este documento. La punta remota coincide. Se a?ade exclusivamente este inventario al publicar.
- `/home/icasula/e3-t5-f952-20261123/upstream`: clone shadPS4, HEAD detached `f952ac205b8b31f52e47c37a15e0b22b9558f2aa`. **NO limpio**: `src/common/elf_info.h`, `externals/vulkan-loader` y subm?dulo `externals/mesa-kosmickrisp` modificados. No se atribuye fecha/autor de esos cambios solo por el nombre; no se revierte, elimina ni declara upstream pr?stino. Las comparaciones publicadas tienen sus manifiestos propios. Falta respaldo separado de estos cambios y de los subm?dulos antes de cualquier retirada.
- `.../ablation-20261124-0530/oracle-src` es snapshot de fuentes del or?culo, no repositorio Git interno detectado; archivo hist?rico y511 hashes protegidos. El clon Windows511 de E2 no es de E3.
- Los builds ext4 auxiliares sin `.git` no tienen concepto de ?limpio? verificable con status; pueden contener binarios/overlays exclusivos. No se proponen para borrar sin comparaci?n y respaldo espec?fico.

### Subdirectorios del banco Bink (evidencias originales; conservar)
- `ablation-20261124-0530/`
- `bankfix-20261124-0556/`
- `comparison-20261124-0505/`
- `dumps/`
- `experiment-20261124-0519/`
- `micro-any-20261124/`
- `run/`
- `run-allwg/`
- `run-diag-lds/`
- `run-diag3/`
- `run-fix-test/`
- `run-lds-dump/`
- `run-lds-test/`
- `run-nearest-test/`
- `run2/`
- `subgroup32-capability-20261124/`
- `wave64-reviewed-20261124-0625/`
- `windows32-micro-20261124/`
- `xdg/`
- `xdg-allwg/`
- `xdg-fix/`
- `xdg-lds/`
- `xdg-lds-dump/`

### Subdirectorios f952/fullcap (builds, overlays y capturas; conservar)
- `adapter/`
- `adapter-tu-v1/`
- `adapter-tu-v10/`
- `adapter-tu-v11/`
- `adapter-tu-v12/`
- `adapter-tu-v13/`
- `adapter-tu-v14/`
- `adapter-tu-v15/`
- `adapter-tu-v2/`
- `adapter-tu-v3/`
- `adapter-tu-v4/`
- `adapter-tu-v5/`
- `adapter-tu-v6/`
- `adapter-tu-v7/`
- `adapter-tu-v8/`
- `adapter-tu-v9/`
- `build/`
- `capture/`
- `fullcap-link-v1/`
- `fullcap-run-v10/`
- `fullcap-run-v11/`
- `fullcap-run-v12/`
- `fullcap-run-v13/`
- `fullcap-run-v14/`
- `fullcap-run-v15/`
- `fullcap-run-v16/`
- `fullcap-run-v2/`
- `fullcap-run-v3/`
- `fullcap-run-v4/`
- `fullcap-run-v5/`
- `fullcap-run-v6/`
- `fullcap-run-v7/`
- `fullcap-run-v8/`
- `fullcap-run-v9/`
- `generic-001-v1/`
- `generic-1686-v1/`
- `generic-user-data-001/`
- `generic-user-data-1686/`
- `low-prefix-audit-v1/`
- `metadata-api-build-v1/`
- `metadata-fullcap-link-v1/`
- `metadata-fullcap-link-v10/`
- `metadata-fullcap-link-v11/`
- `metadata-fullcap-link-v12/`
- `metadata-fullcap-link-v2/`
- `metadata-fullcap-link-v3/`
- `metadata-fullcap-link-v4/`
- `metadata-fullcap-link-v5/`
- `metadata-fullcap-link-v6/`
- `metadata-fullcap-link-v7/`
- `metadata-fullcap-link-v8/`
- `metadata-fullcap-link-v9/`
- `submit-fault-v1/`
- `submit-fault-v2/`
- `upstream/`
- `user-data/`

## Procesos y reservas

- Detectado **PID413**, `Xvfb :99`, cwd `/home/icasula/e3-bink-diag-20261124/comparison-20261124-0505/width-2048-v2`. Es el servidor gr?fico auxiliar antiguo, no una prueba GPU activa. Permanece en marcha: no se detiene en este inventario; antes de retirarlo debe comprobarse que no tenga clientes/dependencias ajenos. Su mera existencia no reserva GPU.
- No se detectaron otros procesos de c?lculo E3 por cwd/comando bajo `/home/icasula/e3-*` y `out/e3-*`. No hay procesos E3 de QEMU, tests de Vulkan ni FTP lanzados por esta tarea. No se toca el QEMU de E1/E2.
- No hay estado ?esperando? de una prueba E3 ni PID de prueba pendiente. Las reservas oficiales deben consolidarse en el estado can?nico por E2; no se infieren de procesos de otros agentes.

## Bundles existentes comprobados (sin borrar nada)

Se comprueban ?nicamente bundles de entregas E3 conocidos. `bundle verify` acredita legibilidad/prerrequisitos del archivo, no copia de volcados, modificaciones sin commit ni equivalencia de ramas integradas. Ning?n resultado autoriza retirada autom?tica.

- `/mnt/v/masseffect/me1-sw2/out/e3-bink-wave64-reviewed-20261124-0625/publication.bundle`: VERIFY PASS.
- `/mnt/v/masseffect/me1-sw2/out/e3-wave64-reduction-micro-20261124/publication.bundle`: VERIFY PASS.
- `/mnt/v/masseffect/me1-sw2/out/e3-subgroup32-capability-20261124/publication.bundle`: VERIFY PASS.
- `/mnt/v/masseffect/me1-sw2/out/e3-subgroup32-capability-20261124/publication-final.bundle`: VERIFY PASS.
- `/mnt/v/masseffect/me1-sw2/out/e3-windows-bank-20261124-0645/publication.bundle`: VERIFY PASS.
- `/mnt/v/masseffect/me1-sw2/out/e3-windows-bank-20261124-0645/aa-publication.bundle`: VERIFY PASS.
- `/mnt/v/masseffect/me1-sw2/out/e3-windows-bank-20261124-0645/d09-publication.bundle`: VERIFY PASS.

## Lo pendiente antes de limpiar

E2 debe consolidar estado y dependencias de bibliotecas/recetas de07/08, comprobar equivalencia de cualquier cherry-pick/squash, respaldar cambios de upstream/subm?dulos y material exclusivo sin Git, y verificar bundle que cubra **cada** rama/worktree elegido. No se borran evidencias/corpus. No se propone borrar ninguna rama remota; toda lista futura de remotas necesita aprobaci?n en bloque. Los builds duplicados son solo candidatos a an?lisis de equivalencia, no candidatos de borrado certificados.
