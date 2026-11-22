# Corte PF/OF v2 para revision independiente

Implementacion `6132d4a`, politicas de prueba preservadas en `db53b40`, rama `e1/pfof-review-fix`, worktree
`V:/masseffect/me1-sw2/out/wt-job-memory`. Este corte atiende la decision341;
no es un candidato aprobado del juego. Resultados y procedencia en
[pfof-review-v2-results.json](pfof-review-v2-results.json).
Evidencia local: `V:/masseffect/me1-sw2/out/pfof-review-v2`.

## Accessor y liveness

`_recomp_guest_context_v2` obtiene directamente el puntero host por TLS en ASM.
Solo modifica x16: no llama a C, no usa pila, no guarda vectores y no escribe
FPCR, FPSR ni NZCV. El camino activo y el fallback main estan comprobados.
En Linux usa TPIDR_EL0 y relocaciones TLSLE. En Switch usa TPIDRRO_EL0,
la carga del TP a +504 y las mismas relocaciones TLSLE que el compilador.
El gate estatico exige que el `__aarch64_read_tp` del ELF Switch enlazado
coincida con esa secuencia; no se presupone que todo libnx futuro mantenga el
mismo detalle interno. Los hashes fijan el binario y las herramientas probadas.
FS:[0x70] sigue siendo numerico guest; x27 conserva FS y x18 permanece reservado.
No se conserva un alias v1 que permita enlazar inadvertidamente consumidores v1.

Se reutiliza `analyzeBlockFlagLiveness` existente mediante un adaptador publico.
CALL es lector para preservar PF/AF observables en el puente host. El bloque
termina con flags vivos; lo desconocido sigue siendo conservador. Los tests Go
comprueban que un productor sobrescrito omite flags y que CALL y las fronteras
conservan la materializacion. No hay una nueva heuristica ni medicion de ciclos.
La preparacion sin --pfof sigue compilando y pasando sus tests; ese helper
conserva su modo anterior, sin etiquetar sus objetos como ABI v2.

## Contrato de estado y rechazo de mezclas

Identificador exacto: `ME1CPU2:NZCV_OF:PF_AF_DF_HOST:X87_F64:MMX_SEPARATE:MXCSR_RC_FTZ:CTX832`.

- NZCV canonico: N=SF, Z=ZF, C=!CF, V=OF. PF/AF/DF host en 0x9c/0x9d/0x9e;
  espejo NZCV en 0x330; contexto832B. ThreadCtx de scheduler permanece640B.
- x87 reutiliza el modelo historico: ocho doubles en 0x2a0, top en0x2e0,
  CW/SW en0x2e4/0x2e6. FRNDINT usa CW; x87RoundBegin ahora lee el contexto host,
  eliminando su lectura residual de FS70. No modela precision80, tags ni todas
  las excepciones. La procedencia historica del prefijo esta verificada por el
  Investigador segun341; ello no acredita esta semantica.
- MMX usa ocho uint64 en0x2f0, separados del banco x87. Esto describe el backend
  reutilizado; no acredita el alias arquitectonico x87/MMX de x86.
- MXCSR tiene su campo32 en0x2e8; el lowering reutilizado aplica RC/FTZ a FPCR.
  No se afirma equivalencia completa de DAZ, sticky flags o excepciones.
- DF es un byte0/1 por contexto; CLD/STD, strings y PUSHFQ/POPFQ lo usan. Su
  almacenamiento y preservacion se prueban con DF opuesto entre fibras.

El helper opt-in etiqueta sus objetos ELF en `.me1.cpuabi`; el runtime declara
el mismo contrato. El guard rechaza ausencia o cualquier ID distinto, sin
exenciones por hash. Host y Switch ejecutan el gate antes del enlace incluso
sin LINK_VERIFY. El enlace guardado tambien verifica ABI antes/despues junto a
sus snapshots de hashes. No basta con renombrar un objeto antiguo.

`link-abi-preserved` conserva un enlace real positivo y dos negativos (sin etiqueta,
ID incorrecto) con los hashes de sustitucion explicitamente permitidos: los
rechaza el ABI. `real-mix-controls.json` rechaza mezclar el objeto emitido pequeno
con code_012 del relift bloqueado. `make-abi` ejecuta el guard obligatorio real
del Makefile host y conserva positivo y rechazo de esa mezcla.

## Bancos ejecutados

- `operands-complete`:253 casos/4048 comprobaciones de flags definidos, cero
  diferencias x86 nativo/AArch64-QEMU. Incluye inmediatos y temporales del lowering,
  AH/BH y CH/DH, destinos memoria sin LOCK, COMISS/COMISD y FCOMI/FUCOMI con
  operandos dirigidos incluyendo NaN, FCMOVU/NU (paridad/no paridad), CMOVP/NP
  memoria16/64 y SETP/NP memoria. Compara tambien memoria y RAX donde corresponde.
  El x87 nativo se inicializa en el fixture; FNINIT no se presenta como lowering
  validado. El corpus anterior181 queda conservado dentro de esta ampliacion.
