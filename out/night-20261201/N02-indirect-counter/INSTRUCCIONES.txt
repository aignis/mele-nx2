# Pruebas de la ma?ana

Ruta corta: 133 ? N01 ? N02 ? M01. M?ximo cuatro ejecuciones. Misma configuraci?n, CPU de f?brica 998 MHz, mismo guardado y punto en Normandy; permanecer quieto 60 segundos tras aparecer la escena.

1. /switch/133-savedata-names-ME1.nro: referencia. Si falla, detener comparaci?n.
2. /switch/N01-139-no-stack-dmb-ME1.nro: diagn?stico de barreras de pila. Riesgo de orden compartido debilitado, cierre o corrupci?n visual.
3. /switch/N02-indirect-counter-ME1.nro: N01 m?s ?nicamente contador condicionado. OFF congela el contador; ON incrementa y conserva callback cada 65536. Ganancia desconocida; hereda el riesgo de orden de N01. Prueba f?sica pendiente.
4. Si N02 funciona: /switch/M01-140-no-corpus-dmb-ME1.nro, SOLO MEDICI?N aislada, no acumulativa; retira todas las DMB del corpus y debilita orden compartido, no alineados y fences. Si N02 falla: repetir N01 ocupa este cuarto puesto y no ejecutar M01.

Si N01 falla, detener la escalera. Anotar nombre, paso, si carg?, aspecto y cifras visibles del overlay. No repetir candidatos fuera del protocolo anterior. Confirmar fin de prueba antes de recoger logs; no hacen falta fotos ni cronometraje de FPS.

Cupo tras entrega N02: 3/10 NRO nuevos. Recibos upload-receipt-t1754.json y upload-receipt-t1769.json; SIZE 189616184 bytes por candidato. N02 SHA256 4f5968318f4136cdf66e4b311e8979491d3bfd9092b6c85589a995f0f839a77f. Puertas est?ticas y bancos aprobados; estabilidad f?sica y rendimiento pendientes. PARTIAL_DIAGNOSTIC, sin equivalencia TSO acreditada. Laboratorio renderer preparado aparte, no incluido.
