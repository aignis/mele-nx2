# Conexi?n de series GC, traza y VMA para revisi?n conjunta

Rama de componente `e2/nro10-series-trace-binding`, basada en la composici?n oficial de 09, telemetr?a dedicada y cambios E2 publicados. Consume la entrega E3 [9c37e40b](https://github.com/aignis/mele-nx2/commit/9c37e40ba0c25125a03a9c69e6f5272d45dee599). Implementado y pruebas de componente superadas; pendiente de revisi?n conjunta y composici?n. No se ha construido biblioteca/NRO ni modificado integration/me1.

## Conexi?n y ABI

El consumidor C usa `lift_vc_gc_submit_snapshot` como s?mbolo fuerte, sin fallback silencioso. Assert de tama?o 192 B y offset final 184; version=1 y size=192 se comprueban al leer. `state=absent` para retorno 0, `state=busy` para -2 y `state=invalid` para ABI/retorno desconocidos. S?lo un submit distinto produce `fresh=1` y deltas; una lectura repetida emite `fresh=0` sin volver a imprimir los contadores. El primer submit v?lido es 0. Se registran saltos y retroceso de submit; el ABI E3 es de un ?nico publicador CP por run y no contiene epoch de cach?. Un reemplazo de contexto con el mismo submit no se puede distinguir por ese ABI: la composici?n debe conservar su contrato de ?nico publicador o ampliar el epoch.

El barrido seco conserva age_sample_submit y cadencia 32; los tramos son [0,32), [32,80), [80,160), [160,320), [320,infinito). Los campos de antig?edad retenidos entre publicaciones no son mediciones nuevas. Los seis motivos de omisi?n pueden solaparse. `evicted_logical_bytes` es expulsi?n l?gica, no bytes f?sicos liberados de VMA. El formato y la escritura se realizan despu?s del getter, sin retener su atomic_flag ni locks de perfil/bridge/backend.

`MEMORY selection_available=0` conserva el significado del paquete VMA v1 sin campos GC embebidos; `GC_SUBMIT state=valid` es la disponibilidad del bloque separado. No se vuelve a recorrer el LRU desde E2.

La serie VMA existente emite ahora kind 15: `LiftVcMemorySample`, 1.144 B fijos, formato little-endian `<14Q2I128Q`, sin punteros/padding variable. Incluye identidad de contexto/muestra, submit GPU del backend, tick_ns y coste, contadores globales y hasta 16 heaps (ocho u64 por heap). El lector rechaza tama?o/count inv?lidos. Cuenta VkDeviceMemory propiedad de VMA separado de sus objetos VmaAllocation. El envelope_submit de kind 15 es **backend_gpu_submit**, diferente del submit GC de kind 14; no se unen por igualdad num?rica. La cadencia productiva se conserva: inicial/final y cada 16 submits del backend. No declara presupuesto del driver ni asignaciones externas al allocator.

## Orden de overlays y petici?n fatal

Entrada de composici?n: `scripts/t8_gc_series_binding_overlay.py::apply(project, upstream, root)`, despu?s del generador E3 de GC/traza y del punto 2. Comprueba cabeceras y proveedor ?nico del getter, aplica VMA JSON y luego `t8_gc_trace_fatal_overlay.apply(root)`. Genera [recibo](gc-series-binding.json), con los hashes y el orden comprobado: m?nimo fsync ? JSON opcional fsync ? contexto E3 por el mismo fatal_fd con fsync por l?nea ? resultado de traza si cabe ? flush/final del sink ? abort. El JSON usa el contexto de petici?n s?lo en el hilo propietario, sin mutex del sampler.

`ME1Telemetry` a?ade request_id, request_submit, request_original_bytes, request_sources y request_source_live_bytes. requested_bytes sigue siendo el tama?o final de VkBufferCreateInfo. El diario E3 enumera todas las fuentes con ordinal/id/generation/direcci?n/tama?o; se une usando build/run del m?nimo anterior y request_id. Ante cola saturada ese diario sigue funcionando. Un intento fallido no publica un buffer_id ni representa memoria nueva viva. Los IDs de fuentes y sus generaciones evitan confundir reutilizaciones de slots. El JSON no enumera IDs fuente: el listado completo est? en el diario, unido por request_id y contrastado por n?mero y suma de bytes.

## Dos pruebas de extremo a extremo

1. **Series posteriores al arranque:** getter y productores reales E3, C formatter/sink real E2, VMA real sobre lavapipe. 33 submits 0..32 llegan al texto y kind 14; estado ausente inicial, busy interpuesto y dos repeticiones sin deltas duplicados. Hay tres muestras VMA por heap (backend submits 0/16/32), con conteos globales iguales a la suma de heaps. 3.417 eventos admitidos/escritos, cero p?rdidas, terminal final=1. El texto ocupa 97.091 B e incluye run/build/tick y RUN_END. El muestreo se invoca fuera de SendCommand/cache desde el hilo del banco. El estado busy se inyecta en la entrada del getter para probar al consumidor; no acredita una colisi?n f?sica del publicador.
2. **Reemplazo fallido con cola saturada:** inyecci?n del retorno de vmaCreateBuffer en la ruta ResolveOverlaps/TryMakeBuffer real de E3. Mismo request_id=7 en JSON y T8_GC_REQUEST. Petici?n final y original de 131.072 B; fuente id=5/generation=6/direcci?n 67.436.544/65.536 B sigue viva. Seis BUFFER_CREATE previos, ninguno para el reemplazo, ning?n JOIN ni destrucci?n de fuentes. JSON recuperado 4.131 B, SHA-256 `be73f70a998930174fc4790ff07ffee89a2cfd0fd9e92ca4ef84e47149111471`. Terminal: attempted=329, accepted=written=256, dropped_queue=73, queued=0, final=1. El resultado fallido tampoco cabe en la cola: se acredita su p?rdida; diario/JSON son la autoridad. Monitor confirma fsync m?nimo (3), JSON (1) y traza (2) antes de SIGABRT real. No es un OOM natural ni una medida del presupuesto NVK.

[Verificaci?n autom?tica](verify.json), [series](normal/t8-telemetry.log), [muestras decodificadas](normal/decoded-samples.json), [traza normal](normal/trace.bin), [fatal](abort-full/t8-buffer-fatal.log), [JSON](abort-full/recovered-oom.json), [traza saturada](abort-full/trace.bin) y [estado/petici?n decodificados](abort-full/decoded-samples.json).

Cadencia de tiempo de prueba acelerada: ticks de texto equivalentes a intervalos de 5 s; sample_tick_ns y ticks VMA son del reloj monot?nico real. No se afirma una espera de 5 s de pared. El banco normal conserva el adaptador documentado de E3 que vac?a la cola cada 64 emisiones para representar al sampler; ese adaptador hace I/O en el banco, no en el productor productivo. La corrida saturada desactiva ese adaptador y el ?ltimo flush real ocurre en el fatal. El banco usa adapters para perfil/frame/afinidad; el getter GC, recolecci?n VMA y sink de sesi?n son los reales. No prueba ejecuci?n del guest/NVK/SVC de consola.

Coste host de 37 llamadas completas al muestreador, incluido formateo/write/fsync: mediana 1,824998 ms, m?ximo 2,684980 ms; lectura getter entre 29 y 2.376 ns, incluyendo la rama busy interpuesta. Costes sobre ext4/lavapipe del banco, no SD/NVK. Recolecci?n VMA tiene sus tiempos independientes en kind 15.

## Compilaci?n y regresiones

Se recompilan buffer_cache, buffer, vk_instance y vk_common (proveedor ?nico de VMA), el test/adapters y el C sink/formatter. Cabeceras heredadas coherentes del banco E3 y hashes fijados; NDEBUG se conserva por ABI de Vulkan-Hpp con los objetos heredados. No se mezcla una variante debug con dispatchers release. Esta reutilizaci?n no sustituye el cierre ABI de mapa/ELF del candidato exacto. La inicializaci?n/teardown y el drain oficial siguen siendo componentes distintos; el banco termina con _Exit como el original E3.

Regresiones del perfil/cuotas/cierre y VMA O2/ASan/UBSan PASS (sin NDEBUG en el banco VMA aislado, sin mezclar sus objetos con el banco release). Seis objetos devkitA64 O2/ISA PASS, m?s backend real compilado con T8_GC_PREVENTIVE para activar la rama de contexto SVC: 0 MRS TPIDR_EL0, 0 otras instrucciones prohibidas, getter fuerte requerido y sin TLS de compilador para el contexto Switch. [Auditor?a](switch-component-isa.json), [contexto GC Switch](switch-gc-context-result.json). Son pruebas de componentes; no archivo .a ni cierre de NRO.

```sh
python3 scripts/test_gc_series_binding.py out/gc-series-binding-20261124-published
python3 scripts/verify_gc_series_binding.py out/gc-series-binding-20261124-published
python3 tools/decode_gc_submit.py out/gc-series-binding-20261124-published/normal/trace.bin
bash scripts/test_profile_session.sh
T8_VMA_VIS_PYTHON=/mnt/c/Users/halco/miniconda3/python.exe python3 scripts/test_vma_json.py out/vma-json-gc-series-regression-20261124
python3 scripts/test_vma_json_switch.py out/vma-json-gc-series-switch-20261124
python3 scripts/test_gc_series_binding_switch.py out/gc-series-binding-switch-20261124
```

Los directorios de test deben ser nuevos; se conservan en ext4. [Comandos reales](commands.json), [fuentes](source-hashes.json), [importaci?n E3](e3-imports.json) y [hashes de artefactos](artifacts.sha256). El decoder E3 importado se ampl?a ?nicamente para kind 15; sus eventos 11?14 permanecen iguales. [Cobertura contra el plan y productores pendientes](COVERAGE.md).

El JSON recuperado conserva los espacios finales nativos de VMA para preservar bytes/hash. El control de whitespace excluye s?lo ese artefacto, sin alterar la evidencia.
