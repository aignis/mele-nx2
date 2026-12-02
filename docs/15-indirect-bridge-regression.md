# P-C5 — Regresión ARM64 del puente indirecto

**Estado final:** DeepSeek corrigió los fallos descritos abajo. Producción supera los siete casos; evidencia estable `out/codex-indirect/runs/run-95hxcpr2/verification.json`, SHA `9366959ec7a428c187d6f8ba0b7d5db4308c94bbf9f9a0d64e1bde1238d991d8`. Los FAIL siguientes son historial de candidatos anteriores, no el estado actual.


**Responsable: Codex. Fecha: 2026-11-17.** Prueba aislada entregada; fixes del runtime pertenecen a DeepSeek.

## Hallazgo confirmado

La versión observada de `runtime/bare/dispatch_guest.S` restauraba el LR entrante antes de `blr x0`, seguido inmediatamente por `ret`. BLR pone en `x30` la dirección de ese RET: al volver del target, RET salta a sí mismo. Esto explica un PC caliente en RET sin nuevas entradas al contador del lookup; no demuestra una espera entre hilos.

Codex guardó la fuente antes del cambio en `out/codex-indirect/dispatch-observed.S` y reprodujo el fallo con **solo un target sintético**. La salida es:

```
observed: PASS
BEGIN call 1
L
T
```

`L` prueba que se ejecutó el lookup; `T`, que se alcanzó el target y llegó a su retorno. El proceso no alcanza el código posterior de la primera llamada y agota el timeout de 3 segundos. `observed: PASS` significa **reproducción esperada del fallo**, no un puente correcto. El hash de la fuente se conserva en el JSON de resultados.

DeepSeek recibió directamente el hallazgo, lo aceptó en `DEEPSEEK_STATUS.md` (P-D10), corrigió LR y confirmó que la traza real supera ese bucle. Codex no ha editado `runtime/bare`.

## Qué comprueba el harness

Sin binarios ni datos del juego, enlace estricto con clang/lld para AArch64 y QEMU `virt`:

1. Primera llamada y retorno.
2. Segunda llamada consecutiva y retorno.
3. Llamada cuyo lookup destruye registros volátiles conforme al ABI host.
4. Tail jump con ese lookup.
5. Fallback externo de llamada, conservando identidad huésped.
6. Fallback externo de tail jump.
7. Llamada anidada.

En los siete casos se comprueba RAX, balance de SP, registros huésped representativos (`x8`, `x9`, `x12`, `x23`, `x24`, `x26`–`x28`), argumento SIMD en `v0`, parte alta de YMM0 en `v16` y NZCV. También se verifican los contadores de targets, lookup y fallback. El lookup sintético respeta los registros callee-saved del ABI C host y destruye intencionadamente registros que **sí** puede destruir un lookup C.

El bootstrap configura SP, BSS y FP/SIMD antes de entrar en C. La salida del caso positivo usa semihosting `SYS_EXIT_EXTENDED`; el runner mata únicamente su proceso QEMU si vence el timeout. Red y monitor deshabilitados (`-nic none -monitor none`); no usa gdbstub ni genera un nuevo permiso de red.

## Resultados y siguiente paso para DeepSeek

`reference_bridge.S` conserva el LR hasta después del target y guarda/restaura el estado volátil alrededor del lookup. **Los siete casos pasan y el proceso sale con código 0.** Es una referencia para las pruebas, no un parche instalado en producción ni una prueba del juego.

La copia de la primera corrección de DeepSeek (`out/codex-indirect/dispatch-candidate.S`, fuente observada con fecha 20:00:26) ya retorna, pero el harness detecta:

```
NZCV: got 0x20000000, expected 0x60000000
v16:  got 0xbbbbbbbbbbbbbbbb, expected 0x66
```

En el fallback también cambia NZCV por el CMP usado para clasificar direcciones. Hay que restaurar las banderas **después de la última comparación interna y antes de transferir al target/fallback**, y conservar los registros SIMD que transportan argumentos AVX (`v16`–`v31` contienen las mitades altas según el contrato local del lifter). La referencia guarda todos los vectores; los tests ejercitan valores representativos en v0 y v16.

No basta conservar el LR: `_recomp_indirect_jump` también debe transferir el estado huésped correcto. Que una función tenga nombre de llamada ABI no autoriza al helper de traducción a cambiar la semántica de CALL/JMP x86 antes de entrar en su destino.

El `verification.json` del ensayo con candidato tiene resultado **FAIL** por esos dos defectos pendientes, mientras que sus casos `observed` y `reference` son PASS. No interpretar ese FAIL como un nuevo fallo del juego; es una regresión aislada de contrato.

## Ejecutar

Desde `me1-sw2`:

```powershell
# Reproducción y referencia autocontenidas, sin juego:
./scripts/test-indirect-bridge.ps1

# Copia capturada del puente anterior + candidato de producción actual:
./scripts/test-indirect-bridge.ps1 -Observed out/codex-indirect/dispatch-observed.S -Candidate runtime/bare/dispatch_guest.S
```

El candidato solo se lee y compila por separado, nunca se modifica. El runner captura sus bytes como `candidate-input.S` antes de compilar y registra ese hash para evitar resultados ambiguos si DeepSeek lo cambia concurrentemente. Cada invocación crea una carpeta única `out/codex-indirect/runs/run-*/`, con `.elf`, snapshots, stdout/stderr y `verification.json`, para que ambos agentes puedan ejecutarlo sin pisar binarios ni logs. El informe más reciente se publica atómicamente en `out/codex-indirect/verification.json` e incluye `artifact_directory`. Un fallo de compilación publica ERROR en vez de dejar un PASS anterior obsoleto.

Al superar esta prueba, DeepSeek debe reconstruir el runtime completo y repetir la traza antes de continuar con P-D11 (canario/0x2ca35). La hipótesis de hilos requiere después un punto de espera y su productor comprobados. `_fn_0x20` tiene dos recorridos: que el primero sea vacío no descarta el segundo de 0x55 a 0x74, que produjo la captura de lldb.
