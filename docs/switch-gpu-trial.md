# Ensayo Switch BDA/GCN v4 preparado, sin transferencia

Revision de los binarios y fuentes: c6e557f91a66efdd5cb8fa2b085f6bebe7ee30ea. Worktree efectivo: `V:\masseffect\me1-sw2\out\wt-e3-vcore`. Checkout raiz: `V:\masseffect\me1-sw2`. Este corte solo agrega esta guia y su manifiesto; no recompila ni ejecuta pruebas PC/Switch.

## Archivos exactos

- `V:\masseffect\me1-sw2\out\wt-e3-vcore\out\e3-bda-nro-final-v4\ME1-BDA-F952.nro`: 9736248 bytes; SHA-256 `7509f2c011273112ee73f68f549afaeed4a16daeb321a5db895fc138e65c5c2d`.
- `V:\masseffect\me1-sw2\out\wt-e3-vcore\out\e3-gcn-nro-final-v4\ME1-GCN-F952.nro`: 10195000 bytes; SHA-256 `a3315e2c93a6825bbbbcfe049cf4a5b0a0abec4b41d5a0068bf0da0b3958b727`.
- `V:\masseffect\me1-sw2\out\wt-e3-vcore\out\e3-gcn-nro-final-v4\ME1-GCN-F952.spv`: 4104 bytes; SHA-256 `98141aef8a2030cda62907884f2e634117a40121dfc39549f548b26c75f397d0`.
- `V:\masseffect\me1-sw2\out\wt-e3-vcore\out\e3-gcn-nro-final-v4\ME1-GCN-F952-resources.bin`: 16713040 bytes; SHA-256 `4ac6b582f179ae76cc314e8296fe2d855cd437bf70b1d612663ab0e83a82e769`.

## Orden de ejecucion futura

1. Reservar un identificador de ensayo y registrar fecha, consola/firmware, entorno de lanzamiento y version OunceVK. Crear el archivo local de resultados `out/e3-switch-trial/<ID>/`. Conservar informes SD anteriores antes del ensayo: stdout/stderr se abren con modo w; no aceptar readbacks antiguos. Tras la autorizacion de transferencia, comprobar SHA-256 de los cuatro archivos contra switch-gpu-trial.json, tambien al recuperarlos de SD si el transporte no verifica destino.
2. Colocar ambos NRO en carpetas separadas de `sdmc:/switch/` (por ejemplo `ME1-BDA-F952/ME1-BDA-F952.nro` y `ME1-GCN-F952/ME1-GCN-F952.nro`). BDA lleva el shader embebido y no requiere datos ni argumentos. GCN exige en raiz SD `sdmc:/ME1-GCN-F952.spv` y `sdmc:/ME1-GCN-F952-resources.bin`; no se buscan junto al NRO. No hace falta compilar GCN en consola.
3. Lanzar primero BDA por el mismo entorno homebrew usado para CAPS. No usa consoleInit: fsdevMountSdmc y freopen guardan stdout/stderr. Puede cerrar automaticamente y no presentar imagen. Recuperar inmediatamente `sdmc:/ME1-BDA-F952.txt` y `sdmc:/ME1-BDA-F952-driver.txt` en el directorio local del ensayo antes de continuar.
4. Revisar BDA. Debe empezar con `BDA_FUNCTION_BEGIN build=E3-F952-BDA-v4`, gates BDA/int64 activos, cola graphics+compute, sparse_requested=0, nueve filas BDA_CASE y `BDA_FUNCTION_PASS ... cases=9`. Los cuatro accesos extremos devuelven datos; fuera de dominio status=1 sin lookup/fault, desalineado status=3 sin lookup, ausente status=2 con un lookup/fault. Conservar DEVICE, QUEUE, ALLOCATIONS y VMA_STATS; medir Switch sin sustituirlas por cifras PC. Si falla, guardar evidencia y diagnosticar antes de ampliar.
5. Lanzar GCN una vez aceptado BDA. Recuperar `sdmc:/ME1-GCN-F952.txt`, `sdmc:/ME1-GCN-F952-driver.txt` y `sdmc:/ME1-GCN-F952-output.bin` en el mismo archivo local. BEGIN debe indicar `build=E3-F952-GCN-v4`, dispatch=32640,1,1, workgroup=64,1,1, subgroup_profile=32, original_GCN=1 y DMA=0. Los gates int64/int16/int8/storage8/storage16 deben ser 1 y subgroup32 compatible. Debe terminar sin errores con `GCN_GPU_PASS`, bytes_compared=8355840 y copied_bytes=8355840.
6. Comprobar el readback recuperado: longitud 8355840 y SHA-256 `06884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253`. Usar `Get-Item <ruta-output.bin>` y `Get-FileHash -Algorithm SHA256 <ruta-output.bin>`. Esa igualdad prueba la fixture SHAKE del mismo paquete; conservar archivos completos, hashes recuperados y veredicto en `out/e3-switch-trial/<ID>/REPORT.md`. No sustituir un archivo faltante por el readback PC.

