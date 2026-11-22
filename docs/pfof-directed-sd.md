# NRO dirigido PF/OF/ABI para revision previa a transferencia

Rama `e1/pfof-directed-nro`, derivada de `f4350bd`. No promueve el corte v2 ni
el relift: los 282 artefactos v2 coinciden por SHA-256 y los tres experimentos
conservan `REVIEW_BLOCKED.txt` (ver `v2-preservation.json`). Sin FTP ni cambios
sobre SD. Sin candidato nuevo del juego y sin medicion de rendimiento.

Entrega local: `V:/masseffect/me1-sw2/out/pfof-directed-sd-review/delivery/`.
Solo contiene `switch/ME1-PFOF-ABI-SD-8393645b243dd74b.nro` y `SHA256SUMS`.
No copiar los informes hosrun como si fueran resultados de consola.

- ID completo: `pfof-sd-8393645b243dd74b`.
- NRO: 331832 bytes.
- SHA-256: `1a91b093e7d9f1442c2b6dd988495dc90de0805b6e89d139f5d7d7c2c56839d2`.
- Evidencia: `out/pfof-directed-sd-review` desde la raiz del proyecto.
- `build-manifest.json`: fuentes, fixture, comandos, herramientas/artefactos.
- `linked-manifest.json`: enlace real guardado, 27 archivos LOAD y 143 miembros
  de bibliotecas, snapshots antes/despues y ABI del objeto emitido/contexto.
- `accessor-static.json` y `nro-static.txt`: accessor ASM x16 sin C/pila/vector/
  escrituras FP/NZCV, secuencia TLS libnx enlazada, cabecera y contenido NRO/ELF.
  El ELF no contiene `consoleInit`. Se reutiliza el boot predeterminado libnx.

## Alcance

Reutiliza `test_guest_context.c`, su adaptador ASM y los nueve objetos reales
Switch. Main/fallback, dos fibras y reutilizacion de slot, aislamiento de contexto,
FS numerico, x18, NZCV y puentes reales HLE/dispatcher/callback. El OS-thread
extra sigue siendo PC-only. Los servicios HLE y el lookup guest son fixtures;
no se ejecuta el dispatcher completo del juego.

El fixture de siete funciones se reemite con el lifter v2 ya preparado, sin
regenerar corpus del juego ni cambiar ese lifter. Extiende el consumidor existente
con SETO/JO/CMOVO y usa ADD 0x7fffffff+1: OF=1/PF=1 frente a UCOMISS NaN con
OF=0/PF=1, y la otra fibra con OF=PF=0. Conserva SETP/JP/CMOVP. Productores y
consumidores emitidos cruzan shim/HLE, yield y dispatcher indirecto reales.
Son 24 cruces HLE, 24 indirectos, 72 decisiones OF, 15 consultas de estado y
16 observaciones de PF opuesto. No sustituye los gates CPU640/768 archivados.

La regresion FPCR/FPSR existente aporta 36 observaciones main/fibras/yield/HLE
con valores distintos y caller GPR/d8-d15. Solo se adapta su entrada C al
`call_guest_thread` real mediante `directed_fp_entry.S`; usa el mismo scheduler
real, reinicializado despues de cerrar el banco ABI. No equivale a MXCSR completo.

## Informes y criterio de aceptacion

Cada ejecucion crea sin sobrescribir `sdmc:/me1-pfof-abi/<ID>-NNNN/`.
`report.txt` contiene ID, contadores, las36 observaciones FP concretas, cierre
por banco y resumen; `failures.txt` contiene los fallos de assertions con nombre
(o solo FAILURE_SUMMARY con ceros). `complete.txt` se crea despues de ejecutar
ambos bancos y comprobar fflush/fclose de ambos informes. Un cierre automatico,
retorno al menu o marcador aislado no acredita PASS. Un banco que falla tambien
puede cerrar y deja COMPLETE con result=1; eso NO es un positivo. Una averia de
SD/abort puede dejar salida parcial sin marcador. No hay timeout visual ni bucle
esperando botones. No se afirma cierre de todo Horizon ni persistencia fisica
ante perdida de energia.

