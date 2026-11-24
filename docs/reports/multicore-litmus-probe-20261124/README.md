# Micro-probe multicore Switch 2, entrega 24-11-2026

Rama e1/multicore-litmus-probe desde
[b7c80611](https://github.com/aignis/mele-nx2/commit/b7c806118ef2da52b6038164e6ba0418f4a13e47).
Único NRO independiente; implementación, receta y documentación en
probe/multicore_litmus/. No se ha transferido ni ejecutado en Switch.

## Artefacto final

- NRO: /home/icasula/e1-multicore-litmus-20261124/project/multicore-litmus.nro
- Tamaño: 379077 B.
- SHA-256: 941d5ddf0a90cd107515ba3ab2ca14e0511a4b3a8bd3d3f87f2ef9b6f7ddcc63
- build_id: mc-133d1bfcadde5840
- ELF SHA-256: e5016a9625bbb6169bb1bfbcd901a406e5864a7d85636376fab422ed5069cfcb
- artifact.json incluye también la ruta UNC de lectura para Windows.

Esta es la salida del banco final; los directorios anteriores son iteraciones
locales y no deben usarse como entrega. No se añade el binario al repositorio;
permanece en ext4 con sus hashes verificables y listo para la transferencia futura
que se autorice. dist/07..09, integration/me1, switch-corpus.rsp y out/ original
no se han modificado. No FTP ni NRO del juego en esta tarea.

## Pruebas realizadas

```
python3 probe/multicore_litmus/verify.py /home/icasula/multicore-probe-NEW
```

PASS en toda la receta:
- Host: siete fases y cancelación; asignación de cores distinta para B1, los dos
  writers B2 y los dos readers B2; mismo core/prioridad en scheduler.
- Controles negativos de B2 y MP: detectados y primer testigo registrado.
- Errores inyectados de afinidad y arranque: ERROR explícito y cierre de workers.
- Persistencia: fichero ext4 real, fsync/append, escrituras cortas, EINTR y fallos
  inyectados de write/fsync. UI simulada solo en esa prueba host.
- ASan/UBSan host: PASS. No equivale a una prueba de memoria débil ARM.
- QEMU ARM64: siete fases + cancelación PASS, con B1 assembly y CACHE_FAST/STORE
  originales; plataforma/cores/prioridades simulados. No prueba Horizon ni TSO débil.
- DevkitA64 O2, -Wall -Wextra -Werror, TLS soft y -fno-strict-aliasing: PASS.
- check_nro NRO+ELF: PASS, plataforma Switch 2 OUN0, PIE y RELR.
- Auditoría ISA del ELF enlazado COMPLETO: PASS, 0 MRS TPIDR_EL0, 0 prohibidas.
- Disassembly confirma CNTPCT para tiempo y montaje SDMC del startup libounce.

Los logs, comandos, manifiesto de fuentes, procedencia y hashes acompañan esta
entrega. El verificador valida los hashes de los tres componentes reutilizados y
los cuerpos originales de las macros B2 (solo separador externo EOF normalizado) antes de compilar. Los commits originales
están enlazados en probe/multicore_litmus/provenance.json.

## Comportamiento esperado en Switch

Siete ventanas suman 15 s: B1 débil/STLR-LDAPR/DMB 3 s cada una; B2 2 s; B3
alineado/split 1,5 s cada uno; Horizon 1 s. Más resumen de 2 s, arranque y fsync:
objetivo normal 15–20 s, no duración hardware medida aún. La UI acepta + y todos
los workers se unen antes de liberar estado. Sin I/O en workers. Controlador
fijado al segundo core y prioridad 0x2c; ensayos de estrés a 0x3b; scheduler con
ambos workers a 0x2c en el primer core. SVC registra cores/máscaras/prioridades
reales al entrar y salir; discrepancias producen ERROR.

Pantalla: estado, iteraciones y violaciones por fase, resumen e indicadores de
metas/incompletos. sdmc:/me1/multicore-litmus.log se abre APPEND, guarda RUN_BEGIN,
PHASE_BEGIN/END, cada worker completo y RUN_END, con fsync inicial, por fase y al
cierre. Incluye build_id, ticks/frecuencia, muestras B1, avances distintos, hits,
misses, MP/torn, primer testigo y contexto SVC antes/después. Error de IO visible.

B1 usa publicaciones monotónicas sin reset/ack por vuelta: data posterior a flag
es legal; data<flag es fallo. Límite 10^9 y meta >=10^8 publicaciones/muestras
concurrentes, con presupuesto estricto por ventana. Si no alcanza la meta muestra
SMOKE_BELOW_1e8. Control débil sin testigo es inconcluso, no aceptación TSO.

B2 ejecuta las macros reales: writers en cores distintos y un reader por core,
con cesión periódica para no depender de time-slicing. B3 prueba mitades baja/alta
con ack por lector para evitar falsos torn por mezcla de versiones. En split,
ALTA relaxed NO publica; el reader alto adquiere también el commit BAJO antes
verificar MP. Horizon registra SWITCHING_OBSERVED o NONE_OBSERVED en esa ventana;
no infiere ausencia universal ni distingue quantum periódico de otra preempción.

Pendiente: ejecución y lectura del log en Switch. Este NRO es evidencia de
construcción/contratos; no declara cerrados los ensayos hardware ni los mínimos
de iteraciones del auditor. Ver el README del módulo para todos los contratos.
