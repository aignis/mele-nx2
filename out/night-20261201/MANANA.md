# Pruebas de la mañana — lote nocturno

Actualizado: 1-dic 23:21 UTC. Nuevos NRO verificados en SD: **0/10**. Inventario FTP confirmado: `/switch/133-savedata-names-ME1.nro`. Los 139/140 corregidos est?n preparados localmente, sin subir: faltan aprobaci?n de arranque y revisi?n final ligadas a sus hashes. No ejecutar los intentos rechazados ni interpretar los nombres reservados como entregas. 141 sigue sin exclusividad acreditada.

## Ruta corta — hasta cuatro ejecuciones

1. **133 de referencia ya probado.** Mismo guardado y punto en Normandy para todas las comparaciones. Selecciona la carga habitual con el mando y confirma con A. Una vez visible la escena, permanece quieto 60 segundos. Indica si cargó, si se ve bien y las cifras que muestre el overlay. El equipo recoge los registros por FTP al confirmar que terminaste.
2. **139 pendiente de puertas y subida.** Nombre reservado: `N01-139-no-stack-dmb-ME1.nro`; no est? en SD. Retira DMB de pila identificada; una direcci?n de pila puede escapar y compartirse. Arranque f?sico sin acreditar. Tras confirmar su entrega, repetir el mismo guardado/punto que 133 y permanecer quieto 60 segundos.
3. **140 solo medici?n, pendiente de puertas y subida.** Nombre reservado: `M01-140-no-corpus-dmb-ME1.nro`; no est? en SD. Experimento aislado, no un pelda?o acumulativo: retira todas las DMB del corpus y debilita accesos compartidos/no alineados y fences. Puede cerrar o corromper la imagen; arranque f?sico sin acreditar. Tras confirmar entrega, mismo guardado/punto y 60 segundos quieto. Orden previsto: 133 ? 139 ? 140; nunca combinar variantes.
4. **Laboratorio renderer pendiente.** No hay todavía un NRO laboratorio entregado. Se indicará su nombre verificado y orden de opciones cuando exista.

No hay pruebas nuevas que hacer todavía. Estos huecos no son nombres de NRO ni confirmaciones de subida.

## Árbol de decisión

- Si el 133 no carga o se ve distinto de la referencia conocida, detén la comparación y comunica eso.
- Los retrocesos entre peldaños se añadirán con nombres realmente entregados y su parentesco. No usar todavía un N03/N04/N05 hipotético.
- Si un candidato se cierra, no repetirlo: anota cuál y en qué paso. El equipo recoge los registros disponibles; el siguiente candidato de control quedará indicado aquí.

## Laboratorio — opciones y orden

Ninguna opción entregada todavía. Todas deben arrancar en OFF; abrir menú rápido existente con ZL+ZR+Minus. Al entregarse, esta sección indicará cada opción, botones reales de selección, espera, orden y la cifra que debería variar (ms/frame, ms principal, ms renderer o MiB de flush/scan/subida). Sin predicciones de FPS no medidas. Cambios seguros solo entre frames; referencia OFF restaurable.

## Ruta larga opcional

Sin candidatos adicionales elegibles todavía. El aislado 140 se marcará «solo medición» y no formará parte de la escalera CPU. Los candidatos que no pasen expediente, revisión e ISA no aparecen como ejecutables en SD.

## Recogida y comunicación

Para cada ejecución comunica solo: nombre, si cargó, si se ve bien y cifras visibles del overlay. Confirma fin de la prueba; después el equipo recoge y archiva los logs mediante tools/sw2_ftp. No hacen falta fotos, cronometraje de FPS ni cálculos de registros por tu parte.
Actualizacion tecnica: 139 ccc04f16 y 140 688ddaef corregidos localmente, con wrappers restaurados. Aun NO subidos: ISA derivada publicada; pendientes aprobacion de arranque y revision final para estos hashes. Ninguna ejecucion nueva se anade a la ruta corta hasta verificar la entrega en SD.
