# Revisión solo lectura: multicore y GC — 24-11-2026

Estado: revisión de código y artefactos, **sin builds ni ejecuciones** (QEMU, GPU o hardware).
No se ha modificado el repositorio ni `/home/icasula/e4-buffer-gc`; este fichero es la única
escritura. Extractos temporales para lectura (fuera del repo):
`C:\Users\halco\AppData\Local\RelevoHost\data\tmp\rev591` (git archive 591a7b98),
`...\tmp\rev348` (348aa34a), scripts de auditoría `...\tmp\tso_audit*.py`.

## 0. Alcance, fuentes y límites

| Ámbito | Fuente revisada |
|---|---|
| Composición nativa 1 núcleo | `origin/e1/t8-native-1core-compose` 591a7b98 (base 1227c8e7) |
| Optimización de despertares | `origin/e1/t8-native-wake-opt` 348aa34a (delta exacto sobre 591a7b98) |
| GC R1 publicado | `origin/e3/t8b-gc-r1-host-20261124` 43b63ce7 + `docs/reports/20261124-gc-r1-host-cut.md` |
| Fuente generada R1 | `/home/icasula/e3-gc-r1-20261124-1205/src/video_core/...` (salida final citada en el informe) |
| Diff posterior de E3 (no publicado) | `/home/icasula/e4-buffer-gc`: `scripts/t8_buffer_gc_overlay.py`, `scripts/t8_gc_r1_host_test.py` modificados; nuevos `renderer/switch_videocore/include/video_core/buffer_cache/t8_gc_readback_callback.h`, `tests/t8_gc_callback_asan.cpp` |
| Upstream f952 | `/home/icasula/e3-t5-f952-20261123/upstream/src/` (árbol usado por la receta) |
| Diseño R2/R3 | 8fe8553 `docs/design/20261124-gc-r2-r3-v2.md` |
| Logs consola | `out/console/crash-20261124-08-extra/t8-upstream.log`, `out/console/crash-20261124-08/*` |

Límites:
- La auditoría TSO se hizo sobre `out/lift-elf` (465 `code_*.s`); **no se verificó** que sea
  el mismo corpus de 466 bloques de 591a7b98.
- Comportamiento de Horizon (sin time-slicing entre hilos de igual prioridad salvo núcleo 3 /
  prioridad 59) se usa como premisa; conviene confirmarlo con un micro-test de dos hilos.
- Los números de línea de la fuente generada son de esa copia concreta.

## 0.1 Evidencia nueva (cambia prioridades)

- `crash-20261124-08-extra/t8-upstream.log`: 116.040 B, SHA256
  `1fe5e458e5368efb9d5afa4dc9455c33677ac158a6e42e95277f6714797ebc18` **verificado**.
  - Línea 658 (final): `[shadPS4:GpuCommandProcessor] buffer.cpp:89 Create: Assertion Failed!
    Failed allocating buffer with error ErrorOutOfDeviceMemory` a las 11:29:39.524
    (inicio 11:21:41, ~8 min).
  - Línea 42: `Extension VK_EXT_memory_budget unavailable` → `CanReportMemoryUsage()` falso;
    el disparo de GC depende solo de la contabilidad interna `total_used_memory`.
- **Pendiente de confirmar** que es la misma ejecución que
  `crash-20261124-08/08-ME1-videocore-force-general.log` (ambos descargados 11:30–11:31;
  el log del juego no contiene el assert porque va al log del backend). Si se confirma,
  08 es el mismo OOM VMA conocido de 06.
- `08-ME1-videocore-force-general.log`: 8 `T8B_DIRTY_FLIP`, `bytes_hashed=576897024` (7) /
  `577249280` (1). Periodo entre `SubmitFlip` 0x88b–0x892 por `t_ms`: 291, 316, 317, 318,
  278, 287, 285 ms (~3,3 FPS). **Dimensionamiento, no causa**: a 3–5 GB/s de XXH3 en el A78C
  el escaneo costaría 115–190 ms/flip; el rendimiento real de XXH3 en hardware no está medido.

---

## 1. Multicore (desde 591a7b98)

### 1.1 Hilos existentes frente a paralelismo efectivo: qué serializa hoy

