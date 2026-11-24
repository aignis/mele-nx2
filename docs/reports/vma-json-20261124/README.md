# Volcado VMA detallado: componente para NRO 10

Implementado y pruebas de componente superadas; pendiente de revisi?n independiente y composici?n. No se ha construido biblioteca ni NRO. El cierre ABI del candidato exacto sigue pendiente.

El sampler existente consulta cada 5 s si corresponde un volcado; la cadencia JSON es 120 s. En OOM de creaci?n VMA, el hook se ejecuta despu?s de persistir el diagn?stico fatal m?nimo y antes de `abort()`. El fallo BDA conserva su parada ya aceptada y no dispara este JSON. El JSON contiene los bloques, asignaciones y huecos de `vmaBuildStatsString(..., VK_TRUE)` y a?ade `ME1Telemetry` con build/run/tick_ns, fase y petici?n. La identificaci?n de las pruebas es un fixture, no un build_id de NRO.

## Persistencia y l?mites

Se preabren cuatro destinos por contexto: dos JSON peri?dicos rotativos, un JSON OOM independiente y un journal de estado. Sus nombres incluyen run y generaci?n de contexto. `O_EXCL` evita truncar un archivo previo al inicializar. Se usa escritura completa con reintentos EINTR acotados, longitud exacta y fsync. El journal registra inicio, resultado y errno; la telemetr?a de texto conserva los contadores y costes. Si no se puede obtener el lease o el mutex peri?dico inmediatamente, se cuenta busy y se omite esa muestra. El OOM no espera al mutex peri?dico y tiene una ?nica reclamaci?n at?mica.

- JSON m?ximo: 4 MiB por documento. Peri?dicos: 16 MiB acumulados por proceso/sesi?n y como m?ximo 32 escrituras; las escrituras fallidas tambi?n consumen cuota. Se conservan los ?ltimos dos destinos, no todo el hist?rico.
- OOM: una escritura reservada de hasta 4 MiB, independiente del consumo peri?dico. Journal: 64 KiB, p?rdidas contabilizadas. No se consume el presupuesto de audio de 1 MiB, el perfil de 256 KiB/16 KiB final ni el sink binario de 5b.
- El serializador usa hasta 8 MiB de solicitudes CPU vivas de scratch y menos de 4 MiB para la cadena final; no es una cota de RSS ni incluye sobrecostes del allocator. El guard se limita a la implementaci?n del serializador VMA. El prefijo p?blico del header y la pol?tica de asignaciones GPU permanecen byte a byte iguales.
- La API original de VMA aborta si falla una reserva CPU del serializador. El overlay acota y contiene ese fallo, devuelve null y libera el scratch; se preserva el m?nimo fatal ya sincronizado. Tambi?n se cubren JSON demasiado grande, null, excepci?n, fallos de open/write/fsync y escrituras cortas.

El constructor JSON toma los locks internos normales de VMA durante la consulta. La escritura empieza despu?s de retornar de VMA: la prueba permite asignar/liberar desde otro hilo mientras est? retenida una escritura. No se adquieren locks del bridge, backend o perfil. Un lease privado mantiene vivo el allocator hasta terminar; detach espera ese lease antes de destruirlo. Los allocators externamente sincronizados no se muestrean desde el sampler OS. El fallo fatal puede heredar el lock de cach? del llamante, pero el sink no reentra en ella. La espera de I/O de fsync no tiene un plazo de dispositivo garantizado.

## Composici?n requerida

