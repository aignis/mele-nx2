# Pruebas de la mañana

Ruta corta, máximo cuatro ejecuciones: **133 -> I02 -> I03 -> I04**. Misma configuración, CPU de fábrica998MHz, mismo guardado y punto en Normandy. Permanecer quieto un minuto tras aparecer la escena; si falla133 o I02, detener sus derivados; si falla I03 pero I02 funciono, puede probarse I04.

1. `/switch/133-savedata-names-ME1.nro`: referencia.
2. `/switch/I02-quota-native-ME1.nro`: control comun de I03 e I04.
3. `/switch/I03-immutable-fastpath-ME1.nro`: comparar con I02.
4. `/switch/I04-memcmp-ME1.nro`: I02 mas memcmp exclusivo activo por compilacion; comparar con I02, sin acumular I03.

Comunicar una sola vez: nombre probado, si cargó y en qué paso falló si procede, aspecto de la escena y cifras visibles FPS/ms del overlay. No hacen falta fotos, cálculos ni cifras de los loaders. Avisar al finalizar antes de recoger los runs por FTP.

Cupo nocturno verificado: **9/10** nuevos. I01,I02,I03 pesan190664760bytes cada uno; SHA256 respectivos07be2272…,4bbbc087…,6fdb49be…. Recibos `upload-receipt-I01.json`, `upload-receipt-I02.json` y `upload-receipt-I03.json`. Puertas estáticas y bancos aprobados; PARTIAL_DIAGNOSTIC, sin estabilidad ni mejora física acreditadas. Los datos recogidos del133 no prueban frecuencia de hits/misses ni activación física de cuota/gates.

## Ruta opcional

Fuera de las cuatro ejecuciones: `/switch/N01-139-no-stack-dmb-ME1.nro`, `/switch/N02-indirect-counter-ME1.nro`, `/switch/N03-indirect-hash-ME1.nro` y `/switch/M01-140-no-corpus-dmb-ME1.nro`. N01 retira barreras de pila; N02 añade contador condicionado; N03 añade hash inmutable; M01 retira todas las DMB del corpus como diagnóstico aislado. Pueden causar cierres o corrupción por orden debilitado. No usar como sustitutos de un paso fallido; conservar las comparaciones de sus padres. N03 pesa190664760bytes, los otros189616184bytes. Recibos adicionales `upload-receipt-t1754.json`, `upload-receipt-t1769.json` y `upload-receipt-N03.json`.

I04 entregado con SIZE190664760 y tres dictamenes aprobados; recibo upload-receipt-I04.json. Sin promesa de FPS ni estabilidad. No ejecutar archivos de candidatos antiguos por similitud de nombre.


I05 (opcional): /switch/I05-strlen-ME1.nro, comparación aislada I02 + strlen exclusivo, sin acumular I03 ni I04. Recibo upload-receipt-I05.json; SIZE 190664760, SHA256 da7d1dd7…. Puertas aprobadas; sin promesa de FPS.
