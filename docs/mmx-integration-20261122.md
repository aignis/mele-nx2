# Integracion MMX y documentos validados, 22-nov

E1 integra las decisiones 279/281 mediante prepare_lifter_cpu.py, conservando
C:/src/PS4Recomp sin cambios. El producto SMULL/UMULL son cuatro palabras de
32 bits: UZP2 debe seleccionar sus cuatro mitades altas sobre ocho halfwords.
El parche cambia las dos secuencias MMX de .4h a .8h; no cambia SSE/VEX.

Las fuentes instaladas se copian y se identifican por archivo. La preparacion
aplica tambien las correcciones SSE/VEX anteriores y copia las regresiones del
emisor a pkg/lifter. La lectura/escritura de Go se fija a UTF-8. El nuevo manifiesto
es docs/mmx-lifter-source-manifest.json y el parche revisable esta en
docs/patches/ps4recomp-pmulhuw-mmx-20261122.patch. Se conservan el manifiesto y
parche historicos de la entrega CPU anterior; no se atribuyen sus hashes al
productor nuevo.

## Comprobaciones

- Se reproducen los siete bloques reales de E2, con encodings MMX sin prefijo
  0x66, registros, memoria, alias y contexto guest. Los siete pasan. El control
  antiguo se genera con el mismo emisor tras revertir temporalmente solo las
  dos lineas MMX en la copia de trabajo: sus siete bloques fallan. El archivo
  fuente se restaura y se vuelve a comprobar con el manifiesto.
- La ampliacion Linux/AArch64 ejecuta 56 casos del emisor real, con 16 lecturas
  guest no alineadas en memoria normal, destino MM7 y ocho controles de q16/q17/q18
  en funciones con YMM. Los otros campos MMX y la memoria fuente se conservan.
  Se utiliza el GuestContext real de la copia preparada, con assert de offset
  mmx=0x2f0, no un layout supuesto diferente.
- Los resultados aritmeticos se contrastan con 24 casos reales x86 y con oraculo
  entero. Los casos adicionales MM7 y de preservacion usan los mismos operandos;
  su comprobacion de estado se ejecuta en AArch64. Los accesos no alineados nuevos
  se ejecutan en AArch64/Linux, no se presentan como prueba de Switch.
- go test y go vet pasan. La regresion SSE/VEX mantiene 56 casos por ocho estados,
  448 ejecuciones por arquitectura, sin diferencias y con oraculo entero exacto.
- code_012 se reemite: 46 funciones, 13.114 instrucciones, cero referencias a
  unsupported. Se reutiliza el lowering FlagM2 de 25 sitios, sin temporales vivos;
  el objeto ensambla y la auditoria ISA es limpia. Esto no ejecuta el chunk completo.

Semihosting puede devolver 1 aun en un cierre normal. El banco exige tambien el
veredicto textual y el numero de casos; no deriva PASS solo del codigo del proceso.
Resultados y hashes: docs/mmx-integration-results.json; logs completos en
out/cpu-mmx-integration. La extension local de 56 casos espera revision independiente.
Quedan fuera x87/MMX compartiendo estado, atómicas/concurrencia, trampolines completos,
ejecucion funcional del chunk, enlace en otro NRO y hardware. F22 conserva codigo anterior.

## Documentacion

Se integra progress-generator.patch validado por el Investigador: README, generador,
evidence.json y manifiesto de 465 fuentes. El render usa evidencia revisada explicita;
no convierte inventario estatico en soporte ni redondea las marcas x86 a 100 %.
Se verifican los 465 hashes, el hash del manifiesto, LF y la idempotencia del README
y resumen. Los imports conservan procedencia historica, no auditoria actual.

Se integra f32-documentation.patch, conservando los parrafos posteriores de shaders
y CPU. F3.2 sigue abierta: referencia correlacionada por copia Vulkan/tiler compartido,
constante y dimensiones sinteticas del segundo CS, cadena controlada y limites del
hash historico. Se preserva la repeticion aislada ya validada de tres positivos y
cinco negativos; no se vuelve a ejecutar GPU por cambios puramente documentales.

El bloque de shaders 86e8e00/2a65043 queda cerrado a revision. 0498 es regresion
negativa de captura 022 fallida; pgm_hash/OpString del otro par son diagnosticos.
Se solicita revision del codigo nuevo al Investigador. No se prepara candidato
ni se realizan operaciones FTP durante esta integracion.

## Comandos

```powershell
python scripts/prepare_lifter_cpu.py C:/src/PS4Recomp V:/masseffect/me1-sw2/out/cpu-mmx-integration/lifter
python scripts/check_mmx_lifter.py --stage V:/masseffect/me1-sw2/out/cpu-mmx-integration/lifter --out V:/masseffect/me1-sw2/out/cpu-mmx-integration/check
& 'C:/Program Files/Git/bin/bash.exe' scripts/check_pmulhuw.sh /v/masseffect/me1-sw2/out/cpu-mmx-integration/lifter /v/masseffect/me1-sw2/out/cpu-mmx-integration/sse /v/masseffect/me1-sw2/out/lift/guest_image.bin /v/masseffect/me1-sw2/out/lift/code_012.s
python tools/progress/render.py
```
