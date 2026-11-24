# B1: RBP como índice de arena guest (decisión #602)

Delta experimental sobre [749808a7](https://github.com/aignis/mele-nx2/commit/749808a7a36753a681c886879f2b78ee4e3a7c1d),
comparado con el código y banco de [790422fb](https://github.com/aignis/mele-nx2/commit/790422fbf266d7d2b67b12ceaad118f7800c4bdf).
749808a7 solo añadió documentación a ese código. Sin integración ni NRO.

## Cambio y selección

B1 incluye RBP como base o índice en accesos reales a la arena guest. El pase
reconoce ahora los operandos indexados y valida su expresión. Para índices no
aplica la exención de frame: RSP+RBP no demuestra memoria privada. Solo añade
barreras nuevas cuando la base ARM es x28 o un ADD inmediatamente anterior
materializa x28 en el registro base del acceso. El resto se diagnostica, no se
atribuye silenciosamente a arena ni a contexto. La política previa de base-RBP,
las entradas CFG y la preservación de destinos numéricos se conservan.

El patrón de contexto interno exige una secuencia exacta: llamada a
_recomp_guest_context_v2, copia x6=x16, restauración de x16/x30 y únicamente
escrituras de flags en x6+0x9c/0x9d hasta el acceso. No es una exclusión global
por usar x6. Fuera de esos patrones la clasificación es indeterminada y se emite
en index_diagnostics del manifiesto, aunque el acceso ya estuviese ordenado.
PREFETCHW emitido como NOP y LEA [8*RBP] no se tratan como accesos de memoria.

## Delta medido respecto a 790422fb

| Tipo | DMB nuevas | Posición |
| --- | ---: | --- |
| Carga GPR | 6 | ISHLD posterior |
| Carga vectorial | 122 | ISHLD posterior |
| Store GPR | 2 | ISH previo |
| Store vectorial | 4 | ISH previo |
| Total | 134 | +536 B de .text |

581.203 barreras anteriores conservadas; total 581.337. Solo 12 objetos difieren
del banco anterior; 454 se copian y comparan byte a byte. index-added-sites.json
identifica cada instrucción nueva. El contraste por fichero, función, PC y
ARM contra los 199 avisos guardados coincide exactamente: 134 de arena reciben
barrera y los 65 x6 conservan el patrón de helper, sin omisiones ni extras en
ese conjunto conocido (prior-alert-coverage.json). index-summary.json confirma que no se añadió
ninguna barrera a accesos con base x6 ni se retiraron barreras previas.

## Regresiones y ensamblado real

Las fuentes guest y sus lowerings se extraen de las copias originales selladas:

- code_018 / 0x110912: VMOVUPS [RDI+RBP+0x14], X0; ISH antes de STR Q0.
- code_022 / 0x14a041: VMOVUPS X2, [RSI+RBP]; ISHLD después de LDR Q2.
- code_012 / 0xb92d5: MOV [RSP+RBP-0x20], BL; ISH antes de STRB W20.

Las tres fallan el criterio de barrera con el reescritor fijo 790422fb y pasan
con el nuevo. Se ensamblan las variantes anterior/corregida con devkitA64 O2.
QEMU ARM64 ejecuta los tres lowerings corregidos y verifica los bytes/direcciones
resultantes. Esto no demuestra orden débil ni mide FPS. Las dos escrituras de
flags del control code_013 / 0xbfbb8 (línea 27540 del banco anterior), y las dos
del bloque vecino 0xbfbbb, permanecen idénticas, sin DMB espurias. Se prueba además
un x6 no demostrado y un índice con frame establecido. Suite unitaria: 12 PASS,
incluida dirección materializada LD1R y rechazo de expresión no soportada.

Código máquina del delta: 996,819 instrucciones originales y 75.024 destinos
locales comparados, más todas las relocaciones de .text, contra el banco anterior
validado por hashes. Ninguna instrucción original se retira; solo DMB adicionales.
ISA del archivo de los 12 miembros recompilados: PASS, 0 MRS TPIDR_EL0 y 0 prohibidas.
La prueba de destinos enlazados en un ELF final y la cobertura de tablas/expresiones
fuera de las formas reconocidas siguen siendo una revisión separada pendiente.

## Clasificación y límites pendientes

Entre las instrucciones PLAIN indexadas reconocidas, se registran 337 accesos
con base x28 y 65 coincidencias del patrón exacto de contexto de flags; cero
indeterminados para ese conjunto reconocido. No se presenta como inventario
independiente cerrado de todos los operandos y formas ARM.

Solo dos avisos de x6 tienen aquí confirmación independiente del Investigador
(code_013 / 0xbfbb8). Los otros 63 siguen pendientes de su contraste por procedencia,
aunque el patrón experimental los clasifique como contexto. Se enumeran uno a uno
en x6-independent-review.json. No se añade ninguna barrera nueva en esos 65 accesos.
El coste guest de las 581.337 DMB no se ha medido. La sonda hardware no valida la
transformación del corpus. La entrega queda en rama experimental para revisión.

## Reproducción y procedencia

Banco final: /home/icasula/e1-b1-index-final2-20261124.
Banco baseline: /home/icasula/e1-b1-review425-final3-20261124.
Input original: /home/icasula/e1-b1-real-corpus-20261124.
No se modifica ninguno de esos inputs, el corpus original, switch-corpus.rsp,
la raíz Windows, el runtime cooperativo ni integration/me1.

```
python3 tools/rewrite_rbp_tso.py /home/icasula/e1-b1-real-corpus-20261124/sources /home/icasula/b1-index-NEW/sources --inventory /home/icasula/e1-b1-real-corpus-20261124/inventory-paths.json
python3 tests/b1_index_delta.py /home/icasula/b1-index-NEW
B1_BASELINE=/home/icasula/e1-b1-review425-final3-20261124 python3 tests/b1_review425.py /home/icasula/b1-index-NEW
python3 tests/b1_index_regressions.py /home/icasula/b1-index-regressions-NEW
```
