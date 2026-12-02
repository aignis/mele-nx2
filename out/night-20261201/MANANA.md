# Pruebas de la ma?ana

Ruta corta maxima de cuatro ejecuciones: 133 -> I01 -> N02 -> N03. Misma configuracion, CPU de fabrica 998 MHz, mismo guardado y punto en Normandy; permanecer quieto 60 segundos tras aparecer la escena.

1. /switch/133-savedata-names-ME1.nro: referencia. Si falla, detener.
2. /switch/I01-dispatch-control-ME1.nro: control sobre 133 con todas las DMB conservadas y dispatcher contador1a+hash1b. No permite atribuir ganancia individual al contador o hash. Si falla, detener.
3. /switch/N02-indirect-counter-ME1.nro: N01 mas contador1a condicionado. Si falla N02, no ejecutar N03.
4. /switch/N03-indirect-hash-ME1.nro: N02 m?s hash1b inmutable, comparaci?n completa de clave y fallback binario tras 16 sondas. +1 MiB RO puede perjudicar localidad; ganancia y estabilidad f?sicas desconocidas. Si falla, detener.

N01-139-no-stack-dmb-ME1.nro y M01-140-no-corpus-dmb-ME1.nro quedan opcionales, fuera de las cuatro ejecuciones. Ambos debilitan barreras; no sustituyen un paso fallido.

Anotar nombre, paso, si carg?, aspecto y cifras visibles del overlay. Confirmar fin de prueba antes de recoger logs; no hacen falta fotos ni cronometraje de FPS. Sin nuevas exigencias de FPS del loader2. Las puertas est?ticas no acreditan estabilidad f?sica, beneficio ni equivalencia TSO. PARTIAL_DIAGNOSTIC; procedencia heredada incompleta y cuota nativa no resuelta, sin cambios de cuota en N03.

Cupo tras I01: 5/10 NRO nuevos, listado SD contrastado en sd-list-I01.json. Recibo upload-receipt-I01.json: SIZE remoto 190664760; SHA256 07be2272ea3355f0d38bccc363c0af52dfd1c3d84a0559617fda49ca3fbc9e54. Recibos anteriores conservados. Laboratorio renderer separado.
