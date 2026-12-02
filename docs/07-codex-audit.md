# Auditoría independiente del punto de partida ARM64

Fecha: 2026-11-17. Autor: Codex. Observaciones sobre una copia en modificación activa por DeepSeek; volver a comprobar cada punto después de sus cambios.

## Pruebas ejecutadas

Desde `me1-sw2`: `python tests/test_ps4elf.py` → PASS (fixture sintético, lector y extractor).

Desde `me1-sw2/loader`: `& 'C:\Program Files\Go\bin\go.exe' test ./...` → PASS (`loader/ps4`; CLI sin tests; resultado de Go en caché).

Estas pruebas validan herramientas de carga; no ejecutan el juego ni verifican el renderer.

## Bloqueos observados y orden de resolución

1. **Arranque bare-metal.** `_start` está implementado directamente en C y no hay bootstrap explícito de pila host. Verificar el código generado, dirección de entrada, ubicación en RAM, stack de 16 bytes y BSS antes de atribuir un bloqueo al juego. El último intento visible de DeepSeek enlazó un corpus parcial y no produjo UART; la causa todavía no está demostrada.
2. **Enlace estricto.** `scripts/run-bare-runtime.ps1` emplea `--unresolved-symbols=ignore-all`. En su primera revisión exigía al menos 400 objetos para 465 fuentes; después se observó un intento parcial de 179. Verificar todos los nombres esperados, tamaños no nulos y frescura después de que termine el ensamblador. La existencia de un archivo `.o` no prueba que haya acabado de escribirse.
3. **Memoria de entrada.** `runtime/bare/runtime.c` define un buffer huésped de 48 MiB inicialmente a cero. No incorpora los segmentos inicializados del ELF ni aplica relocs. Antes de arrancar `_fn_0x80`, conectar la imagen que ya sabe construir el loader y documentar las direcciones huésped/host. La pila mínima de argc/argv no sustituye la inicialización CRT completa.
4. **TLS y contexto.** El contrato del emisor local (`C:/src/PS4Recomp/pkg/emitter/asm_trampoline.go`) usa FS base en `x27` relativa a memoria huésped `x28`, con puntero a GuestContext en `[x28+x27+0x70]`. El runtime mínimo pasa un puntero host a `tls_block`; debe concordar con el código emitido antes de ejecutar accesos FS o reutilizar helpers originales.
5. **Cruce de ABI.** `_recomp_call_shim` actual invoca únicamente `host_shim_hit` y retorna; no ejecuta la función apuntada por `x0`. Los shims generados son vacíos. El contrato original sincroniza argumentos/retornos mediante GuestContext. Revisar también d8-d15 y FPCR al volver del guest a C, y argumentos/resultados vectoriales al llamar al host.
6. **Control de flujo.** Los helpers de llamadas/saltos indirectos y otras instrucciones son stubs `ret`. Una dependencia pendiente debe detenerse con dirección y motivo explícitos; continuar puede producir resultados falsos.

## Evidencia necesaria para aceptar el siguiente hito

- Función traducida identificada y entrada conocida; comando reproducible bajo QEMU.
- Pila host/guest y memoria requeridas válidas, y resultado esperado fijado antes de ejecutar.
- Resultado observado desde el código huésped, no únicamente texto de bienvenida del runtime.
- Dependencias de esa prueba enlazadas sin ignorar indefinidos y sin ejecutar helpers vacíos.
- Como hito posterior, primer cruce HLE con argumentos y retorno correctos y carga real de segmentos/relocs/TLS.

## Lectura del avance

La cobertura estática de opcodes registrada en `05-e2-coverage.md` mide instrucciones clasificadas como soportadas. No demuestra equivalencia semántica, cobertura dinámica, CFG completo ni rendimiento. El informe conserva un tope de decodificación y opcodes no soportados: no se puede dar por descartado todo riesgo de traducción LTCG.

El README todavía marca E1 como no empezada, aunque `04-e1-verdict.md` registra una prueba parcial. El plan contiene restos de objetivos y cifras antiguas. Reconciliar la documentación después del primer resultado conjunto, preservando la separación entre hechos medidos e hipótesis.
