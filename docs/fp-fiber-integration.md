# Aislamiento FP de fibras, 22-nov

Integra el parche revisado `out/inv-fp-fibers-0deedb7/proposed.patch` sobre
9358388. Se cotejaron los tres textos base antes de aplicar los hunks. Se reutiliza
ctx_switch y el banco del Investigador; no se introduce otro planificador.
ThreadCtx pasa de 624 a 640 bytes en ambas declaraciones C. Los offsets antiguos
se conservan; FPCR=624, FPSR=632 y sizeof=640 quedan fijados por asserts.

`run.sh` reproduce 35/36 fallos en el original y en cada correccion parcial;
la correccion completa pasa 36/36. `object-check.sh` reproduce 35/36 fallos con
el objeto del enlace anterior. Su copia adaptada al objeto nuevo pasa 36/36.
Se preservan registros del llamador. Logs originales y adaptados conservados
en `out/fp-fibers-integration`, separados por caso.

Banco reutilizable: `scripts/check_fp_fibers.py`, con probe.c/caller.S originales
versionados. Dos positivos (ASM actual y objeto real) pasan; tres negativos que
omiten FPCR, FPSR o ambos reproducen 35/36 fallos cada uno. Los 61 opcodes de
ctx_switch coinciden entre objeto probado y ELF nuevo. Compila tambien la otra
declaracion C de runtime/bare. Resultados y hashes en `fp-fiber-results.json`.

El directorio nuevo build-ME1-CPU-M1-FP reconstruye todos los objetos dependientes.
La guarda del enlace registra sw_threads_asm.o y lift_threads.o antes y despues;
el primero coincide por SHA-256 con el objeto probado. El NRO anterior
ME1-CPU-M1 queda como evidencia anterior al arreglo, no candidato vigente.

Pendientes: ejecucion Horizon, cruces guest/HLE completos y politica FP inicial
de contextos recien creados. El banco usa entrada guest C y marcadores HLE reales;
no acredita equivalencia MXCSR completa, aritmetica completa ni estado FP de todas
las rutas. F22 archivado se conserva y no contiene esta correccion. No hubo FTP.
