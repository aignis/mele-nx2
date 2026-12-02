# Pruebas de la mañana

Actualización documental T1890, 2 de diciembre de 2026. Cupo: **15 NRO nocturnos activos en /switch/**; los archivados en /switch/old/ no cuentan. **Presencia remota y ocupación actual pendientes** de `nro-inventory-15.json`, todavía no publicado al preparar esta lista. Los recibos históricos no sustituyen ese inventario.

## Ruta principal

Cuatro ejecuciones: **133 → I02 → I03 → I04**. Usar los nombres exactos de la tabla, el mismo guardado y configuración, CPU de fábrica a 998 MHz; permanecer quieto un minuto en Normandy. Si falla 133 o I02, detener sus derivados; si falla I03, probar I04 solo si I02 funcionó. I05 es una comparación opcional independiente con I02. I01 no es requisito: su archivado está encargado a E4, pendiente de confirmar en el inventario.

Informar una sola vez al terminar: nombre probado, carga, paso del fallo si lo hay, aspecto de la escena y cifras visibles FPS/ms. No hacen falta cifras de los loaders. Avisar al finalizar antes de recoger los runs. El hito de estabilidad de diez minutos en la primera escena con telemetría sigue pendiente: el minuto de comparación no lo acredita.

## Lista y expectativas

Todos los nombres de esta tabla corresponden a rutas `/switch/<nombre>`. La base indica composición; para I02 el control práctico de la ruta principal es 133, sin exigir ejecutar I01. Las mejoras son **expectativas sin porcentaje ni mejora de FPS física acreditada**. Las puertas estáticas, ISA y SIZE no demuestran ejecución ni estabilidad en consola.

| Nombre exacto | Base | Cambio | Mejora esperada (sin medir) |
| --- | --- | --- | --- |
| 133-savedata-names-ME1.nro | 131 | Contrato de nombres de guardado, admite @ | Compatibilidad de guardado; referencia, sin promesa de FPS |
| I01-dispatch-control-ME1.nro | 133 | Control de caché indirecta aislado; archivado encargado | Control histórico anterior a cuota; no requerido |
| I02-quota-native-ME1.nro | I01 | Bypass de cuota nativa tras gates/cache hit; conserva cooperativa | Reducir coste en hits nativos |
| I03-immutable-fastpath-ME1.nro | I02 | Consulta inmutable al rechazo lector de caché | Reducir paso por ruta lenta |
| I04-memcmp-ME1.nro | I02 | memcmp exclusivo ON por compilación | Reducir coste de memcmp; no acumula I03 |
| I05-strlen-ME1.nro | I02 | strlen exclusivo ON | Reducir coste de strlen; no acumula I03/I04 |
| I06-packed-cache-ME1.nro | I02 | Payload packed32+32 exclusivamente ASM; conserva cuota | Reducir accesos de caché; no acumula I03/I04/I05 |
| I07-hit-prologue-ME1.nro | I06 | Prólogo hit abreviado opt-in | Reducir trabajo en hits; comparación con I06 |
| N01-139-no-stack-dmb-ME1.nro | 133 | Retira 374824 DMB seleccionadas de pila | Reducir coste de barreras de pila |
| N02-indirect-counter-ME1.nro | N01 | Contadores del despacho indirecto | Medir frecuencia; instrumentación con coste, sin ganancia esperada |
| N03-indirect-hash-ME1.nro | N02 | Hash de búsqueda indirecta | Reducir búsqueda; comparar con N02 |
| M01-140-no-corpus-dmb-ME1.nro | 133 | Retira 2069073 DMB seleccionadas del corpus | Medir coste de barreras; diagnóstico aislado |
| 128d-A-t351-only-ME1.nro | 128b-driver-profile-on133 | T351 solamente | Aislamiento diagnóstico; beneficio desconocido |
| 128d-B-hud-only-ME1.nro | 128b-driver-profile-on133 | HUD solamente | Aislamiento diagnóstico; beneficio desconocido |
| 131-work-ME1.nro | 127 + stat efectivo de 129 | Stat de guardado sin hooks 130 | Stat correcto; conservar hasta reemplazo físico completo |
| 128c-profile-visible-on133-ME1.nro | 128b sobre 133 | Perfil visible | Diagnóstico, sin mejora acreditada |
| 135-cached-upload-on133-ME1.nro | 133 | Selector cached upload + ring lazy 16 MiB | Explorar coste de upload; beneficio desconocido |
| 136-profile-owner-fixed-on133-ME1.nro | 128c | Libera propietario en inicializador antes de threadCreate | Permitir captura; no demuestra arreglo del cierre |

## Puertas y evidencia física

I06 tiene revisión final y arranque aceptados como PARTIAL_DIAGNOSTIC (`I06-packed-cache/review-final.txt`, `startup-review.txt`) e ISA PASS_ISA_ONLY (`isa.json`). NRO SHA256 `036d90b1398ff3e9246cd9e079c51796e6aef969d7eb86bdc33766b338883b0a`. Las etiquetas BLOCKED/PENDING antiguas en verification/startup se resuelven solo en el alcance de esos dictámenes; no son PASS global ni autorización FTP. Su presencia remota sigue pendiente del inventario.

I07 espera revisión final. Su preparación e ISA no sustituyen esa revisión; no incluirlo aún como paso de ejecución. No se espera su revisión ni FTP para entregar este documento.

133 es referencia física según la evidencia documental revisada, sin cierre completo de partida manual acreditado por el análisis de 131. En 131 se persistieron y reabrieron perfiles, sin payload de partida acreditado. A/B cargan partida según STATUS, sin FPS comparables. 128c rechaza propietario antes de capturar; 135 OFF/ON terminan antes de entrada guest acreditada; 136 entra en guest y alcanza 1420 frames, pero termina sin cierre. Estos resultados no prueban mejora de rendimiento.

Para N01/N02/N03/M01 e I01–I07 no hay prueba física acreditada en los metadatos de la clasificación. Las variantes de barreras son diagnósticas, con riesgo de cierre o corrupción por orden debilitado; no sustituyen un paso fallido. Conservar comparaciones con sus padres.

## Conservación y alcance

Conservar 133 y A/B como comparadores. 131 espera reemplazo físico completo del guardado; 128c/135/136 esperan retirada expresa. No inferir obsolescencia por numeración posterior. I01 tiene archivado encargado: no duplicarlo ni exigir su ejecución.

Fuera de revisión funcional en esta lista: `128b-driver-profile-on133-ME1.nro`, `130-bounded-dispatch-ME1.nro`, `132-cpu-memory-probe.nro`, `132b-cpu-memory-selfcheck.nro`, `KaiDump.nro`, `brewstore.nro`, `probe-cpp-core.nro`, `probe-fexcore-mov-r15.nro`, `probe-fexcore-mov-segments.nro` y `probe-jit-horizon-v2.nro`. Base, cambio y mejora no determinados aquí; conservar sin atribuirles prestaciones ni ordenar retirada.

Fuente de clasificación: `nro-retirement-review.json` (T1888), complementada por los dictámenes finales I06 y el estado I07 comunicado por el orquestador. Pendiente contrastar presencia, SIZE y archivado I01 con `nro-inventory-15.json`. Esta entrega no realiza FTP, compilaciones ni nuevas revisiones de código.
