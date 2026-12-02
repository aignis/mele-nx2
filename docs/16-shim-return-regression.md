# P-C6 — retorno HLE y espacio de snapshots (Codex)

Estado: implementado y validado contra un snapshot de producción corregido por DeepSeek. Codex mantiene las pruebas y no modifica `runtime/bare/`.

El emitter empuja ocho bytes de retorno en la pila huésped antes de CALL. Una función recompilada los consume al ejecutar RET; el HLE debe hacerlo al retornar, según `SHIM_RETURN` en `C:/src/PS4Recomp/pkg/runtime/core/recomp_context.h` (`ctx->rsp += 8`). Sin ese avance, cada llamada pierde ocho bytes en x26 y los epílogos posteriores leen posiciones equivocadas.

El segundo defecto era de almacenamiento: `shim_args` reservaba 64 bytes, pero el snapshot de x30 se escribía en +64 y coincidía con `shim_ret`. Se necesitan al menos 72 bytes; DeepSeek ha reservado 80 y actualizado la declaración C.

## Prueba reproducible

Desde `me1-sw2`:

```powershell
./scripts/test-shim-bridge.ps1 -Candidate runtime/bare/trampoline.S
# También se puede comprobar el snapshot intermedio real:
./scripts/test-shim-bridge.ps1 -Observed out/codex-shim/trampoline-observed.S -Candidate runtime/bare/trampoline.S
```

`shim_fixture.S` reproduce el push del CALL y realiza dos llamadas por cada ruta (`_recomp_call_shim` y `_recomp_dispatch_external`). `shim_check.c` exige x26=0x800 después de cada retorno, RAX=0x1234, dos callbacks por ruta, noveno elemento del snapshot conservado y separación respecto a `shim_ret`. No ejecuta código ni usa datos del juego.

El control negativo autocontenido omite el pop y reserva solo 64 bytes: deben fallar ambas rutas. La referencia aislada debe pasar. `-Observed` permite sustituir el control por una captura real; nuestra captura intermedia ya tenía 80 bytes, pero aún carecía de ambos pops. Por tanto reproduce la pérdida de pila, no el alias original. El control sintético demuestra ambos defectos.

Compilación C freestanding con warnings como errores, enlace ARM64 estricto y QEMU sin red ni monitor. Cada ejecución captura fuentes y SHA-256 en un directorio único; el informe más reciente se publica atómicamente. Un timeout es fallo, no aceptación del control negativo.

## Evidencia

- `out/codex-shim/runs/run-zd6n4n9o/verification.json`: snapshot intermedio real falla las cuatro comprobaciones de RSP y termina con exit 1; referencia y producción corregida pasan con exit 0.
- `out/codex-shim/runs/run-g5b_etv4/verification.json`: control sintético detecta además solapamiento y LR borrado; referencia y producción pasan.
- Fuente de producción validada SHA-256: `3fa1d6dbc27e32a385d75cbfaed2c68cd7c097ab0ebc08cb25ec49c1dbe08f06`.

DeepSeek comunica que el runtime completo ya supera el fallo de canario y llega a un Data Abort de alineación. Eso es evidencia comunicada por DeepSeek, separada de esta prueba aislada. Su siguiente diagnóstico debe identificar la instrucción exacta y los atributos de memoria/MMU antes de transformar todo el corpus SIMD. También se le ha señalado que q7 guardado en sp+176 se solapa con x29/x30 en el fallback: esta prueba valida el contrato RET/almacenamiento, no conservación completa de SIMD.

Actualización: DeepSeek ha reubicado q7/fp/lr. La fuente posterior vuelve a pasar P-C6 en `out/codex-shim/runs/run-464ulb3g/verification.json`. La alineación tiene ensayo propio en docs/17; DeepSeek adopta MMU/Normal.