Para aceptar: los tres archivos del mismo directorio e ID, ABI errors=0,
HLE24/dispatch24/callback12/external12/reuse1, emitidos HLE24/indirect24/state15/
opposite16/OF72, FP36 failures0, caller preserved1, ambos BANK_CLOSED result0 y
SUMMARY/COMPLETE result0 reports_closed1. Usar el comparador, que rechaza registros
incompletos, IDs incorrectos, contadores insuficientes y fallos concretos:

```powershell
python scripts/check_pfof_sd_report.py RUTA_AL_DIRECTORIO_RECUPERADO --build-id pfof-sd-8393645b243dd74b --out resultado.json
Get-FileHash ../pfof-directed-sd-review/delivery/switch/ME1-PFOF-ABI-SD-8393645b243dd74b.nro -Algorithm SHA256
```

## Comandos de construccion y controles

Desde este worktree, la fixture pequena se preparo con:

```powershell
python scripts/prepare_pfof_crossings.py --lifter ../pfof-review-v2/lifter-final-source --out ../pfof-directed-of-fixture --directed-of
```

En WSL, cargar `source /opt/devkitpro/devkita64.sh` y `export DEVKITPRO=/opt/devkitpro`:

```sh
cd /mnt/v/masseffect/me1-sw2/out/wt-job-memory
python3 scripts/build_pfof_sd.py --out ../pfof-directed-sd-review --emitted ../pfof-directed-of-fixture/cpu.s --linux ../pfof-review-v2/emitted-crossings-final/fixed/probe.elf
HOS_LOG_LEVEL=info timeout 60 qemu-aarch64-static -L /usr/aarch64-linux-gnu /tmp/me1-hos-build/src/hosrun --sdmc /mnt/v/masseffect/me1-sw2/out/pfof-directed-sd-review/sdmc /mnt/v/masseffect/me1-sw2/out/pfof-directed-sd-review/sdmc/switch/ME1-PFOF-ABI-SD-8393645b243dd74b.nro
python3 scripts/check_fp_fibers.py --out ../pfof-directed-sd-review/fp-controls --object ../pfof-directed-sd-review/objects/sw_threads_asm.o --elf ../pfof-directed-sd-review/probe.elf
python3 scripts/check_guest_context.py --out ../pfof-directed-sd-review/baseline-abi-controls --emitted ../pfof-review-v2/crossing-reproduced/cpu.s
```

Los comandos exactos de compilacion/enlace estan en build-manifest.json. Las
salidas y el directorio scratch build-ID deben ser nuevos: el constructor rechaza
sobrescrituras. Para reproducir, usar otro worktree/salida; el ID incluye rutas
y hashes de fuentes, y por ello puede cambiar. Conservar la entrega revisada.

## Resultado preparatorio y limitaciones

Dos ejecuciones hosrun/QEMU completas, informes0000 y0001 PASS, con hashes NRO
inalterados. Siete controles de informe rechazados: falta marcador, truncado,
ID incorrecto, fallo concreto, observacion ausente, contador OF incorrecto y
el informe real fallido del intento anterior. Controles FP:2 positivos36/36 y
3 negativos35 fallos cada uno;61 instrucciones ctx_switch iguales objeto/ELF.
ABI PC con fixture original: positivo0; accessor incorrecto3, contexto compartido1
y HLE antiguo1. Las salidas originales y nuevas se conservan en disco.

Intentos previos conservados: `pfof-directed-sd` salio antes del informe por
montaje doble de SD; `-v2` pasa la version solo paridad; `-final` tiene12 fallos
de preparacion AF. El ADD con overflow tambien produce AF=1; el banco dirigido
ahora lo comprueba y restaura explicitamente AF=0 para el adaptador independiente
de la vuelta siguiente. No se modifico el runtime/emisor para ocultar esos fallos.

Horizon sigue PENDIENTE. Requiere revision independiente antes de transferir;
no se ha probado esta sonda en Switch ni se han reemplazado candidatos. Ciclos
y rendimiento quedan pendientes por separado. Conserva limites x87-F64/MMX
separado/MXCSR-RC-FTZ del corte v2; no acredita CPU completa ni juego/menu.
