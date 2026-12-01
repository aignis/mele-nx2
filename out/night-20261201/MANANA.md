# Pruebas de la mañana — lote nocturno

Entregados y verificados: 2/10 NRO nuevos. Recibo: upload-receipt-t1754.json; SIZE remoto 189616184 bytes por candidato. Puertas de revisión, arranque estático e ISA aprobadas para los hashes ccc04f16 y 688ddaef. Estabilidad física y rendimiento pendientes; procedencia heredada parcial (PARTIAL_DIAGNOSTIC).

Orden obligatorio: 133 → N01 → M01. Misma configuración, CPU de fábrica 998 MHz, mismo guardado y punto en Normandy; cargar con el mando habitual y permanecer quieto 60 segundos tras aparecer la escena.

1. Referencia: /switch/133-savedata-names-ME1.nro. Si no carga o se ve distinto de la referencia conocida, detener comparación.
2. /switch/N01-139-no-stack-dmb-ME1.nro: diagnóstico 139. Retira DMB de pila identificada; un puntero de pila puede escapar y compartirse. Riesgo de cierre o corrupción visual por orden debilitado; arranque físico pendiente.
3. /switch/M01-140-no-corpus-dmb-ME1.nro: SOLO MEDICIÓN, aislado, no acumulativo. Retira todas las DMB del corpus; debilita accesos compartidos/no alineados y fences. Riesgo de cierre y corrupción visual; no acredita TSO ni estabilidad. Nunca combinar variantes.

Si un candidato se cierra, no repetirlo: anotar nombre y paso. Comunicar nombre, si cargó, si se ve bien y cifras visibles del overlay. Confirmar fin de prueba; el equipo recoge y archiva los logs mediante tools/sw2_ftp después, nunca con el run activo. No hacen falta fotos ni cronometraje de FPS.

No hay laboratorio renderer ni otros candidatos entregados todavía. Sus opciones deberán arrancar OFF; se documentarán al entregarse. No usar nombres hipotéticos ni intentos rechazados. No atribuir rendimiento ni equivalencia de memoria a QEMU.
