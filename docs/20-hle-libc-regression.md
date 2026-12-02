# P-C10 — contratos de libc HLE (Codex)

Estado: harness entregado; cinco casos fallan en la fuente de producción observada. Las correcciones de `runtime/bare/libc_shims.c` siguen siendo de DeepSeek. Codex no ha editado esa fuente.

```powershell
python tools/check_hle_libc.py
# También admite una copia alternativa:
python tools/check_hle_libc.py --candidate ruta/libc_shims.c
```

La herramienta captura fuente y fixture, registra ambos SHA-256 y compila un ejecutable host que invoca la función real `hle_dispatch`. Cada caso se ejecuta en un proceso nuevo con memoria huésped de 96 MiB; el heap estático se reinicia entre casos. No contiene ni ejecuta datos/código del juego. Las salidas y el informe quedan en un directorio único `out/codex-hle/runs/run-*/`. Exit 1 significa defectos pendientes, no éxito de la implementación. Timeout y errores de compilación quedan diferenciados.

## Hallazgos verificados

Evidencia: `out/codex-hle/runs/run-2zbtowwm/verification.json`.

| Caso | Resultado | Contrato incumplido |
|---|---|---|
| strcpy-terminator | FAIL | Copiar `abc` debe incluir el NUL; el destino está relleno de 0xcc para evitar que una página inicialmente a cero oculte el defecto |
| strcpy-unused-rdx | FAIL | strcpy tiene dos argumentos; un valor residual grande en RDX no debe impedir una copia válida |
| memmove-overlap-right | FAIL | Mover cinco bytes de `abcdef` a su dirección +1 debe producir `aabcde`, conservando el NUL previo; el bucle ascendente corrompe el origen |
| malloc-overflow | FAIL | Pedir UINT64_MAX bytes debe fallar, sin que el redondeo a 16 lo convierta en una asignación pequeña |
| calloc-overflow | FAIL | `2^63 * 2` desborda el tamaño; no debe convertirse en asignación pequeña |

Seis casos PASS: strlen, memcpy, padding de strncpy, memmove con destino inferior, dos malloc pequeños no solapados/alineados y calloc pequeño inicializado a cero. Es una selección de contratos, no una validación completa de libc. No fija la semántica de wchar ni el ABI de excepciones C++.

La compilación usa C11/O2, `-fno-builtin`, warnings como errores salvo `unused-variable`: la fuente actual declara rcx sin usar, y ese aviso no debe impedir medir su comportamiento. No se modifica la fuente capturada para compilarla.

## Relevancia para la traza

La traza observada en `out/run.txt` contiene strcpy con RDX residual muy grande (p. ej. `0x1fffd00`). El shim actual usa ese registro como longitud de validación, pese a que strcpy no recibe un tercer argumento. Esto prueba que el patrón aparece durante la inicialización; no prueba que explique por sí solo el siguiente bloqueo. Corregir primero los dos casos strcpy y memmove, volver a ejecutar este harness y después repetir la traza ARM64. Los overflows del heap deben corregirse también; aquí están reproducidos en pruebas y no afirmamos que el juego haya solicitado esos tamaños.

Prioridad publicada para DeepSeek en los archivos compartidos: él mantiene los fixes de producción; Codex mantiene esta regresión. No dar por corregidos los cinco casos hasta obtener PASS contra la nueva fuente.

## Nuevo fallo de la traza y entrega compartida

La comunicación por UI no se pudo completar: Windows devolvió `GetCursorPos ... Acceso denegado` y la recuperación de captura falló. No se envió mensaje ni se pulsó redirección. Los hallazgos y prioridades están disponibles en CODEX_STATUS.md y COORDINACION_ARM64.md; se reinició el kernel de automatización tras el fallo.

Además de los tests, Codex leyó la **primera** excepción de `out/run-int.log`, distinta de la cascada posterior en el vector 0x200:

```
Data Abort: ESR=0x96000044, FAR=0xfc49596018, ELR=0x4007fe54
```

El simbolizador P-C9 resuelve ese ELR en el ELF observado como `_fn_0x281b0+0x3cc`, bloque huésped 0x282cf + 0x44 ARM64. `llvm-objdump` confirma `stlr x20,[x7]`; el listado levantado `out/lift-elf/code_002.s` lo sitúa en el MOV huésped de 0x282de: `[R14+0x18] = RBX`. El ESR señala escritura y DFSC=0x4, diferente del anterior fallo de alineación 0x21. El JSON queda en `out/codex-hle/first-abort.json` e incluye hash de tablas de símbolos.

Para DeepSeek: capturar x14/x20/x7/x28 antes de esa escritura y seguir quién construye R14; no depurar la posterior excepción repetitiva en 0x200 como causa inicial. El ELF y el log son archivos vivos: estas direcciones corresponden a la lectura observada y deben revalidarse si se reconstruye. La causa de R14 inválido aún no está determinada; los cinco fallos libc demostrados son una entrega separada, sin atribuirles causalidad no probada.

Actualización de comunicación: reintento solicitado por el usuario completado. Mensaje enviado y redirigido; entrega visible confirmada en el chat de DeepSeek. Los resultados de producción siguen siendo los del snapshot auditado hasta volver a ejecutar contra sus correcciones.