- `gates-complete`:640 SETcc, PUSHFQ mascara0x8d5 y768 Jcc/CMOVcc sin diferencias.
  Los comparadores endurecidos de E2 y sus controles originales se mantienen.
- `emitted-crossings-final`: productores UCOMISS/ADD, CALL al shim real,
  yield, salto indirecto por dispatcher real y consumidores JP/SETP/CMOVP
  emitidos.24 cruces HLE y24 indirect_jump,16 observaciones de otra fibra viva
  con PF opuesto,15 consultas del estado x87/MMX/MXCSR/DF; errors=0. Tambien
  incluye main, dos fibras, reutilizacion de slot y fallback main/OS-thread.
- `switch-final`: la misma secuencia emitida pasa en hosrun/QEMU con nueve
  objetos reales Switch copiados y archivados, errors=0 y los mismos contadores.
  ELF/NRO estaticos PASS; NRO conserva SHA antes/despues. No es Horizon.
- Negativos ABI runtime: accessor desplazado exit3, contexto compartido exit1,
  HLE antiguo exit1. Conservan las salidas y las variantes compiladas.
- `fp-final`:2 positivos36/36 y3 negativos35 fallos cada uno;61 instrucciones de
  ctx_switch coinciden con el ELF historico. `runtime-contracts` mantiene las
  regresiones shim-return/spans y sus controles. Go test/vet pasan.

Las funciones guest del nuevo cruce se generan mediante el emisor real y su
CFG pequeno; los servicios HLE y el lookup de direcciones son fixtures C
explicitos. El oraculo del cruce usa resultados esperados, y el banco separado
los contrasta con x86 nativo. No se ejecuta el dispatcher completo del juego.
Los15 chequeos de estado comprueban la representacion declarada, no toda x87,
MMX o MXCSR. Las formas LOCK se ejecutan secuencialmente: no prueban atomicidad.

## Procedencia y repeticion

El manifiesto fija28 ficheros de implementacion,282 artefactos de evidencia, incluidos intentos previos, fuentes
Go preparadas, binarios, objetos, registros crudos y herramientas. Los inputs
antes/despues del banco de operandos y del ABI coinciden con las fuentes.
`crossing-reproduced` reemite identicamente el ensamblador ejecutado usando la
preparacion final. `review-evidence/sources-db53b40` conserva una copia de las fuentes;
el manifiesto del lifter distingue checkout instalado, parche y nuevas fuentes.
El guard positivo final fija los hashes exactos de sus herramientas.

Desde el worktree, usando salidas nuevas:

```powershell
python -X utf8 scripts/prepare_lifter_cpu.py --pfof C:/src/PS4Recomp ../NEW/lifter
python -X utf8 scripts/prepare_pfof_crossings.py --lifter ../NEW/lifter --out ../NEW/fixture
python -X utf8 scripts/check_flag_producers.py --lifter ../NEW/lifter --out ../NEW/operands
python -X utf8 scripts/check_pfof_blocks.py --lifter ../NEW/lifter --fixtures ../e2-pfof-contract --out ../NEW/gates
```

En WSL, `check_guest_context.py --emitted /ruta/NEW/fixture/cpu.s --out /ruta/NEW/runtime`
y `scripts/tests/test_cpu_abi.py /ruta/NEW/link-abi` repiten los cruces y el guard.
`check_guest_context_hosrun.sh OUT /tmp/me1-hos-build/src/hosrun` acepta
`GUEST_CONTEXT_TARGET=ME1-PFOF-ABI-V2` y `GUEST_CONTEXT_EMITTED=/ruta/fixture/cpu.s`.
El gate estatico se repite con `check_guest_accessor_static.py --linux ELF --switch ELF --out JSON`.
No regenerar el corpus completo antes de revisar este corte.

## Conservacion y pendientes

06e57b3/7f00399, sus222 artefactos inventariados y los tres archivos del candidato
historico se han vuelto a verificar por SHA sin cambios. El checkpoint54a0ccb
conserva los adaptadores del experimento. Los tres directorios
`pfof-game-candidate`, `-v2` y `-v3` siguen marcados REVIEW_BLOCKED; sus salidas
no se integran ni se presentan como aprobadas. Tras341 no se inicia otro relift del juego; solo se preparan las siete
funciones sinteticas del banco; no hay otro relift del juego, NRO del juego ni FTP.

Pendientes: revision independiente antes de regenerar/promover, Horizon y ciclos
en consola por el usuario, cobertura completa de instrucciones/operandos,
semantica arquitectonica restante y ejecucion representativa/menu/graficos del
juego. Los PASS PC/hosrun no sustituyen esos resultados.
