# Presupuesto temporal CPU/runtime opt-in, primer componente

Base8726df27, rama existente e1/console-crash-20261124. Solo CPU/runtime y pruebas/documentación: lift_dispatch.c, lift_threads.c y dos headers nuevos. Sin lift_nro_io.c, renderer, GC, recetas ni archivos del árbol de E2. No integra ni bloquea el siguiente candidato diagnóstico. No se toca la rama nativa pausada y no se construye NRO ni corre QEMU.

## Activación y alcance

`LIFT_CPU_BUDGET` es opt-in de compilación. Añadir `-DLIFT_CPU_BUDGET` a los DEFINES conservando los existentes y recompilar lift_dispatch.c y lift_threads.c; se incluye la implementación una sola vez desde lift_dispatch.c, sin nuevo objeto ni cambio de receta/enlace. Los headers nuevos deben entrar en las dependencias de esos objetos. Sin el define no hay hooks ejecutables ni almacenamiento del módulo. La comparación devkitA64 de .text contra8726df27 es idéntica para ambas TUs OFF (off-text.json); esto no afirma identidad del NRO completo ni de debug/rodata.

Se reutilizan los cruces reales host_shim_hit, la tabla de fast HLE, los flags ya cacheados F_WAIT/F_SYNC, los límites de vida existentes del observador y los dos ctx_switch del planificador. El fast path sigue llamando al mismo destino C/ABI, mediante wrapper opt-in; no se fuerza el camino lento ni se apaga ME1_FAST_HLE. Se cubren memcpy/memmove/memset/wcscmp/heap y tier2 cuando estén habilitados. Las funciones débiles ausentes conservan su ausencia.

El propietario es UN hilo OS de runtime cooperativo, slots-1..47. No son49 hilos OS ni un perfil multicore. Los escritores del módulo no tienen locks, allocation, I/O ni callbacks externos, salvo el proveedor de reloj normal. Las publicaciones siguen el patrón existente del observador: secuencia y TODOS los campos atómicos seq_cst; el lector realiza una pasada y devuelve BUSY/UNKNOWN sin esperar/reintentar. No usar este módulo sin adaptación en un runtime nativo con varios escritores; esa rama queda fuera del delta.

## Muestreo por lotes y relojes

Por slot/lifetime, se observan64 cruces HLE exteriores consecutivos de cada4096 (`LIFT_CPU_BUDGET_WINDOW/PERIOD`, configurables al compilar). Los otros cruces actualizan solo secuencia lógica/profundidad: no leen reloj ni publican en cada llamada. No se instrumenta ningún bloque guest/dispatch indirecto. Dentro de una ventana se leen los límites HLE y los cambios de fibra implicados; si ni origen ni destino están observados no hay reloj en ctx_switch.

Switch usa armGetSystemTick y armGetSystemTickFreq (CNTPCT/CNTFRQ, proveedor existente); convierte deltas absolutos a ns sin asumir19,2MHz. Host usa CLOCK_MONOTONIC. La frecuencia se consulta solo en lecturas seleccionadas, no por bloque. clock_reads cuenta invocaciones al proveedor de instante, atribuyendo una lectura compartida de switch al origen observado o al destino si el origen no lo está. clock_errors detecta regresiones; si es distinto de0 no interpretar la partición como válida.

El muestreo es determinista por número de cruces; puede tener alias con trabajo periódico. No se multiplica por64 para inventar un total del juego. Los contadores globales existentes lift_hle_calls/lift_fast_hle_calls siguen siendo referencia de progreso; calls de este snapshot es el último valor publicado del observador, puede quedar atrasado durante el intervalo no muestreado y no los sustituye. La ventana comienza en la primera entrada HLE seleccionada y termina al salir de la64.ª; no incluye el tramo guest anterior/posterior. Una fibra poco activa puede mantener una ventana abierta mucho tiempo.

## Contabilidad e inclusividad

| Campo | Definición y uso |
| --- | --- |
| guest_ns | Tiempo observado entre cruces HLE exteriores mientras esa fibra está seleccionada. Incluye dispatch/puente/runtime entre esos límites y preempciones OS, no solo instrucciones guest. |
| hle_ns | Tiempo observado en el HLE exterior mientras la fibra está seleccionada. Incluye resolución, cuerpo HLE, llamadas host, esperas síncronas de backend/OS y callbacks guest anidados. No es CPU consumida exclusivamente. |
| suspended_ns | Tiempo desde ctx_switch fuera de esa fibra hasta que vuelve, dentro de la ventana. Se distingue de HLE activo; puede ser cesión voluntaria o una espera, no prueba bloqueo de kernel. |
| sample_wall_ns | Suma de ventanas cerradas o recortadas por retiro/reset. En quiescencia con reloj válido: guest_ns+hle_ns+suspended_ns==sample_wall_ns POR SLOT. No exigir igualdad mientras hay una ventana abierta. |
| hle_inclusive_ns | Duración completa de llamadas HLE exteriores observadas, incluyendo suspensión y callbacks. Se solapa con la partición anterior: NO sumarla a ella. Un retiro recorta la llamada abierta. |
| wait_hint_inclusive_ns | Subconjunto de hle_inclusive_ns cuyo HLE exterior contiene algún import marcado por F_WAIT/F_SYNC. Incluye intentos de mutex sin bloqueo y cómputo: NO equivale a espera bloqueada real ni se suma a HLE. |
| calls/outer_calls/sampled_calls | Cruces vistos, exteriores y exteriores observados. calls-outer_calls identifica anidamiento; no se cronometra ni cuenta dos veces el HLE interior. Datos publicados por lotes. |
| windows/partial_windows/lifetime | Ventanas completas, recortes por retiro/reset y generación de vida del slot. Reset conserva acumulados, reinicia cadencia y hace inocuo un leave de una activación antigua. |
| active/phase/at_ns | Ventana abierta; fase0fuera,1guest,2HLE,3suspendida; último punto de reloj publicado. No hay estimación viva en el lector. Sirven para detectar antigüedad/un intervalo abierto sin cerrarlo desde otro hilo. |

