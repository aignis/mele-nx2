# Estado HLE activo por fibra (corte E1, 23-nov-2026)

Implementa la primera cobertura propuesta por el Investigador en out/inv-combined-stall/REPORT.md y acotada en docs/stall-host-static-20261123.md. No identifica por si sola la causa del cuelgue. No se integra pausa/contexto, ni muestreo de PC, ni se transfieren o construyen NRO en este corte.

## Activacion y procedencia

Opt-in de compilacion LIFT_HLE_OBSERVER. El constructor existente admite `--stall-observer --hle-observer`; exige ambas opciones para el nuevo modo, incluye el contrato LIFT_HLE_OBSERVER-v1 en la identidad y pasa el define a todos los objetos recompilados. No hay activacion implicita en NRO anteriores. Sin el define, dispatch y scheduler generan el mismo ensamblado que e328f26 (comparacion AArch64 -O2 sin debug, normalizando solo .file). Los IDs de futuras construcciones siguen dependiendo de todas sus fuentes, como antes.

La implementacion esta incluida una sola vez desde lift_dispatch.c mediante lift_hle_observer_impl.h: no agrega miembros de enlace ni reutiliza objetos antiguos para incorporar la sonda. lift_threads.c publica el ciclo de vida. lift_nro_io.c consume el API publico, sin leer tablas privadas del scheduler. Activar solo en el runtime con un unico hilo OS escritor; las fibras se alternan cooperativamente sobre ese hilo. No soporta escritores OS concurrentes, signal handlers que entren en HLE ni saltos no locales arbitrarios fuera del wrapper.

## Contrato de publicacion

- Slots -1 (principal) y 0..47; asercion de compilacion contra THREAD_MAX. Cada entrada captura slot y marco anterior en la pila propia de esa llamada, antes de resolver nombre o ejecutar el cuerpo HLE. El retorno restaura ese marco, incluso despues de callback anidado y yield a otra fibra. No usa una etiqueta global para reconstruir el padre.
- Identidad = valor numerico del shim de entrada; site = sitio guest recibido por host_shim_hit. Se interpretan junto al build y el mapa de importaciones sellado; identity no es PC guest ni nombre dereferenciable desde UI. depth cuenta anidacion HLE del slot. Las rutas nativas memcpy/memmove/memset se clasifican antes de ejecutar su cuerpo, en el mismo camino de publicacion que las otras HLE.
- Cada publicacion invalida primero la generacion (impar), escribe cada campo atomico y termina con generacion par. Todas las operaciones son seq_cst, incluidos los payloads: no hay lectura concurrente de campos C ordinarios ni suposicion de orden fuerte x86 para ARM. Se exige u64 siempre lock-free al compilar. La preparacion privada del escritor no es estado publico; el inicio observable de publicacion es la invalidacion de generacion.
- El lector hace UN intento acotado: generacion0 -> unknown, impar o modificada durante lectura -> busy. En ambos casos borra toda la salida antes de devolverla. No devuelve una copia anterior como valida, no espera, no reintenta ni toma locks. La instantanea valida se lineariza en el intervalo comprobado; no promete que no empiece otra publicacion despues de la comprobacion final.
- Al salir se publica el padre restaurado (o depth0/identity0/site0 al terminar la HLE exterior), y se conserva un evento LEAVE separado con identidad/sitio/profundidad/ruta de la llamada que salio. RESET y RETIRE incrementan lifetime y limpian el activo; cubren inicializacion, reutilizacion, retorno normal de fibra y pthread_exit no retornante. Un marco de un lifetime anterior no puede resucitar estado tras reset/retire.
- Las tablas publicas usan solo campos atomicos. Las tablas del propietario y los marcos locales no se leen desde UI. No se cede ni se llama a IO, callback o asignacion dentro de la publicacion. Los hooks de interrupcion existen solo en el banco de pruebas.

No se mantiene un historial completo de cada evento: las publicaciones posteriores sustituyen la ultima. Una HLE suspendida conserva su marco activo en su slot; eso NO significa que ese slot este ejecutandose ahora. Un RESET/RETIRE con depth0 tampoco prueba existencia o estado runnable de una fibra.

## Salida independiente de los comparadores historicos

Con ambos observadores activos, el sampler agrega49 registros HLE_STATE por grupo, antes de STALL_END. Campos: build/seq/slot, valid/busy/generation, lifetime, identity/site/depth/route, event y event_identity/event_site/event_depth/event_route. En busy/unknown, todos los datos de snapshot son cero. valid1/depth0 es un estado coherente sin HLE activa, distinto de unknown. No modifica los campos o esquemas STALL_SAMPLE/SLOT/END; un error de escritura HLE_STATE participa en io_ok del grupo.