| # | Mecanismo | Ubicación | Efecto |
|---|---|---|---|
| S1 | Máscara de 1 bit para todo hilo guest y el main nativo | `lift_threads.c:311-317` (cálculo), `:698-706` (launch), `:795-800` (main) | Un único núcleo ejecuta código guest. |
| S2 | Política Horizon, todos a prioridad 0x2C | `lift_threads.c:703`, `:799` | En Switch los cambios de hilo solo ocurren en bloqueos/cesiones. En QEMU (`taskset -c N`, CFS) hay apropiación en cualquier punto: la puerta c78e023a probó **más** intercalados que Switch, pero ni paralelismo ni orden de memoria débil. |
| S3 | **`bridge_lock` tomado en cada HLE no rápido** | `lift_dispatch.c:307` llama `lift_vc_bridge_capture_submit`, que hace `LOCK()` **antes** de filtrar por nombre (`lift_videocore_bridge.c:97-101`) | El mismo lock se mantiene durante `submit_locked` → `lift_vc_submit_gfx` (`:41`) y en `bridge_sink`/present (`:113-119`). Cualquier HLE de cualquier hilo espera al frame GPU completo. También con 1 núcleo impide que otros hilos progresen mientras el render espera a la GPU. |
| S4 | `api_mutex` del backend | `renderer/switch_videocore/abi/backend.cpp:115-117` (`invoke`), `:259-264` (`lift_vc_invalidate_memory`) | Retenido en `submit_gfx` con `drain()` por DCB (`:241`) y en present. `lift_vc_invalidate_checked` lo alcanza desde memmove/memset rápidos (`lift_fast_libc.c:18,25`), HLE memcpy/memset (`lift_dispatch.c:336-341`), FIOS read y munmap. |
| S5 | GPU síncrona | `backend.cpp:241` `c.gpu->SubmitGfx(...); c.drain();` | La CPU espera a la GPU en cada DCB. El trabajo de CPU del render corre en `shadPS4:GpuCommandProcessor` (log 08-extra), sin afinidad conocida. |
| S6 | Bombeo PM4 único | `lift_pm4_queue.c:66-120`; `me1_yield` nativo lo invoca (`lift_threads.c:366`) | Cualquier hilo guest puede quedar bombeando; dentro espera WAIT_REG_MEM hasta 50/2000 ms con `me1_yield` (`:87-100`). |
| S7 | Locks globales de servicio | `libc_shims.c:101-107` (`fios/sync/evf/rng/format/bare_eq/alloc`), `lift_heap.c:24`, `lift_threads.c:71-72` | Un único `sync_lock` para todos los mutex/cond guest; `thread_lock` en cada `me1_key_get/set` (`lift_threads.c:484-485`), `has_runnable_other` y `sema_snapshot_priority` (`:519-525`). |

Lo que se rompería al retirar S1: bloqueantes 1–4 de §1.2 (corrección). Al retirar solo S1
sin tocar S3–S5, el paralelismo efectivo seguiría muy limitado.

### 1.2 Bloqueantes priorizados (C = corrección, O = optimización)

#### B1 — C — TSO incompleto en el código traducido

Hallazgo (auditoría estática de `out/lift-elf`, scripts `tso_audit3.py`/`tso_audit4.py`):
- Ordenados: 3.073.603 accesos guest (`ldapr`/`stlr` si no cruza 16 B; `ldr`+`dmb ishld` /
  `dmb ish`+`str` si cruza). Atómicos `ldaddal/swpal/casal/caspal`; MFENCE→`dmb ish`,
  SFENCE→`dmb ishst`.
- **Sin orden**: 1.977.545 sitios estáticos:
  - pila implícita x26/RSP: 844.673 + 74.160 (+26.248 vectoriales);
  - **base RBP (x25): 513.234 GPR + 115.060 vectoriales**;
  - vectoriales no pila: 359.761 + 42.518 (absolutos);
  - `REP MOVS/STOS` (p. ej. `code_018.s:73295`, `code_123.s:33616`, `code_357.s:60347`).
- Pila/vectorial/cadenas equivalen a los valores por defecto de FEX. **La heurística RBP es
  propia**: RBP se asigna 47.676 veces desde RSP, pero 165 desde `[mem]`, 153 por `LEA`, ~80
  desde otros registros (RDX 26, R15 11, RBX 8, RSI 7, RCX 6…). En esas funciones RBP es
  puntero de datos y un `MOV [RBP+x],flag` publica sin release.
- Ejemplos: `code_000.s:7444` (`MOV ESI,[RBP+0xfffffea8]` → `ldr w23,[x28,x16]`),
  `code_000.s:55775` (`VMOVUPS X0,[+0x1ceca9d]` → `ldr q0,[x28,x16]`).
- Accesos que cruzan 16 B pueden partirse (documentado en `tools/rewrite_acquire_release.py`).

