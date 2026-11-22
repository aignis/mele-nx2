# Informe CPU, 22-nov, 18:15: correccion y solicitud de validacion

Fuente: encargo urgente del orquestador que transmite el mensaje del Investigador
de las 18:15. Este archivo conserva el resumen recibido; no reproduce un informe
original que estuviera en disco. Implementacion E1; revision independiente pendiente.

El defecto prioritario era el retorno silencioso de helpers incompletos. La regla
de Makefile.runtime-lift sustituía sus cuerpos por lift_stub_common, que llamaba a
un aviso condicionado por DIAG y retornaba. El corpus contiene tambien dos
VPMULHUW sin soporte en code_012 (sitios b9deb y b9def, funcion b9c30).
El PASS historico de 5.134 casos muestreados y 274 opcodes conserva sus exclusiones;
no acredita equivalencia del corpus ni correspondencia exacta con F22 (decision 270).

## Contrato implementado

- `_recomp_unsupported_instruction` respeta la ABI real de emitUnsupported:
  x0=sitio guest, x1=funcion guest, x2=mensaje. Conserva ademas el retorno host.
  No retorna ni intenta ejecutar la instruccion siguiente.
- Los otros helpers incompletos conservan su nombre y retorno host y terminan.
  No reciben sitio/funcion guest por su ABI: esos campos son cero, no una direccion
  inventada. Los datos de HLE y sus placeholders son otro contrato, sin cambios.
- LiftCpuFault es un registro RAM de 392 B: version, clase, direcciones de 64 bits,
  nombre hasta 95 bytes, mensaje hasta 255 y flags explicitos de truncamiento.
  Publicacion atomica del primer incidente, sin asignacion ni DIAG. Un segundo
  hilo espera la publicacion, no el sink. El snapshot usa acquire.
- El sink es opcional: no condiciona el registro. El de la prueba escribe una
  copia en SD para inspeccion; el runtime conserva el registro RAM y termina con
  svcExitProcess (host: _Exit(86)). No se promete recuperacion del registro tras
  destruir el proceso ni volcado automatico a SD. No hay retorno al guest.
- PAUSE tiene su simbolo separado y emite YIELD + RET. Conserva GPR, SIMD, NZCV,
  FPCR/FPSR. Es una pista de espera; no introduce barrera de memoria ni interpreta
  layouts de GuestContext o heuristicas de planificacion. Los helpers internos
  spin_pause_impl/sleep no se anuncian como implementados.
- Makefiles Switch y host incluyen el modulo nuevo y eliminan duplicados de
  PAUSE/unsupported al generar el trampoline. La regla depende del Makefile.

## Multiplicacion packed high unsigned

Se reutiliza liftPmulhw de PS4Recomp y su camino MMX existente. PMULHUW y VPMULHUW
se despachan al mismo lowering; para unsigned se eligen UMULL/UMULL2 y UZP2.
Signed conserva SMULL/SMULL2. Se reutilizan calculo de direcciones, alias y
fixUpperHalves. VEX.128 pone a cero la mitad alta; legacy SSE la conserva.
Se usan formatos estaticos, con los mismos argumentos de fmt que antes.
La cobertura nueva ejecutada es XMM/YMM, no una validacion nueva de MMX.

El checkout instalado C:/src/PS4Recomp permanece intacto. El script prepara una
copia de sus fuentes locales, conserva hashes de cada entrada y aplica cambios
explicitos. Parche revisable: patches/ps4recomp-pmulhuw-20261122.patch. La copia
incluye arreglos previos locales, identificados en lifter-source-manifest.json;
el commit upstream por si solo no identifica el productor.

## Evidencia ejecutada

- `out/cpu-fault-check.log`: dos incidentes bajo hosrun/QEMU AArch64, DIAG=0,
  registro RAM correcto, svcExitProcess observado y centinela de retorno ausente.
  PAUSE conserva x0-x29, q0-q31, NZCV/FPCR/FPSR y pila/retorno de la llamada.
  x30 es el enlace de BL, no un registro guest que se compare con su valor anterior.
  `out/cpu-fault-check/static.txt`: check_nro.py PASS para NRO y ELF.
- `out/cpu-policy-check/directed-final.log`: 32 encodings (16 unsigned y 16 signed
  de regresion), 56 casos con modos del emisor, 8 estados: 448 ejecuciones por
  arquitectura, x86 real Windows y ARM64 QEMU bare. Cero fallos/diferencias.
  Registro/memoria, destino=src1/src2/ambos, registros altos y VEX.128/256.
- Oraculo entero exacto: por arquitectura 229.376 B SIMD y 57.344 B de memoria
  conservada; incluye 0, 1, 7fff, 8000, fffe, ffff y mezclas. No usa tolerancia
  NaN. Rechaza corrupcion de salida de ambas arquitecturas y distingue signed.
- go test ./pkg/lifter y go vet ./pkg/lifter ./cmd/me1-cpu-check PASS. Benchmark
  upstream con allocs en allocations.txt, diagnostico aislado, sin atribuir mejora
  ni extrapolar rendimiento al guest o a consola.
- code_012 se reemite desde guest_image.bin y las mismas 46 funciones/fronteras
  basicas del corpus guardado: 13.114 instrucciones, flags conservadoramente vivos.
  No es un descubrimiento nuevo del CFG. Se conservan todas las direcciones.
  Reutiliza rewrite_flagm2: 25 sitios y cero temporales vivos. Objeto A78C ensambla,
  auditoria ISA limpia y ninguna referencia undefined a unsupported. El inventario
  reconoce ahora UMULL2, instruccion AdvSIMD base. Ejecutar el chunk completo en
  el juego y enlazarlo en otro candidato siguen pendientes; F22 no se modifica.

## Reproduccion

Desde el worktree de E1, PowerShell:

```powershell
python scripts/prepare_lifter_cpu.py C:/src/PS4Recomp V:/masseffect/me1-sw2/out/cpu-policy-check/lifter
& 'C:/Program Files/Git/bin/bash.exe' scripts/check_pmulhuw.sh /v/masseffect/me1-sw2/out/cpu-policy-check/lifter /v/masseffect/me1-sw2/out/cpu-policy-check/directed /v/masseffect/me1-sw2/out/lift/guest_image.bin /v/masseffect/me1-sw2/out/lift/code_012.s
wsl bash -lc 'bash /mnt/v/masseffect/me1-sw2/out/wt-job-memory/scripts/check_cpu_fault_hosrun.sh /tmp/me1-hos-build/src/hosrun /mnt/v/masseffect/me1-sw2/out/cpu-fault-check'
```

Los scripts no descargan dependencias. Go usa vendor/cache y GOPROXY=off. Se
requieren las herramientas locales ya utilizadas por la linea base, libounce y
hosrun adaptado. Resumen de hashes/procedencia: cpu-policy-results.json.

Solicito al Investigador validar politica sin retorno, ABI/registro RAM, PAUSE,
unsigned/alias/VEX y limites del re-lift antes de considerar cerrado el bloque.
Consola y equivalencia completa CPU siguen abiertas. P1/P2/P3 de shaders estan
guardados en 8df7d14; M1, WorkScope RAM, L1, M2 y submits sin draws siguen abiertos.

Actualizacion de integracion MMX (decisiones 279/281): se aplica .8h mediante la
copia preparada, con regresiones y manifiesto nuevo. Ver docs/mmx-integration-20261122.md.
No modifica el alcance historico de este informe ni incorpora aun las correcciones
al NRO F22. Trampolines/enlace y ejecucion funcional completa de code_012 siguen pendientes.
