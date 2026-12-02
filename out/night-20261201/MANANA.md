# Pruebas de la mañana

Ruta principal: cuatro ejecuciones, en este orden:

1. `/switch/133-savedata-names-ME1.nro`: referencia.
2. `/switch/I02-quota-native-ME1.nro`: control.
3. `/switch/I03-immutable-fastpath-ME1.nro`: comparar con I02.
4. `/switch/I04-memcmp-ME1.nro`: comparar con I02.

Usar el mismo guardado y configuración; permanecer quieto un minuto en Normandy. Si falla 133 o I02, detener los derivados. Si falla I03, probar I04 solo si I02 funcionó. Informar una sola vez al terminar: carga, aspecto de la escena y cifras visibles FPS/ms.

Cupo nocturno verificado: **9/10** NRO nuevos. I06 aún no entregado.

## Ruta opcional

`/switch/I05-strlen-ME1.nro`: I02 + strlen exclusivo, comparar con I02; sin acumular I03 ni I04.

Ruta diagnóstica opcional: `/switch/N01-139-no-stack-dmb-ME1.nro`, `/switch/N02-indirect-counter-ME1.nro` y `/switch/N03-indirect-hash-ME1.nro`, además de `/switch/M01-140-no-corpus-dmb-ME1.nro`. No usarlos como sustitutos de un paso fallido.

No se promete mejora de rendimiento ni estabilidad física.