Cambio mínimo: en el generador, tratar `[RBP+x]` como pila solo si el prólogo establece
`MOV RBP,RSP` y RBP no se reasigna en la función; resto con TSO.

Prueba: (1) recuento del auditor antes/después (sitios RBP no-frame = 0); (2) litmus MP en
**hardware ARM** (Switch 2) con la forma traducida: escritor publica datos + flag por `[RBP+x]`
en una función con RBP de datos, lector `ldapr` del flag y lee datos; 0 observaciones de flag
nuevo con datos viejos en ≥10⁹ iteraciones. QEMU sobre host x86 no vale: el host es TSO y
oculta barreras ausentes.

#### B2 — C — Par clave/destino de la caché indirecta compartida

Ubicación: `runtime/bare/dispatch_guest.S:58` (`ldp x2,x16,[x17]`), `:101` (`stp x3,x16,[x4]`),
tabla global `recomp_indirect_cache` (`:29-31`). La atomicidad de copia única del par de 16 B
no está probada en este hardware (ya reconocido en
`docs/reports/native-1core-compose-20261124/README.md:90-97`). Lectura rota (clave nueva,
destino viejo) → salto a función incorrecta.

Cambio mínimo: caché por hilo en TLS (64 KiB × hilo; mismo acceso local-exec que
`lift_quota_left`) **o** protocolo seqlock: escritor `str` clave=0, `stlr` destino, `stlr`
clave; lector `ldar` clave, `ldr` destino, `dmb ishld`, relectura de clave y comparación.

Prueba: en Switch 2, dos escritores alternando dos claves con el mismo cubo
(`(k ^ k>>12) & 4095` igual) y N lectores validando la coherencia del par; 0 pares
incoherentes en ≥10⁹ lecturas. Opcional: leer `ID_AA64MMFR2_EL1.AT` si Horizon lo permite.

#### B3 — C — Etiquetas EOP/RELEASE_MEM/WRITE_DATA sin release y partibles

Ubicación: `runtime/bare/gnm/gnm_driver.c:237-245` (`put_label`: dos stores `u32` planos para
`data_sel` 2/3/4), `:297-302` (`WRITE_DATA` bucle plano). El guest sondea con `ldapr` de 64 bits:
puede ver lo nuevo con hi viejo (incluidas marcas de tiempo) y no hay synchronizes-with con
las escrituras previas del render (la lectura de `WAIT_REG_MEM` en `lift_pm4_queue.c:55` sí
es acquire; la escritura no es release).

Cambio mínimo: `__atomic_store_n` de 64 bits (o 32 para `data_sel` 1) con `__ATOMIC_RELEASE`;
en `WRITE_DATA`, release al menos en el último dword (o en todos).

Prueba: guest sintético que sondea una etiqueta de 64 bits con lo≠hi mientras otro núcleo
ejecuta EOP en bucle; 0 valores rotos; y MP datos→etiqueta con lector en otro núcleo.

#### B4 — C — HLE sin lock de servicio

Ubicación: `libc_shims.c:3319-3334` (`service_lock` devuelve 0 para lo no listado);
`libc_shims.c:1271-1273` (`me1_gnm_dispatch` sin lock); globales del driver en
`gnm_driver.c:75-101`, `:413-440` (`st_submits`, `pm4_ring`, `pm4_ring_len`, `vo_*`).
Con un núcleo en Switch solo hay riesgo si un hilo se bloquea dentro del HLE (p. ej. el
bombeo PM4 con `me1_yield`); con CFS en QEMU o con dos núcleos, en cualquier punto.

Cambio mínimo: lock de captura (rango SERVICE) para todo HLE no bloqueante, no listado y no
declarado reentrante (lista blanca explícita de funciones puras: str*/mem*/math); como mínimo,
`gnm_lock` alrededor de `me1_gnm_dispatch`.

Prueba: comprobador de dueño único por servicio (CAS de tid a la entrada, abortar si otro tid
está dentro), activo en QEMU `taskset -c 0,1` y en Switch durante la puerta completa.

#### B5 — O (bloquea la ganancia, no la corrección) — S3 y S4

Cambio mínimo:
- `lift_videocore_bridge.c:97-101`: comprobar `lift_vc_active` (atómico) y el nombre/flag
  **antes** de `LOCK()`. No toca estado compartido. Útil ya con 1 núcleo.
- `lift_vc_invalidate_memory` (`backend.cpp:259-264`): encolar rangos en una lista con lock
  corto y aplicarlos al inicio del siguiente `submit_gfx`/`present` bajo `api_mutex`. Es seguro:
  una escritura durante el submit N se re-sube en N+1; las anteriores al inicio de N se aplican
  antes de N.

