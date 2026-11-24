# Rendimiento del candidato oficial 08: límites medidos y experimento mínimo

Base: `origin/integration/me1 b7c80611`, artefacto08 SHA256 `085d51664b84d5f83ce440089281e32b2bfeb67865035ff08341e9086d7023bf`. Revisión offline de código y evidencias existentes; sin cambios de código, rama nativa, builds, QEMU, corrida larga ni NRO nuevo. Se versionan solo este informe, measurements.json y la entrada de progreso. El estado oficial sigue en docs/estado-actual.md.

Conclusión: hay trabajo CPU repetido de dirty-scan y serialización CPU/GPU demostrables por código, pero no tenemos sus tiempos exclusivos en Switch. No se puede repartir el frame entre guest, escáner, preparación y GPU ni atribuir los FPS a uno de ellos. Prioridad propuesta: medir esos tramos dentro del MISMO candidato/recorrido; como optimización genérica candidata, amortizar recorridos de rangos ya acreditados en la misma generación, conservando los hashes y barreras de frescura entre generaciones. No se propone multicore ni retirar el escáner como solución acreditada.

## Procedencia exacta

El manifiesto versionado de `b7c80611:docs/reports/integration-08-force-general-20261124/manifest.json` enlaza la biblioteca #5047 de build-5047g (SHA af3a2c33…1c54), con sustitución del backend HUD de07 (objeto SHA12c46026…c628), en archivo final8d418b9a…1a2b. No incluye el GC experimental. Por ello se leyó el generado `__SWITCH__` bajo `/home/icasula/e4-vc-5047-build/build-5047g/src/video_core/` y el backend/HUD y headers bajo `/home/icasula/e2-integration-08-force-general/renderer/switch_videocore/`. Las referencias siguientes indican esa copia; no las ramas de GC o nativa.

La receta oficial `build-command.txt` usa `GFX_BACKEND=videocore`, audio1, NORING1, `-DLIFT_NOLOG -DME1_FAST_HLE=1`, mismo corpus aceptado, sin promover la composición nativa. `runtime/switch/source/lift_threads.c:179–205` implementa me1_yield mediante selección cooperativa y ctx_switch; los hilos host CP/audio siguen existiendo. No se extrapolan perfiles ni tiempos de otros modos/arneses.

## Qué registra realmente 576.897.024 B

| Función y líneas | Trabajo |
| --- | --- |
| `include/t8_dirty_scanner.h:112–196`, DirtyScanner::Scan | Recorre páginas4KiB; IsPageReadable (:136), GetOrCreateEntry (:145), consulta estado/gen (:146–152), XXH3_64bits de4096B (:155), compara hash e invalida si procede. Se ejecuta en CPU, sobre el hilo llamado GpuCommandProcessor, no como shader GPU. |
| `t8_dirty_scanner.h:199–216`, OnUploadStaged | Hashea también los bytes ya copiados a staging; actualiza el hash sin adelantar gen. Incrementa EL MISMO bytes_hashed que Scan. |
| `t8_dirty_scanner.h:219–224`, TakeFlipCounters | Copia y resetea acumulados del intervalo, no mide tiempos. |
| `abi/backend.cpp:288–298`, lift_vc_present | Tras drain/output_buffer, obtiene esos contadores mediante run_on_gpu y emite T8B_DIRTY_FLIP. flip_arg=0 no identifica la generación ni un frame único; se empareja por orden con [vo] SubmitFlip. |
| `buffer_cache.cpp:669–685`, SynchronizeBuffer | Llama Scan ANTES de consultar ForEachUploadRange. Hashes aun cuando después no haga falta subir datos. |
| `buffer_cache.cpp:745,769`, UploadCopies | Llama OnUploadStaged después de materializar las copias. |
| `buffer_cache.cpp:829–838`, SynchronizeBuffersInRange | Recorre los buffers que intersecan el rango y sincroniza sus intersecciones. |
| `vk_rasterizer.cpp:416–454`, BindResources | Prepara buffers/texturas de cada etapa; si alguna usa_dma recorre todos los mapped_ranges y SynchronizeBuffersInRange (:445–450). Candidato a origen de barridos amplios; no hay desglose de rangos/callsite para probar qué proporción explica. |

bytes_hashed representa suma de tamaños de entrada a XXH3, incluyendo Scan y staging, posiblemente páginas repetidas en distintas generaciones. NO es memoria única, bytes subidos a Vulkan, tráfico físico DRAM, tiempo de CPU ni tiempo GPU. Invalidations cuenta invalidaciones de páginas aceptadas por el callback, no todos los usos/subidas ni instrucciones GPU. Cero invalidaciones no significa que no se haya hasheado ni preparado gráficos.

La generación no es el flip. `liverpool.cpp:47–48` avanza tras YIELD_GFX/YIELD_ASC; `:100–103` implementa AdvanceDirtyGen; `ProcessGraphics:263` inicia generación; `:870,876` avanza después de esperas PM4; también hay límites de dispatch/compute (:927,957,1193). El epoch externo de Scan (:118–122) puede avanzar gen. NO colapsar esto a una generación por flip: puede ocultar STR directos entre reanudaciones y reintroducir incoherencia dinámica/Bink.