## Fallo, cierre y limites

Cierre automatico con informes completos, ID correcto, PASS sin FAIL posterior ni errores de driver y readback GCN correcto es compatible con retorno normal (codigo 0). No hay marcador posterior a la destruccion RAII: un crash de salida requiere tambien observar el retorno normal al launcher y ausencia de informe de crash del sistema. PASS se imprime antes de E3CheckValidation y de la destruccion final; nunca basta aisladamente. FAIL o GCN_BYTE_MISMATCH, feature gate ausente, error de driver, cuelgue, cierre con aviso del sistema, log truncado o hash/tamano incorrecto impiden aceptar. Sin log o ID no hay atribucion: puede fallar el montaje/freopen (retorno 3) o antes de BEGIN; clasificar incompleto y recoger diagnosticos del sistema. Capturar hora/ultimo marcador si no retorna; no se fija timeout validado ni se equipara ausencia de UI a cuelgue.

BDA no exporta readback binario: sus nueve resultados CPU leidos de GPU estan en el informe. GCN exporta datos controlados SHAKE, no imagen ni formato/pitch visual acreditado. No corresponde PNG para estos dos buffers. Si un readback ya existente de otro corte contiene imagen con formato/dimensiones/pitch acreditados, convertir sin perdida desde ese archivo y asociar PNG a revision, ensayo y hash; no realizar ejecuciones adicionales para capturas.

No se han transferido archivos ni ejecutado estos NRO en Switch. La validacion estatica NRO/ELF y los positivos/negativos PC final-v4 ya constan en docs/upstream-gpu-functional.md/json. No acreditan OunceVK, Rasterizer/BufferCache completo, GC, presupuesto total ni estabilidad Switch. Los negativos PC no se repiten como lanzamientos adicionales en este ensayo.

## Aislamiento comprobado

Los nueve archivos siguientes pertenecen al checkout raiz y se preservan sin atribuir autoria. Rutas absolutas, tamanos y hashes antes/despues se registran en switch-gpu-trial.json. La ruta relativa identica en el worktree es otra copia; ninguna de estas nueve rutas se incorpora al commit.
- `V:\masseffect\me1-sw2\.sentry-native\installation_id`
- `V:\masseffect\me1-sw2\dist\probe.nro`
- `V:\masseffect\me1-sw2\PROGRESS.md`
- `V:\masseffect\me1-sw2\runtime\host\host_libc_patch.sed`
- `V:\masseffect\me1-sw2\runtime\host\test_heap.c`
- `V:\masseffect\me1-sw2\runtime\switch\source\lift_heap_core.c`
- `V:\masseffect\me1-sw2\runtime\switch\source\lift_heap_core.h`
- `V:\masseffect\me1-sw2\runtime\switch\source\lift_heap.c`
- `V:\masseffect\me1-sw2\runtime\switch\source\lift_threads.c`