Prueba: contador de `try_lock` fallidos y tiempo bloqueado de hilos no-render por frame en
`bridge_lock`/`api_mutex`, antes/después; regresiones Bink y dirty (invalidaciones aplicadas
antes del submit siguiente).

#### B6 — O — Contención en TLS guest y servicios

- `me1_key_get/set` (`lift_threads.c:483-485`): fila `g_tls_values[slot]` escrita solo por su
  dueño (la limpia `me1_thread_create` antes de publicar el hilo) → lectura/escritura sin lock;
  `g_key_next` atómico.
- `sync_lock` único para todos los mutex/cond guest: fragmentar por handle cuando haya datos de
  contención.

#### Notas sin bloqueo

- `g_current_idx`, `lift_preemptive_mode`, `lift_quota_left`, `lift_native_spin_left`,
  contexto guest (`guest_context.c`, `guest_context.S`) ya son TLS. `g_hle_depth` es TLS
  (`lift_threads.c:176`); solo indexa la fila del hilo actual en nativo. Correcto.
- `me1_yield`/`me1_switch_to` vuelven antes de `ctx_switch` en modo nativo
  (`lift_threads.c:366`, `:387`): no hay doble ejecución por fibras.
- `native_join_result` (`:228-261`): la reserva de join es correcta; el primer join retiene
  `native_joining` y reaplicar en otra generación lo limpia `me1_thread_create`.
- `sema_snapshot_priority` (`:519-525`): la prioridad se fija al encolar (instantánea, por
  diseño); no anida thread/sema. Correcto.
- `recomp_lookup_guest`: búsqueda binaria de solo lectura.
- Heap (`lift_heap.c`) protegido por `g_heap_lock`.

### 1.3 Primer experimento de dos núcleos

#### 2C-0 (recomendado primero): «1 núcleo guest + 1 núcleo de render»

Delta mínimo:
1. B5 (filtro antes de `bridge_lock`).
2. Fijar a un segundo núcleo `shadPS4:GpuCommandProcessor`,
   `shadPS4:GpuSchedPriorityPendingOpsRunner` y el worker de audio (`lift_audio_sw2.c`),
   p. ej. en el hook de nombre de hilo o con `svcSetThreadCoreMask` tras crearlos.
   Antes, registrar con `svcGetThreadCoreMask`/`svcGetThreadPriority` dónde caen hoy: si
   comparten el núcleo guest a 0x2C compiten con los hilos guest.

Mantener serializado: todo el código guest (máscara de 1 bit), el bombeo PM4, `bridge_lock`
en submit/present y `api_mutex`. Conserva todas las garantías del código guest de 1 núcleo.

Qué mide: la ganancia por solapar la CPU del render con la CPU guest. Si no mejora FPS,
el multicore guest (2C-1) tampoco es la palanca para menús.

#### 2C-1: dos ejecutores guest reales (solo tras B1–B4)

Delta: `native_core_mask` con 2 bits del `process_mask` (`lift_threads.c:316`), nada más.

Pruebas:
- **Pérdida de despertares**: `tests/native_waits`, `tests/native_guest/sema_contract.c`,
  `double_join_round`, con `taskset -c 0,1` (lógica) y en Switch (orden de memoria), más
  watchdog del wait-graph: waiter con predicado ya verdadero durante >100 ms = fallo.
- **Doble ejecución**: campo atómico `running_tid` por slot y en `LiftGuestContext`;
  CAS en `me1_threads_bind_current` / `lift_guest_context_activate`, abortar si ya tiene dueño.
- **Starvation**: contadores de progreso por hilo (bloques y HLE por segundo); fallo si un hilo
  ejecutable pasa >2 s sin progreso mientras otro gira en `native_pause`.
- **Diferencias de estado guest** (no determinista: comparar semántica, no bytes):
  1C frente a 2C con la misma entrada: secuencia de hitos (IME abrir/cerrar, `endstatus`),
  traza HLE por hilo con sondeos colapsados, hash por hilo de las lecturas FIOS, nº de flips en
  ventana fija; más los litmus de B1–B3 en hardware.

### 1.4 348aa34a: ¿semántica o solo scheduling?

Delta revisado: `runtime/bare/libc_shims.c`, `runtime/switch/source/lift_sync.{c,h}`,
`runtime/switch/source/lift_threads.c`.