route:0 resolving,1 generic,2 memcpy,3 memmove,4 memset,5 unresolved. event:1 reset,2 enter,3 resolve,4 leave,5 retire. Un route resolving visible puede localizar la resolucion de importacion antes del contador HLE; no implica HLE resuelta. Eventos y generacion son por slot; los49 snapshots no son atomicos entre si y no ofrecen un PC actual ni una pila completa.

El API de lectura y la publicacion no esperan; el sampler existente sigue haciendo formato/escritura SD despues de copiar los datos, con su coste y posibles esperas de IO previos. No se afirma que todo el volcado UI sea no bloqueante. La instrumentacion habilitada agrega trabajo por cruce y49 lineas por muestra: no sirve para comparar rendimiento del juego sin medir su perturbacion.

## Evidencia reproducible local

Desde WSL, con destinos nuevos:

```sh
python3 scripts/check_hle_observer.py --out /mnt/v/masseffect/me1-sw2/out/NEW-controls --baseline /mnt/v/masseffect/me1-sw2/out/e1-hle-observer-baseline-20261123
python3 runtime/switch/test/test_stall_observer.py --hle-observer --out /mnt/v/masseffect/me1-sw2/out/NEW-sampler
python3 runtime/switch/test/test_stall_observer.py --out /mnt/v/masseffect/me1-sw2/out/NEW-sampler-disabled
```

El baseline contiene las dos fuentes originales de e328f26 obtenidas con Git Windows. Sin --baseline se ejecutan los controles funcionales pero no la comparacion de ensamblado desactivado.

Resultados en out/e1-hle-observer-controls-v3: dispatch real, lift_threads.c real y ctx_switch ARM real bajo QEMU; solo cuerpos guest/servicios HLE sinteticos. HLE anidada depth2, restauracion del padre, cesion efectiva entre main/fibra y retorno, salida pthread_exit, reset con marco obsoleto, lecturas inyectadas en cada etapa de publicacion y cambio de generacion durante lectura.23 comprobaciones de estado,858 lecturas busy con salida cero,2 comprobaciones dentro del memmove nativo (una entrada memcpy y otra memmove), bytes/retornos correctos y memset clasificado. Ejecucion desactivada tambien pasa. Se compara ensamblado sin observador de dispatch y threads contra baseline: identico.

Lector y escritor OS independientes bajo QEMU:100.001 publicaciones,20.336 lecturas validas y71.984 busy en esta ejecucion, sin snapshots mezclados aceptados. Los recuentos dependen de la planificacion y no son cuotas ni benchmark.

Cinco mutantes fallan por asercion (salida -6): aceptar generacion impar como valida, omitir segunda comprobacion de generacion, perder padre anidado, omitir clasificacion nativa memcpy y conservar HLE de fibra terminada. Son controles negativos esperados, no errores aceptados del runtime.

out/e1-hle-sampler-controls-v2:5/5 controles sobre la funcion real extraida del sampler; incluye payload antiguo no cero con generacion ocupada y exige HLE_STATE busy con ceros. out/e1-hle-sampler-disabled-v1:5/5 originales. Se adapto el extractor del test a los #ifdef anidados; no se alteraron los comparadores.

out/e1-hle-sdk-objects-v1: compilacion de lift_dispatch.o, lift_threads.o y lift_nro_io.o mediante Makefile.runtime-lift real y devkitA64/libounce, con observadores, GFX, NOLOG y quota1000. Solo objetos, sin enlace/NRO. Log conserva dos warnings de funciones de traza no usadas; no hay errores. No acredita ejecucion Horizon ni el mecanismo pausa/contexto que E2 valida aparte.

out/e1-hle-review-20261123: controles CLI de opcion dependiente y ayuda; hashes de comparadores y resultado previo conservado; manifiesto de evidencia del corte. Los directorios de intentos intermedios se conservan, incluidos el primer enlace del fixture con stub quota duplicado y el primer extractor que terminaba en el #endif interno. Los resultados finales usan los destinos anteriores.

## Limites y siguiente revision

Comparadores originales identicos por bytes. pair-cli-result.json historico sigue UNKNOWN, salida1, por baseline movil; COMBINED sigue CPU_PROGRESS_ONLY. No se convierte SELECTED_WINDOW_COMPLETE en PASS global, ni se acredita imagen, frame o causa terminal.

Este corte permite localizar una HLE o callback anidado sin deducirla de la ultima crumb. No incluye fases internas especificas de lock/FIOS/PM4, estado del worker nuevo, backtrace o PC. Requiere revision del protocolo, pruebas y procedencia antes de preparar/transferir cualquier NRO combinado. No cambia cuotas, esperas, renderer, recursos ni comportamiento de pausa/contexto.