## Mediciones disponibles de08

Fuente: `out/console/crash-20261124-08/08-ME1-videocore-force-general.log`, SHA256 `fde37e96a553cfde8ef54f5fe7488718df1af63d88e43aa6ff6f2c7f8a49d182`. Cifras, filas y líneas exactas en measurements.json. Captura parcial con GFX_DIAG enabled/disabled: NO benchmark del modo normal ni película completa.

- Ocho T8B_DIRTY_FLIP y ocho presents asociados a SubmitFlip2187..2194. Uno registra577.249.280B; siete576.897.024B =550,171875MiB =140.844 operaciones de hash de4KiB por intervalo (no páginas únicas).
- Suma4.615.528.448B de entrada a hashes;26 invalidaciones y26.838.502 gen_skips. Cada intervalo tiene2.957.834..3.939.048 gen_skips, que todavía visitan página y comprueban mapa/entrada antes de saltar hash. Todos los contadores scan_unmapped/never_gpu_modified/upload_unscanned de esas ocho filas son0; no diagnostican el defecto verde.
- Siete intervalos consecutivos de t_ms:291/316/317/318/278/287/285ms; total2.092ms, media298,86ms, tasa local3,346 presents/s. Son intervalos de presentación con diagnóstico activo, NO tiempo GPU, ni equivalentes directos a los ~1,5FPS de otra fase observados por el usuario.
- Alineando los hashes de las últimas siete filas con esos siete intervalos, la tasa de entrada algorítmica a hashes es~1,930GB/s. No es throughput de XXH3 ni ancho de banda DRAM: el denominador incluye TODO el frame, y los datos pueden estar cacheados.
- Las59 migas de la ventana pasan de blocks1/HLE14.968.284 a blocks580.000/HLE15.285.663:579.999 bloques contados por el hook y317.379 HLE; diferencia75.949.877 ticks. No son instrucciones ni un perfil de CPU. No se mezcla esta ventana con los tiempos QEMU a IME. No hay LIFT_SAMPLE (0 líneas) ni tiempos exclusivos por categoría.
- HOST_THREAD_EVENT tiene exactamente4096 líneas: el código las limita a4096 (`lift_threads.c:125–126`). Las64 HOST_WAIT_TRACE son de Usleep y contienen argumentos, no duraciones reales ni cobertura completa de esperas. No sumar los sleeps solicitados como coste de pared: la planificación cooperativa y el solapamiento pueden alterar cuánto bloquean progreso.
- El hash de VideoOut constante y changed=0 se basan solo en VO_HASH_BYTES de gnm_driver.c:512–519, no en una comparación visual completa de frames. No prueban que toda la cinemática esté congelada.

Los t_ms del sw_gnm_driver.c generado (:541–544) dividen CNTPCT por CNTFRQ leído en runtime, por eso los intervalos anteriores no dependen de asumir19,2MHz. No convierto las migas con esa frecuencia heredada: libounce tiene una rama Switch2 de31,25MHz en switch/arm/counter.h y el metadata de frecuencia de esta ventana no está registrado explícitamente. El experimento debe capturar frecuencia/origen de reloj y usar una sola escala.

## Costes diferenciados: evidencia y huecos

| Tramo | Acreditado | Tiempo/coste que falta |
| --- | --- | --- |
| Guest/CPU-HLE | Progreso real de migas, cruces HLE y runtime cooperativo; no todos los FPS bajos son inactividad. | CPU consumida por lifted code/dispatch/context/HLE, histograma de copias y bloqueos por hilo. Las migas solo indican último shim, no reparto temporal. |
| Esperas | me1_yield, waits guest, drain síncrono y acquire/present existen. | Tiempo bloqueado efectivo por causa, CPU consumida al esperar, GPU realmente ocupada frente a CP aún preparando. |
| Preparación gráfica CPU | PM4 se copia dos veces: capture_pairs en lift_videocore_bridge.c:50–85 y vectores DCB/CCB en backend.cpp:270–280; BindResources, scanner, tiling/uploads/pipelines corren en CP. | Bytes/tiempos de copias PM4, escaneo por origen, número de epochs, tiempo de compilación de pipelines en caliente/frío y otros pasos CPU. |
| GPU | output_buffer registra copia, blit, HUD y presentación; existen shaders/dispatches reales. | Timestamps GPU, duración de ejecución de comandos y burbujas. Los timestamps de log de compilación no son un temporizador GPU. |
| Log/SD | Diagnóstico activo, miles de líneas y59 migas; nolog_crumb llama lift_log_flush (`lift_nro_io.c:781–788`) y flush escribe/fsync cuando hay datos (:69–87). | Latencia de persistencia por intervalo y su impacto; no se atribuye el FPS normal con diagnóstico OFF a este I/O. |