1. **Dominios con shards** (`LiftWakeDomain`, 64 shards por clave): **conservan la semántica**.
   Escrituras de estado revisadas en `libc_shims.c` (348aa34a): creación `:409-412`,
   destrucción `:3149` (`notify_all`, porque el cond vigila la generación de su mutex),
   lock `:3175-3182`, unlock `:3187` (`notify(h)`), signal/broadcast `:3197-3198`,
   release en CondWait `:3216`, re-adquisición `:3244` (sin waiters que despertar);
   EVF `:2440-2477` (Set/Cancel/Delete notifican la clave; Clear no lo necesita).
   Semáforos y ciclo de vida de hilos: cada notificación usa la clave que espera el waiter;
   `ready[]` se lee y escribe bajo el lock del dominio. Los waiters re-evalúan predicado y
   generación. **Riesgo nuevo latente**: antes cualquier difusión despertaba a todos y ocultaba
   una notificación ausente; ahora sería un despertar perdido.
   Prueba: por cada transición de estado, un test con un único objeto en su shard que verifique
   que el waiter despierta sin otro tráfico.
2. **Yield-before-sleep** (`native_pause` + `native_other_runnable`, contadores
   `lift_guest_live/blocked`): **solo scheduling, pero observable**. `lift_guest_blocked` solo
   cuenta esperas en `lift_cond_wait_ns`; los hilos en `threadWaitForExit`, `svcSleepThread`/
   usleep, contención de `LiftMutex` o espera de GPU cuentan como ejecutables → se cede-gira
   31/32 rondas en vez de dormir. Con 1 núcleo puede robar CPU a CP/audio si comparten núcleo.

**A/B que falta** (los dos factores están mezclados en un commit):
- Diseño 2×2 (shards on/off × cesión on/off) con conmutadores de ejecución (host) u objetos que
  solo difieran en `lift_threads.o`/`libc_shims.o` (Switch), auditados por hash como en la
  composición.
- Equivalencia obligatoria: mismo ELF/imagen, corpus de 466 bloques (hash), mismo arnés/argv,
  misma entrada, **mismo modo de contrapresión** (paced; 32d47042 muestra 3 frente a 193 flips en
  30 s solo por pacing), `taskset` a la misma CPU, sin QEMU competidor.
- ≥5 ejecuciones por brazo intercaladas ABAB.
- Métricas: flips/1200 s, tiempo a IME, bloques/s por hilo, `lift_native_yields/sleeps`,
  difusiones y despertares espurios por dominio (añadir contador «despertado con predicado
  falso»), stalls del wait-graph.
- Promoción solo sin regresión de hitos y con IC de la mejora que excluya 0.

---

## 2. GC

### 2.1 Publicado (43b63ce) frente a diff posterior de E3

- Publicado: callback con capturas por valor (`buffer_cache.cpp:150-166` generado),
  `DeferOperation(std::move)` (`:168`), `Finish+PopPendingOperations` al final del lote solo si
  hubo borrados (`:935-943`).
- Diff E3 (sin publicar): callback vía `T8Gc::MakeDeferredReadback` (escritor/unmark/observador
  inyectados); `Finish()`+`PopPendingOperations()` **por víctima** tras `DeleteBuffer` y se
  elimina el del final; GPU sin ASan; test ASan aparte del factory sin MemoryManager; aserciones
  de callbacks no vacíos y `wraps>0` por offsets decrecientes; comparación de `present-1.rgba`.

### 2.2 R1: ¿el orden Finish→Pop por víctima garantiza la vida del staging?

Para `pending_ops`, **sí**:
`Finish` (`vk_scheduler.cpp:105-111`) hace `SubmitExecution` (cuyo Pop final, `:201`, ocurre con
el tick aún no libre) y luego `Wait(presubmit_tick)`. El segundo Pop (`:122-129`) ejecuta en FIFO
el callback de la víctima y su `erase` (ambos con tick ≤ T) antes del siguiente
`download_buffer.Map`. Ticks monótonos ⇒ no hay bloqueo de cabeza.

**No es suficiente** por:

1. **Descargas async de texturas comparten `download_buffer`** y su callback va por
   `DeferPriorityOperation` en otro hilo: `texture_cache.cpp:1210-1251` (async `:1247`),
   llamada async desde el GC de imágenes bajo presión (`:1019`). `OnSubmit` ejecuta el GC de
   texturas justo antes del de buffers (`vk_rasterizer.cpp:406-414`). `PopPendingOperations` no
   consume `priority_pending_ops` (`vk_scheduler.cpp:204-228`), y `WaitPendingOperations`
   (`buffer.cpp:242-256` f952) solo espera GPU. Un wrap de víctima puede sobrescribir bytes que el
   hilo prioritario aún no ha copiado. Además ese hilo escribe memoria guest en paralelo con
   guest y CP, y sin orden respecto a las etiquetas EOP.
