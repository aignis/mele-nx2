# Corrección de parada real LRU (#619), pendiente de revisión independiente

Delta sobre 9c37e40b. No se compone ni despliega un NRO desde esta entrega.

## Causa y corrección

La cabecera pristine f952 usa `std::is_same_v<std::invoke_result<Func,ObjectType>,bool>`:
compara la estructura del trait, por lo que nunca detecta un callback booleano.
Los true de la guarda se ignoraban y el recorrido continuaba hasta agotar el LRU.
El overlay preventivo genera `common/lru_cache.h` con
`std::invoke_result_t<Func&,ObjectType&>`. Usa los tipos reales del callable y del
argumento lvalue; solo un retorno exactamente bool activa la parada true.
El upstream de disco queda intacto. No cambia el layout de LRU ni de sus consumidores.

## Consumidores revisados

Búsqueda completa de ForEachItemBelow en src del upstream y overlays:
BufferCache::RunGarbageCollector devuelve bool: true para cuota o guarda 512,
false para continuar. La muestra seca de E3 devuelve void y recorre el LRU activo.
TextureCache::GarbageCollect y GarbageCollectSamplers usan callbacks bool, true
solo al agotarse num_deletions y false para continuar. Corregir la parada evita
las visitas posteriores a cuota; conserva sus decisiones y sus callbacks.
El iterador sigue guardando next antes de llamar, por lo que borrar el elemento
actual sigue permitido. No se cambia la prueba de antigüedad ni el orden LRU.
Se recompilaron buffer_cache.cpp y texture_cache.cpp (todos los consumidores de
ForEachItemBelow), además de buffer/vk_instance por el banco heredado.
Las otras unidades conservan exactamente el layout de sus cabeceras ABI heredadas.

## Visitas reales y GC_END v3 sin cambiar payload

El contador host `lru_visits` se incrementa al entrar en el callback, antes de
cualquier retorno. `scan_guard` y `quota_guard` identifican retornos de parada.
Cada uno se cuenta sin consultar el Buffer ni ejecutar los trackers del candidato.
Examined = visits - scan_guard - quota_guard, siempre <=512; guards sum <=1.
Las guardas están instrumentadas en el overlay productivo, solo bajo HOST_TEST.
GC_END.candidates conserva su significado v3: examined + scan_guard. Como la cuota
se comprueba antes del contador de escaneo, visits = GC_END.candidates + quota_guard.
No se presenta candidates como un contador universal de visitas. Stop 1 es límite,
0 cuota y 2 fin del LRU. No se añade un evento ni se modifica la ABI del simulador.

Normal: 585 elementos elegibles, 513 visitas = 512 examinados + 1 scan guard;
2 expulsados y 510 omitidos, GC_END.candidates=513, stop=1.
Cuota: cola de 640, 129 visitas = 64 omitidos + 64 expulsados + 1 quota guard;
GC_END.candidates=128, stop=0. Las omisiones no gastan cuota.
Solo omisiones: cola de 640, 513 visitas = 512 omitidos + 1 scan guard;
GC_END.candidates=513, stop=1. El final de la cola permanece registrado.
La corrida normal conserva las comprobaciones de reconstrucción byte a byte,
DMA heredado, barrido seco y cadencia de 33 submits de la entrega anterior.

El control CPU con la cabecera pristine reproduce 585 visitas y 73 true ignorados;
la cabecera generada produce 513 y un solo true. También pasan callbacks void,
callback lvalue con argumento por referencia, borrado del actual y corte por edad.
El objeto devkitA64 O2 de esos contratos compila y tiene cero MRS TPIDR_EL0;
no sustituye la auditoría ISA del NRO que componga E2.

## Simulador de E1 y procedencia

Cada traza original se pasa por el predictor sin cambios de E1 en 92cce005.
El adaptador E3 solo registra layouts/nombres de los kinds aditivos 11–14 de
9c37e40b: transporta/valida sus bytes y el predictor los ignora, sin cambiar política,
victimas, contadores o predicciones. No se filtran ni reescriben los ficheros binarios.
Las tres comparaciones pasan, incluidas todas las decisiones y GC_END. Resúmenes
legibles y salidas completas comprimidas están en cada carpeta. Los ficheros de
E1 no se modifican. El SHA del fuente importado está en lru-verify.json.
Todas las trazas terminan final=1, cero pérdidas, cero errores fsync y cero nuevos VUID.

Banco: `/home/icasula/e3-gc-lru-stop-20261124`, ext4, clang++-19/libc++, VMA/lavapipe.
Reproducir: `python3 scripts/t8_gc_lru_stop_test.py <directorio-ext4-nuevo>`;
verificar: `python3 scripts/t8_gc_lru_stop_verify.py <directorio>`.
El verificador repite además el control pristine y el contrato compartido corregido.
Comandos exactos, hashes de fuentes, ELF, trazas y objeto Switch incluidos.

El control negativo pasa la traza anterior de 9c37e40b por el mismo simulador:
reproduce exactamente GC_END registrado=585 frente a calculado=513, con las mismas
512 decisiones. Así no se ha silenciado la discrepancia para aceptar la traza nueva.

Alcance del límite: selección de víctimas. El barrido seco de telemetría de
9c37e40b continúa completo cada 32 submits, con callback void. No se afirma que
todo el trabajo de RunGarbageCollector esté limitado a 512 visitas: ese muestreo
periódico conserva su contrato de edad/elegibilidad sobre todos los buffers activos.