Serialización concreta: `backend.cpp:123–135 Context::drain` hace SubmitDone, WaitGpuIdle (cola/CPU CP), rasterizer.Finish (submit+wait GPU) y device.waitIdle bajo submit_mutex. `lift_vc_submit_gfx:281` drena por cada DCB; present:289 drena otra vez. `output_buffer:200` adquiere swapchain; `:213` Flush+Finish; :215 presenta. API mutex/bridge lock abarcan estas llamadas. El huésped puede esperar tanto CPU CP como GPU: el nombre WaitGpuIdle no es una medida de GPU ocupada. Quitar esos drenajes para ganar FPS sin demostrar propiedad/vida y orden reabre problemas ya revisados; no es el primer cambio propuesto.

El HUD (`t8_fps_hud.h:181–215`) deriva FPS/ms de la cadencia de llamadas a record/present con suavizado. No mide duración exclusiva de GPU ni suma tiempo guest. El coste de su staging~54KiB no permite concluir que sea despreciable ni culpable sin medir el tramo.

## Mejora genérica priorizada, condicionada a medición

Candidato: amortizar la visita de rangos ya acreditados en LA MISMA generación/epoch y mapping estable, conservando el comportamiento actual para páginas nuevas, remapeadas, invalidaciones fallidas y contenido GPU-dirty. Hoy millones de gen_skips siguen haciendo IsPageReadable/lookup/counters; el dato sostiene investigar ese recorrido duplicado, aunque no cuantifica sus milisegundos. Una acreditación de cobertura continua podría evitar recorrer una y otra vez todas las páginas conocidas; el camino lento conserva los casos con huecos. Es una hipótesis de optimización, no una implementación aceptada.

No reducir por su cuenta los550MiB registrados, el número de generaciones, rangos requeridos por uses_dma ni hashes desde staging. La equivalencia debe demostrar los mismos datos renderizados/descargados y las mismas decisiones de hash/invalidación bajo alias, unmap/remap, escritura directa y reanudación guest. El cache de rangos no puede sobrevivir a cambios de gen/epoch/mapping sin esa acreditación. Los12 contratos dirty y Bink multiframe existentes son necesarios, no suficientes para prometer el resultado en Switch.

Primero medir scanner_scan_ns frente a otros tramos; si su parte exclusiva es pequeña, NO promover esta optimización por el mero contador. Si domina GPU o compilación, reenfocar allí. Si domina sincronización/logging, eliminar rondas redundantes o persistencia en el camino crítico exige sus propios contratos y A/B; no culpar al número de núcleos.

## Experimento mínimo que distingue las hipótesis (propuesto, no ejecutado)

1. Control de observación sin NRO nuevo: en una fase estable del MISMO08, mantener cámara/entrada y comparar ventanas breves OFF/ON/OFF del diagnóstico existente (por ejemplo10s cada una, descartar el transitorio del HUD). Solo detecta perturbación grande del logging; HUD suavizado no convierte esto en un benchmark preciso. No comparar menú con cinemática,07 con08 ni QEMU con hardware.
2. En el próximo candidato diagnóstico autorizado (no se construye aquí), usar una sola identidad/sesión y reloj monotónico para20–30 presents contiguos de una fase repetible. Agregar por intervalo, fuera de locks y sin fsync por evento: tiempo guest/HLE, entrada/salida de submit/PM4-copy, tiempo CP activo, scanner Scan vs OnUploadStaged (bytes separados), páginas visitadas/hash/skip y rangos/origen uses_dma vs recurso; nºgen/yields/epoch y pipeline compile count/tiempo. Medir por separado espera CP, Scheduler::Finish/deviceIdle, acquire/present y persistencia; intervalos anidados no se suman dos veces. CPU thread-time o muestreo complementa wall-time para no llamar CPU a una espera.
3. En el MISMO lote, timestamps GPU por submit y copia/blit/present con query diferida si el dispositivo lo permite; no introducir waitIdle adicionales ni leer queries forzando sincronización. Si NVK no los soporta, declararlo y mantener tiempo de wait como cota mezclada, sin llamarlo GPU ocupado. GPU corto+CP largo orienta a preparación; scan exclusivo alto a escáner; GPU largo a ejecución; espera CP con CP dormido requiere revisar dependencia/colas; alto log_ns a instrumentación.
4. Solo si el tramo de visitas repetidas resulta material, un A/B acotado con idéntico corpus/receta/dispositivo/estado de caché, UN cambio de amortización y mismo camino gráfico. Exigir equivalencia bit a bit/regresiones además de reducción en scan_cpu_ns/visitas y total_frame_ms; mantener hashes requeridos y generación. No usar disable-dirty como control de rendimiento válido ni introducir multicore en el mismo A/B.

No se ha lanzado ninguno de estos experimentos ni propuesto que el resultado de un replay RTX se traslade como ganancia a NVK. El objetivo es obtener un presupuesto temporal de08 con coste de observación medido, y una mejora genérica que se pueda aceptar o descartar con evidencia.