2. **Memoria no coherente**: `StreamBuffer::Commit` invalida al grabar
   (`buffer.cpp:211-219`, `vmaInvalidateAllocation` antes de que la GPU escriba) y el callback lee
   `download` sin reinvalidar. Si `download_buffer.is_coherent` es falso en NVK, el callback lee
   caché vieja. Registrar `is_coherent` al arrancar; si es falso, invalidar en el callback tras
   la finalización GPU. Mismo problema en la descarga síncrona de texturas.
3. **Llamadas intermedias**: `Map` → `WaitPendingOperations` → `Scheduler::Wait` → `Flush` →
   `SubmitExecution` ejecuta callbacks a mitad de `DownloadBufferMemory` (hoy inocuo: corren
   `erase` de otros buffers y readbacks anteriores). Los callbacks corren con
   `pending_ops_mutex` tomado (`:123`) y `DeferOperation` lo toma (`vk_scheduler.h:412-415`):
   un callback que difiera provoca interbloqueo; el rollback R2/R3 no debe diferir desde un
   callback.
4. **Ventana CPU**: durante `Finish` (hilo CP bloqueado) los hilos guest siguen corriendo,
   también con 1 núcleo. El callback puede pisar escrituras CPU posteriores a la grabación con
   datos GPU anteriores (TryWriteBacking del rango completo de copias). Definir política (la
   escritura CPU posterior gana) y saltar páginas marcadas CPU-modified desde la grabación.
5. **`MarkRegionAsCpuModified` antes de que lleguen los datos** (`buffer_cache.cpp:930`): con el
   orden de E3 no hay subidas entre Mark y Pop, pero cualquier alternativa que difiera más allá
   del GC debe mover el Mark al callback (si no, una subida intermedia lee memoria guest vieja).
6. **Teardown**: el callback captura `memory_tracker_ptr` y `download` (miembros de
   `BufferCache`). Garantizar `pending_ops` vacío antes de destruir el rasterizer
   (`backend.cpp:102`, orden de `~Context`).
7. **Coste**: con `T8_FORCE_BUFFER_GC` hasta 64 `Finish` por GC, también en víctimas sin
   descarga (`total_size_bytes==0`).

**Huecos del criterio de prueba en el diff de E3**:
- `present-1.rgba` no compara los bytes GPU-dirty recuperados.
- El wrap se infiere por offsets decrecientes; no se fuerza dentro del mismo lote ni se controla
  la descarga de texturas que también mueve el anillo.
- Falta control negativo: el orden publicado (final de lote) debe **fallar**.

Prueba propuesta:
- Build de test con `DownloadBufferSize` reducido (p. ej. 256 KiB) o `Map` ficticio que deje el
  offset cerca del final, para que la víctima 2 dé la vuelta sobre la 1 en el mismo
  `RunGarbageCollector`.
- Relleno GPU (fill/compute) con patrón conocido distinto del contenido guest; forzar
  expulsión; tras Pop, comparar byte a byte los rangos guest con el patrón y comprobar estado
  del tracker (no GPU-modified).
- Variante con descarga async de textura en vuelo (GC de texturas presionado).
- Control negativo con el orden 43b63ce: debe detectar corrupción.
- Mantener el test ASan del factory. Nota: comprobar que su compilación no recibe `-DNDEBUG`
  (hoy no: usa `-O1 -g`).

**Alternativas menos serializantes**:
- **B (mínima)**: `Finish+Pop` solo antes de un `Map` que vaya a dar la vuelta. Requiere
  `StreamBuffer::WouldWrap(size)` y separar «calcular tamaño» de «grabar» en
  `DownloadBufferMemory`. En ese punto drenar también las operaciones prioritarias (esperar a
  que el hilo prioritario procese hasta el tick). Mantener `Finish+Pop` al final del lote.
  De ~64 a ~1–2 `Finish` por GC.
- **A (correcta)**: liberar staging de descarga por **consumo CPU**, no por tick GPU. Cada
  callback (normal o prioritario) avanza `released_upper_bound`; `WaitPendingOperations` en uso
  Download espera GPU **y** liberación (si falta, `PopPendingOperations()` y espera a las
  prioritarias). El Mark CPU-modified se mueve al callback.
