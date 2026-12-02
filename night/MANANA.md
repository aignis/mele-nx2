# Pruebas de la mañana

T1901, 2 de diciembre de 2026. Inventario `nro-inventory-15.json` actualizado contrastado: **10/15 nocturnos activos**, cinco plazas libres. I01 está archivado en `/switch/old/I01-dispatch-control-ME1.nro`; I07 tiene revisión e ISA aprobadas y está subido; recibos publicados en `94f2f6bb`, incluido `upload-receipt-I07.json` (SIZE 190664760).

Ruta principal: **133 → I02 → I03 → I04**; I05 e I06 opcionales, comparar cada uno con I02. Mismo guardado y configuración, CPU de fábrica a 998 MHz; permanecer quieto un minuto en Normandy. Si falla 133 o I02, detener derivados. Si falla I03, probar I04 solo si I02 funcionó. Informar nombre, carga/fallo, aspecto y FPS/ms visibles; no hacen falta cifras de loaders. El hito de diez minutos sin cuelgue con telemetría sigue pendiente.

## Candidatos activos

Nombres exactos bajo `/switch/`. Cada línea indica base, cambio y expectativa; **sin mejora física de FPS ni porcentaje acreditados**.

- `N01-139-no-stack-dmb-ME1.nro` — base 133; Retira 374824 DMB seleccionadas de pila; expectativa: Reducir coste de barreras de pila.
- `M01-140-no-corpus-dmb-ME1.nro` — base 133; Retira 2069073 DMB seleccionadas del corpus; expectativa: Medir coste de barreras; diagnóstico aislado.
- `N02-indirect-counter-ME1.nro` — base N01; Contadores del despacho indirecto; expectativa: Medir frecuencia; instrumentación con coste, sin ganancia esperada.
- `N03-indirect-hash-ME1.nro` — base N02; Hash de búsqueda indirecta; expectativa: Reducir búsqueda; comparar con N02.
- `I02-quota-native-ME1.nro` — base I01; Bypass de cuota nativa tras gates/cache hit; conserva cooperativa; expectativa: Reducir coste en hits nativos.
- `I03-immutable-fastpath-ME1.nro` — base I02; Consulta inmutable al rechazo lector de caché; expectativa: Reducir paso por ruta lenta.
- `I04-memcmp-ME1.nro` — base I02; memcmp exclusivo ON por compilación; expectativa: Reducir coste de memcmp; no acumula I03.
- `I05-strlen-ME1.nro` — base I02; strlen exclusivo ON; expectativa: Reducir coste de strlen; no acumula I03/I04.
- `I06-packed-cache-ME1.nro` — base I02; Payload packed32+32 exclusivamente ASM; conserva cuota; expectativa: Reducir accesos de caché; no acumula I03/I04/I05.
- `I07-hit-prologue-ME1.nro` — base I06; Prólogo hit abreviado opt-in; expectativa: Reducir trabajo en hits; comparación con I06. Revisión e ISA aprobadas; subido e inventariado. Comparación opcional contra I06, sin ganancia física atribuida.

I06: subida y SIZE 190664760 verificados en `upload-receipt-I06.json`, SHA256 `036d90b1398ff3e9246cd9e079c51796e6aef969d7eb86bdc33766b338883b0a`. Revisión/arranque aceptados PARTIAL_DIAGNOSTIC e ISA PASS_ISA_ONLY; no PASS global ni prueba física. N01/M01 son diagnósticos de barreras con riesgo de cierre o corrupción; no sustituyen un paso fallido.

## Referencias anteriores conservadas

- `133-savedata-names-ME1.nro` — base 131; Contrato de nombres de guardado, admite @; expectativa: Compatibilidad de guardado; referencia, sin promesa de FPS.
- `128d-A-t351-only-ME1.nro` — base 128b-driver-profile-on133; T351 solamente; expectativa: Aislamiento diagnóstico; beneficio desconocido.
- `128d-B-hud-only-ME1.nro` — base 128b-driver-profile-on133; HUD solamente; expectativa: Aislamiento diagnóstico; beneficio desconocido.
- `131-work-ME1.nro` — base 127 + stat efectivo de 129; Stat de guardado sin hooks 130; expectativa: Stat correcto; conservar hasta reemplazo físico completo.
- `128c-profile-visible-on133-ME1.nro` — base 128b sobre 133; Perfil visible; expectativa: Diagnóstico, sin mejora acreditada.
- `135-cached-upload-on133-ME1.nro` — base 133; Selector cached upload + ring lazy 16 MiB; expectativa: Explorar coste de upload; beneficio desconocido.
- `136-profile-owner-fixed-on133-ME1.nro` — base 128c; Libera propietario en inicializador antes de threadCreate; expectativa: Permitir captura; no demuestra arreglo del cierre.

133 es referencia física; A/B cargan partida sin FPS comparables. 131 acredita perfiles persistidos, no payload completo de partida. 128c rechaza propietario; 135 termina antes de entrada guest acreditada; 136 alcanza 1420 frames y termina sin cierre. 131 espera reemplazo físico completo; 128c/135/136 esperan retirada expresa. Otros NRO y herramientas del inventario quedan fuera de esta comparación, sin orden de retirada.

## Preparados offline y archivados

- `I01-dispatch-control-ME1.nro` — base 133; control de caché indirecta anterior a cuota nativa. Archivado según `archive-receipt-I01.json`; no requerido para probar I02.

Fuentes: inventario y recibos citados, `nro-retirement-review.json`, dictámenes finales I06. La presencia remota acredita instalación, no ejecución, estabilidad ni rendimiento. Sin FTP ni nuevas revisiones en esta tarea.