El soporte se a?ade al generador oficial y se embebe una sola vez en backend.cpp. La conexi?n terminal es un paso separado y cerrado: aplicar `scripts/t8_vma_dump_overlay.py::apply(project, upstream, root)` despu?s del punto 2 aceptado en [02cb8240](https://github.com/aignis/mele-nx2/commit/02cb824069019e112eeb34f2a28d73f02d9c7fda). La receta falla si no encuentra sus anchors y genera `vma-json-hooks.json`, acreditando m?nimo persistido < JSON < abort. El destructor de VkInstance retira el observer antes de destruir VMA. El compositor deber? exigir ese recibo, recompilar todos los consumidores afectados y cerrar mapa/ELF/manifiesto de 10; preparar soporte por s? solo no conecta el hook OOM.

## Resultado reproducido

Banco con VMA real y API Vulkan simulada: no ejecuta GPU, NVK, llvmpipe ni RTX. Diez buffers, tres liberados y siete vivos, dos heaps, un bloque compartido y dos dedicados. La inyecci?n devuelve `VK_ERROR_OUT_OF_DEVICE_MEMORY` desde la API de asignaci?n; se recorre el fatal real del punto 2 y termina con SIGABRT real. El padre recupera el JSON y confirma que el m?nimo tuvo fsync antes de construirlo.

| Caso O2 | Tama?o/carga | Construcci?n | I/O JSON | Total del servicio |
| --- | --- | --- | --- | --- |
| OOM recuperado | 3.774 B | 0,046668 ms | 2,213928 ms | 6,073989 ms |
| Peri?dico | 3.771 B | 0,041309 ms | 1,842593 ms | 6,009741 ms |
| OOM tras consumir cuota peri?dica | 1.052.364 B; peri?dicos 15.792.957 B | 6,280773 ms | 3,925387 ms | 13,783417 ms |

Medidas individuales del host, no un benchmark de NVK/SD. Total incluye journal, fsync y liberaci?n del JSON; build/io son subconjuntos. Los contadores son acumulados at?micos, no un snapshot transaccional. Los bytes cargados a cuota no certifican persistencia: s?lo `complete` acredita ?xito de la secuencia write/ftruncate/fsync.

JSON recuperado: [recovered-oom.json](recovered-oom.json), 3.774 B, SHA-256 `1bc0ff96bbed13048cfb08c2c225fa8b8ff379f3cfe5e512fb0b1c2cb1575980`. Visualizaci?n de GpuMemDumpVis: [oom-memory-map.png](oom-memory-map.png), 9.199 B, 1200 ? 212. [Procedimiento de lectura del punto 8](READING.md).

## Verificaci?n

Comandos exactos y resultados en [commands.json](commands.json) y [switch-commands.json](switch-commands.json). Ejecuci?n desde el worktree:

```sh
T8_VMA_VIS_PYTHON=/mnt/c/Users/halco/miniconda3/python.exe python3 scripts/test_vma_json.py out/vma-json-tests-20261124-published
python3 scripts/test_vma_json_switch.py out/vma-json-switch-20261124-published
bash scripts/test_profile_session.sh
python3 tests/e2_callback_drain/init_run.py out/init-drain-vma-compat-20261124
```

O2 y ASan/UBSan PASS: peri?dicos posteriores al arranque y RUN_END, 23 fallos de reservas CPU, tope de cadena, tope de muestras/bytes, reserva fatal, p?rdida de destino, write corto/fallido, fsync fallido, retiro concurrente del allocator y diagn?stico m?nimo antes del aborto. Control negativo: el header VMA original aborta ante el mismo fallo CPU; los pools detallados del caso sin fallo coinciden entre original y overlay. Perfil/cuotas y cierre callback/init siguen PASS.

Seis objetos devkitA64 O2/ISA PASS: buffer, vk_instance, backend, vma, lift_nro_io y lift_profile_integration; 0 MRS TPIDR_EL0 y cero instrucciones prohibidas restantes ([auditor?a](switch-isa.json)). S?mbolos C ?nicos y referencias al hook comprobados. Son componentes compilados de dos overlays coherentes por separado, sin enlazarlos como biblioteca: [alcance](switch-scope.json). No certifican la ABI del futuro candidato.

[Procedencia del header](vma-header-provenance.json), [patch generado](vma-stats-bounded.patch), [hook](hook-provenance.json), [hashes de fuentes](source-hashes.json), [hashes de objetos](switch-object-hashes.json) y [artefactos](artifacts.sha256) fijan lo probado. No hay validaci?n de consola ni diagn?stico causal de su OOM en este banco.

El JSON y el patch generado conservan los espacios finales originales de VMA/diff para preservar sus bytes y hashes. El control de whitespace excluye s?lo esos dos artefactos; fuentes y documentaci?n editada pasan sin exclusiones.