- C: asignación de readback dedicada por lote, propiedad de los callbacks; puede fallar bajo
  presión de memoria → caer a B.

### 2.3 R2/R3: construcción, OOM y referencias

Invariantes de `UniqueBuffer` (f952 `buffer.h:43-73`, `buffer.cpp:62-101`):
- Campos: `device`, `allocator`, `allocation`, `buffer`, `bda_addr`.
- Constructor de movimiento (`:50-53`): no transporta `device` ni `bda_addr`.
- Asignación por movimiento (`:54-59`): no libera el recurso previo (fuga) y no transporta
  `device`/`bda_addr`. Self-move: correcto por `exchange`.
- `Create` (`:71-101`): ASSERT ante fallo VMA; si se llama con recurso previo, fuga.
- `Buffer` usa movimiento por defecto (`:84-85`) → hereda lo anterior; el origen conserva
  `mapped_data` apuntando a memoria transferida.
- Consecuencias concretas: un `Buffer` temporal movido al slot dispara el assert de BDA en
  `ChangeRegister<true>` (`buffer_cache.cpp:652` generado). `SlotVector::Reserve`
  (`common/slot_vector.h`, movimiento de todos los objetos al crecer) ya mueve buffers al pasar
  de 2048 slots (`InitialCapacity`): hoy inocuo solo porque BDA se usa únicamente al registrar.
- `SlotVector::insert` es `noexcept` y reserva el índice antes del constructor: un fallo
  lanzado ahí es `terminate`.

Cambio: movimiento de los 5 campos dejando el origen sin propiedad y BDA 0; asignación con
`reset()` previo (exactamente un `vmaDestroyBuffer`) y self-move seguro; `noexcept` real;
`Buffer` con movimiento propio que vacíe `mapped_data` del origen. `Create` devuelve error;
fábrica `TryMakeBuffer(...)` fuera de `insert`; `insert(std::move(buf))` solo tras éxito.

**Propuesta de reclamación segura**:
- **Dónde ejecutar GC**: solo en `Rasterizer::OnSubmit` (`vk_rasterizer.cpp:406-414`), con guarda
  RAII de preparación (diseño 8fe8553), tras `ProcessDownloadImages` (síncrono) y sin descargas
  de textura async pendientes (o drenadas). Nunca desde `CreateBuffer` ni en OOM durante
  preparación (ahí: error controlado y teardown, como en 8fe8553).
- **Referencias a proteger**: rangos de staging hasta consumo CPU (§2.2); `overlap.ids` e
  `is_picked`; cualquier `Buffer&`/`BufferId` de la operación en curso (también frente a
  reubicación de SlotVector); estado GPU-modified entre grabación y callback; descargas de
  imágenes; descriptores CPU preparados (no basta esperar a la GPU).
- **Qué recalcular tras GC**: `ResolveOverlaps` desde dirección/tamaño originales (nunca IDs
  viejos; `SlotId` no tiene generación); búsquedas de `page_table` y tabla BDA; `total_used_memory`
  (única señal sin `VK_EXT_memory_budget`; registrarla junto a la de texturas en cada OnSubmit);
  offsets de staging (nuevo `Map`).
- **Prueba de rollback**: inyección de `VK_ERROR_OUT_OF_DEVICE_MEMORY` en la N-ésima creación
  DeviceLocal real (staging permitido). Tras cada paso comprobar:
  - `slot_buffers.size()` = registrados + borrados diferidos pendientes;
  - todo id de `page_table` está asignado; no hay buffer `is_deleted` registrado;
  - tamaño de `lru_cache` = registrados; `total_used_memory` = Σ tamaños alineados;
  - nº de asignaciones VMA (`vmaCalculateStatistics`) = buffers vivos + anillos;
  - destrucción exactamente una vez (callbacks de memoria VMA);
  - bytes GPU-dirty íntegros (patrón), ningún `is_picked` residual, sin `terminate` ni bucle de
    reintentos; capas de validación Vulkan limpias en PC.
  Casos: primer fallo/segundo éxito en punto seguro; dos fallos; cero víctimas; fallo durante
  preparación (VS obtiene A, FS dispara OOM: A no se expulsa).
- **Movimiento/RAII real** (los tests de 4054578d usan VMA simulado): con VMA real (lavapipe),
  move-construct, move-assign sobre ocupado, self-move, crecimiento de SlotVector >2048 y
  re-registro; BDA igual a `vkGetBufferDeviceAddress`.

### 2.4 Banco (ya diagnosticado; solo implicación)

