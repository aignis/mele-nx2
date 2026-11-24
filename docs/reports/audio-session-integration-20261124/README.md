# Cierre fuente de diagn?stico de audio

Base b7c80611; commits selectivos de identidad 7faf1392 y de instrumentaci?n/lector 2775df19 y da367fc7. No incorpora instrumentaci?n VMA ni build NRO.

El sampler existente es el ?nico lector: reloj monot?nico en ms, primer lote inmediato y posteriores cada 5 s como m?nimo; se ejecuta antes de comprobar la ventana diagn?stica y tambi?n con LIFT_NOLOG si ME1_AUDIO=1. Al parar el sampler emite un snapshot final antes de RUN_END. Cada l?nea lleva build y run. El sink usa el log upstream existente, abre/escribe/cierra por lote sin fsync; el presupuesto por sesi?n es 1 MiB de audio, con 64 KiB reservados al lote final, y los marcadores quedan fuera del presupuesto. El lector agrupa en 64 KiB y descarta el lote si desborda; errores de escritura pueden dejar un lote incompleto y el campo records permite detectarlo. El l?mite contabiliza bytes intentados, incluso en caso de error. Una interrupci?n anormal puede perder el ?ltimo intervalo y no invoca operaciones desde excepciones.

?ltimo c?digo y sitio se publican juntos en un ?nico at?mico de 64 bits; los contadores restantes siguen siendo acumulados no transaccionales. La prueba concurrente verifica la coherencia de la pareja.

Evidencia en logs: suite de componente con backend y HLE activos, reader, OFF 402 checks e ISA; suite de audio incluye test_core.c sin cambios; sesiones normales e incompletas; l?mites, snapshot final e identidad de todas las l?neas. El arn?s de IO compila lift_nro_io.c real con ME1_AUDIO=1, LIFT_NOLOG y diagn?stico apagado y ejecuta el sampler con mocks de Switch. Compilaci?n devkitA64 de lift_nro_io.c tambi?n PASS; no se ha validado en consola ni construido artefacto oficial.