No sumar suspended_ns de varias fibras como tiempo de pared: mientras una está suspendida otra puede ejecutar. Ni sumar tiempos de CP/audio/GPU a los de guest como si fueran secuenciales. El presupuesto es elapsed atribuido, no thread-CPU ni utilización hardware; distinguir preempciones/espera OS exige los hooks pendientes. HLE callback guest queda inclusivo en HLE en este primer corte; no se presenta guest_ns como todo el guest ejecutado.

Un sleep cooperativo sin otro runnable puede permanecer en polling dentro de HLE y por eso aumentar hle_ns, no suspended_ns. Una espera Vulkan síncrona sin ctx_switch también queda en hle_ns. Esta separación ayuda a formular hipótesis, pero no mide GPU ni discrimina por sí sola HLE computacional frente a espera de dispositivo.

## Snapshot para el sink existente

`lift_cpu_budget_read(slot, &value)` devuelve1 para copia coherente,0 para inválido/busy/desconocido y limpia salida en esos casos. `lift_cpu_budget_format(slot,&value,line,capacity)` devuelve longitud requerida estilo snprintf; usar buffer1024 y descartar si retorno negativo o>=capacity. Máximo49 filas por pasada, schema=1; la prueba de valores UINT64_MAX comprueba el último campo sin truncamiento. No hay apertura de archivos, flush, timer, hilo ni sink nuevo.

E2 puede consumir desde su lector normal cada5s, bajo LIFT_CPU_BUDGET, sin locks de runtime/backend, añadiendo SU identidad build/sesión y timestamp. No debe activar el define para el candidato inmediato por dependencia de este trabajo. No llamar reset/enter/switch/leave desde el sampler: son del propietario runtime; no cerrar una ventana desde una excepción o desde un lector. Un snapshot final puede mostrar active=1 y at_ns antiguo: no se inventa el tramo no publicado.

## Hooks gráficos y de CPU pendientes

No se han añadido: CPU thread-time/muestreo hardware, frontera C→guest callback para separar su ejecución de HLE, copias PM4, BindResources/Scan/OnUploadStaged, CP active/idle, espera real de Scheduler/queue/device, acquire/present, compilación y timestamps GPU. Tampoco se mide SD del sink. Han de implementarse por sus propietarios con reloj/identidad comunes y jerarquía de intervalos; ningún tiempo inclusivo se suma dos veces. La parte gráfica queda expresamente fuera de estos archivos.

## Comprobación

- accounting.c con reloj falso: partición exacta, suspensión intercalada de dos fibras, HLE inclusivo/hint, anidamiento, ventanas no seleccionadas sin lecturas, reset/reutilización con leave antiguo, publicación concurrente y límites/truncamiento del formato. PASS en accounting-and-routing.log.
- Tabla de imports real de lift_dispatch.c en host ON/OFF: enruta al wrapper conservando destino y retorno; su cuerpo de fast libc se simula con fixture porque el real usa instrucciones ARM. No se etiqueta como ejecución del trampoline ARM. Las TUs reales sí se compilan en devkitA64 ON/OFF, sin instrucciones TLS/ISA prohibidas (target-compile.log/commands.json).
- OFF mantiene .text de ambas TUs idéntica al código anterior bajo los mismos flags (off-text.json). No se cambia el estado de CPU/FP ni el ensamblador de contexto; validación runtime completa/console pendiente de una revisión posterior.
- A/B corto mismo bench.c/gcc-O2,4M iteraciones con el mismo trabajo aritmético guest32/HLE8, CPU0 y entorno heredado, orden OFF/ON,ON/OFF,OFF/ON. Todos los checksums coinciden. Medianas154.969.829ns OFF y178.885.502ns ON: +15,43%, unos23,92ms para4M cruces en ESTE microarnés. ON selecciona62.528 llamadas y125.056 relojes; no hay reloj por bloque. Las6 observaciones individuales están en ab.json; tres pares cortos no eliminan variación de carga/frecuencia del host. No es un benchmark del juego, de Switch ni del coste ABI completo de la trampolina; no se extrapola ese porcentaje a FPS. El sobrecoste es visible: mantener opt-in y no declararlo gratuito.

Reproducción host corta: `python3 tests/e1_cpu_budget/run.py --artifacts /home/icasula/e2-integration-08-force-general --out /tmp/e1-cpu-budget-check`. Ese script no ejecuta QEMU, juego, core.c:42 de audio ni builds NRO. Los artefactos de E2 solo se leen para cabeceras generadas. Esta entrega no repite ni relaja las pruebas de cadencia de audio pendientes.