Sin propuesta de cambio de assert, ElfInfo ni MAP_FIXED_NOREPLACE. El banco GPU sin ASan pierde
detección de errores de memoria: la cobertura queda en el test ASan del factory, el test RAII
con VMA real (§2.3) y validación Vulkan.

---

## 3. Qué medir y recomendación

### 3.1 Instrumentación por frame en hardware (no cambia semántica)

Con `cntvct` y `svcGetInfo(InfoType_ThreadTickCount)` por hilo:
- F: tiempo de pared del frame.
- G: CPU de hilos guest (sin el submit).
- R: CPU del hilo CP, desglosada: parseo PM4, shaders/pipelines, cachés buffer/textura,
  **dirty-scan S (temporizar XXH3 aparte)**, grabación Vulkan.
- W: espera GPU (`Finish`/`drain`/`waitIdle`).
- Tiempo bloqueado en `bridge_lock`/`api_mutex` de hilos no-render.
- Ocupación del núcleo guest y núcleo/prioridad reales de CP, PriorityPendingOps y audio.
- En cinemática: suma de CPU de hilos Bink.

### 3.2 Orden recomendado

1. **Reclamación GPU** (corrección): movimientos de `UniqueBuffer`; R1 incluyendo §2.2 puntos 1–2
   (descargas prioritarias de texturas, coherencia); GC solo en punto seguro. Justificación: OOM
   VMA conocido en 06 y, si se confirma la correlación, en 08. La instrumentación de §3.1 en
   paralelo.
2. **Reducción del trabajo por frame** si S o R dominan F.
3. **Multicore**: B5 en cuanto se pueda (barato, útil con 1 núcleo) y 2C-0; 2C-1 solo tras B1–B4.

### 3.3 Qué cambiaría la recomendación

- 08-extra no es la misma ejecución que 08, o 07 no es OOM → el GC baja por detrás de la
  medición.
- G ≥ ~60 % de F con S y R pequeños, o cinemática limitada por CPU de Bink → multicore sube
  (2C-1 para cinemática).
- S ≥ ~30 % de F → reducir el escaneo antes que multicore.
- W domina → ni multicore ni el escaneo; la palanca es la carga GPU o el envío síncrono (S5).

## 4. Resumen de bloqueantes (tabla para seguimiento)

| ID | Tipo | Ubicación | Cambio mínimo | Prueba de aceptación |
|---|---|---|---|---|
| B1 | C | generador; corpus `[RBP+x]` (p. ej. `code_000.s:7444`) | RBP como pila solo con prólogo `MOV RBP,RSP` sin reasignación | auditor: 0 sitios RBP no-frame sin orden; litmus MP en Switch 2 |
| B2 | C | `dispatch_guest.S:58,101` | caché TLS o seqlock | stress de pares en Switch 2: 0 incoherencias |
| B3 | C | `gnm_driver.c:237-245,297-302` | stores release (64/32 bits) | etiqueta 64 bits sin rotura; MP datos→etiqueta |
| B4 | C | `libc_shims.c:3319-3334,1271-1273` | lock por defecto para HLE no listados / `gnm_lock` | comprobador de dueño único sin disparos |
| B5 | O | `lift_videocore_bridge.c:97-101`; `backend.cpp:259-264` | filtro antes de `LOCK()`; invalidaciones en cola | contención/tiempo bloqueado por frame; regresiones Bink/dirty |
| B6 | O | `lift_threads.c:483-485` | TLS guest sin `thread_lock` | contratos TLS; contención |
| G1 | C | `texture_cache.cpp:1247,1019`; `buffer.cpp:242-256` | drenar prioritarias antes de reutilizar staging (o liberación por consumo) | wrap forzado + textura async en vuelo: bytes exactos; control negativo falla |
| G2 | C | `buffer.cpp:211-219` | invalidar tras GPU en callback si no coherente | registrar `is_coherent`; patrón exacto |
| G3 | C | `buffer.h:50-59,84-85`; `slot_vector.h` Reserve | movimientos completos y RAII | VMA real: BDA, destrucción única, crecimiento >2048 |
| G4 | C | `CreateBuffer` (`buffer_cache.cpp:611-625`); `OnSubmit` | GC solo en punto seguro; fábrica fuera de `insert`; re-resolver overlaps | inyección OOM con invariantes de §2.3 |
| G5 | O | `buffer_cache.cpp:904-943` + diff E3 | Finish+Pop solo antes de wrap (B) | nº de Finish por GC; mismas pruebas de G1 |
| W1 | — | 348aa34a | A/B 2×2 | §1.4 |
