# Pruebas de la ma?ana

Ruta corta de cuatro ejecuciones: 133 ? N01 ? N02 ? N03. Misma configuraci?n, CPU de f?brica 998 MHz, mismo guardado y punto en Normandy; permanecer quieto 60 segundos tras aparecer la escena.

1. /switch/133-savedata-names-ME1.nro: referencia. Si falla, detener.
2. /switch/N01-139-no-stack-dmb-ME1.nro: barreras de pila retiradas; riesgo de orden compartido debilitado, cierre o corrupci?n visual. Si falla, detener escalera.
3. /switch/N02-indirect-counter-ME1.nro: N01 m?s contador1a condicionado. OFF congela contador; ON conserva incremento y callback cada 65536. Si falla, detener.
4. /switch/N03-indirect-hash-ME1.nro: N02 m?s hash1b inmutable, comparaci?n completa de clave y fallback binario tras 16 sondas. +1 MiB RO puede perjudicar localidad; ganancia y estabilidad f?sicas desconocidas. Si falla, detener.

M01-140-no-corpus-dmb-ME1.nro queda opcional, solo medici?n aislada; no forma parte de estas cuatro ejecuciones ni sustituye un pelda?o fallido. Retira todas las DMB del corpus y debilita orden compartido, no alineados y fences.

Anotar nombre, paso, si carg?, aspecto y cifras visibles del overlay. Confirmar fin de prueba antes de recoger logs; no hacen falta fotos ni cronometraje de FPS. Sin nuevas exigencias de FPS del loader2. Las puertas est?ticas no acreditan estabilidad f?sica, beneficio ni equivalencia TSO. PARTIAL_DIAGNOSTIC; procedencia heredada incompleta y cuota nativa no resuelta, sin cambios de cuota en N03.

Cupo tras N03: 4/10 NRO nuevos. Recibo upload-receipt-N03.json: SIZE remoto 190664760; SHA256 e32f3d66b43baeafb52cabcd18ebab0a143e864eac275c91d8ff732c659a02a9. Recibos anteriores upload-receipt-t1754.json y upload-receipt-t1769.json conservados. Laboratorio renderer separado.
