# Meseta STALL + HLE: ventana Horizon del 23-nov-2026

Ya hay evidencia suficiente para cerrar el NRO: se notifico al orquestador tras verificar dos lecturas, continuidad y grupos10/17 separados69,956428192s. No acredita cierre completo del guest, causa del cuelgue ni PASS del juego. No se solicita repetir este candidato para obtener mas muestras equivalentes.

## Identidad, recuperacion y comparadores

Evidencia local: `out/console/hle-stall-active-read-20261123-115339`. Primera lectura11:53:39 local (10:53:39 UTC): `first.partial`,771514 bytes, SHA256 `fb157c8d107644829615d98dfc7ce6fc5167001303e5b982ed62b54569253efb`. Segunda lectura util11:55:29 (10:55:29 UTC): `reread-115529-root-ME1-STALL-276b82de35b6b6dc.partial`,1083874 bytes, SHA256 `a2ab81ecc626acb554b6ae3b0b05fb407f27853264b32a5e73513d588772b9d4`.

El segundo archivo extiende al primero byte a byte, sin reescritura, con un unico COMBINED_BOOT build=ME1-STALL-276b82de35b6b6dc y un unico contexto same_main=1/cpu0x12bcbf30/quota1000. El handle muestreado del runtime es0x2e81e4. Vinculo de run: arranque/contexto unicos y continuidad append, no ID kernel ni deduccion a partir del nombre del archivo. Es el build nuevo con HLE; no se presume otro arranque entre lecturas.

Tambien se recuperaron archivos del build anterior959b44bcf4c5905b: su partial617983 bytes declara ese otro BOOT, cpu0x12bc9f10, ultimo grupo18 y HLE_STATE0. No es prefijo de la captura nueva y no se usa para inferir actividad HLE. Los dos logs raiz solo contienen LIFT_MAIN; los logs grandes de /switch se guardan separados por build/ruta. Los logs /switch no contienen COMBINED_BOOT: no reciben por si solos el vinculo de run demostrado para partial. El log nuevo de42.367.482 bytes acaba tras GUEST_FLIP1697 y LIFT_EXIT; este ultimo no demuestra retorno guest, salida manual ni hora de cierre del programa.

Los dos550 anteriores no prueban que el usuario cerrase o reiniciase: LIST seguia anunciando el archivo y la nueva lectura mediante CWD+RETR relativo tuvo exito. Causa FTP desconocida. `second.partial` vacio y cualquier recovered vacio son placeholders de transferencias fallidas, no una segunda muestra. Errores, listings y metadatos originales conservados. Operaciones remotas exclusivamente LIST/CWD/RETR y sesion FTP; ningun recurso renombrado, archivado ni escrito.

Se ejecutaron los comparadores revisados, cuyos hashes coinciden con las copias del paquete sellado998 artefactos (review-manifest SHA256584b83a8232f9e5b7c8def5db20f939a85fe9d00bfa86138b91032055825a057). Tanto check_stall_pair como check_hle_stall_pair devuelven salida1/UNKNOWN sobre las lecturas completas. Motivo: grupo inicial1, linea73, progreso adyacente pasa de HLE0/switches0 a HLE866554/switches240518. No se modifico el comparador ni se editaron/resecuenciaron logs para obtener PASS.

`analyze-selected.py` reutiliza el analisis suplementario anterior de E1 y agrega comprobaciones HLE. Resultado separado SELECTED_WINDOW_COMPLETE: offsets originales, sumas de slots, io_ok,49 entradas por grupo, generacion/lifetime coherentes, identidad y continuidad; no sustituye UNKNOWN global. Los482 registros STALL de la segunda lectura cumplen los esquemas revisados; controles de fuente en stall-schema-check.json. Fuentes de comparadores, comandos/retornos y hashes en comparator-provenance.json y archivos *.reread-result.json. COMBINED permanece CPU_PROGRESS_ONLY.

## Ventana y observacion

Grupos10 y17: rangos originales incluyendo progreso anterior/posterior13473..13553 y14096..14176. Grupo10 tick_begin8310918162468/tick_end8310918162505/trailer8310931747336; grupo17 tick_begin8313117885717. Frecuencia31250000Hz estable. Intervalo minimo entre trailer10 e inicio17:69,956428192s. Existen todos los grupos intermedios10..17, sin salto de secuencia ni cambio de progreso de meseta.

CPU rc0 en ambos, ticks6100129037 a8298398474, incremento2198269437. Bloques109346031, HLE75412631, switches3507940 y submitflip1697 permanecen iguales; tampoco cambian slots/last_indirect. No convertir ticks a porcentaje de CPU sin validar completamente semantica Horizon.

Worker valido1/busy0, seq6784, flip1697, mark3/END, result0 y wall_ns265865548700896 estables. Esto es la ultima marca, no estado OS ni GPU idle. El GUEST_FLIP del log complementario apoya retorno del sink, sin demostrar retorno completo de SubmitFlip ni causa de meseta.

En cada extremo hay49 HLE validas, busy0/unknown0, todas con generacion par. Lifetime, generacion y todos los payloads se mantienen iguales; el chequeo monotono de publicaciones entre grupos no encuentra regresion ni cambio oculto aceptado. Hay24 marcos activos de profundidad1/route1/event3 y25 slots sin HLE activa; no hay callbacks depth2 publicados en esos extremos.

Atribucion por site guest del import_map sellado (sin asumir base de carga nativa):

- sceKernelUsleep: slots -1,7,18,19; site0x1cf4a00.
- sceKernelWaitSema: slots0,1,2,3,10,27; site0x1cf5f80.
- scePthreadCondWait: slots4,5,6,8,9,11,12,13,14,21; site0x1cf5e20.
- sceKernelGetProcessTimeCounter: slot15; site0x1cf4ce0, lifetime4/generacion10002810.
- sceKernelWaitEventFlag: slots24,25,26; site0x1cf7270.

Los slots16/17 publican RETIRE, lifetime3;20/22/23 publican LEAVE depth0;28..47 conservan RESET inicial. Main lifetime1;slots0/1/15 lifetime4;otros slots usados activos lifetime2. Esto demuestra las publicaciones leidas, no estado runnable o existencia de hilos actuales. Detalle numerico en active-hle-names.json y selected-analysis.json. Los punteros identity quedan crudos: no se ha medido independientemente una base de carga para resolverlos como direcciones ELF.

## Diagnostico y siguiente paso

Hay CPU contabilizada sin nuevos cruces instrumentados, switches efectivos ni publicaciones HLE observadas en la ventana. El corte reduce la lista de marcos HLE pendientes a cinco APIs; no identifica cual se esta ejecutando. executing_slot=null: cualquiera de esas HLE puede estar suspendida. Una fibra depth0 tambien podria ejecutar un bucle guest de ramas directas sin pasar por los contadores. No atribuir el cuelgue a slot15, CondWait o WaitSema por su mera persistencia. No hay HLE de importacion nativa memcpy/memmove/memset activa publicada en esos extremos; una funcion host generica puede llamar internamente libc y no queda excluida.

Siguiente corte concreto propuesto, pendiente de revision: publicaciones atomicas cooperativas sin IO en me1_yield, con slot/lifetime capturados y fases entrada, antes/despues de lift_pm4_resume, decision sin runnable y antes/despues del ctx_switch. Agregar contador de intentos de yield frente a cambios efectivos. En host_shim_hit_inner, distinguir antes/despues del cuerpo HLE y del epilogo de trazas/IO, para separar API pendiente, suspension y logging. Si la fase se queda en PM4, publicar entrada/salida del paquete y job/frame/pc sin desreferencias UI. Lector acotado busy/unknown y controles de cesion, reentrada y lifetime como el corte actual. No pausa/contexto, modificaciones de cuota, timeout, espera, recursos o renderer.

Motivo de priorizacion estatica: lift_threads.c:170..193 llama lift_pm4_resume antes de comprobar runnable o incrementar switches. Por ello switches plano no implica que no se intente yield. lift_pm4_queue.c:64..105 procesa paquetes/IB y WAIT_REG_MEM; una espera individual tiene limites50ms/2s si avanza el reloj, sin demostrar limite global de una cadena. sw_libc_shims.c del paquete:2140 llama me1_time_yield desde GetProcessTimeCounter, que puede suspender ese marco. Estos enlaces hacen discriminante medir fases; no prueban PM4 culpable ni justifican cambiar el scheduler.

No hay frame, selector de personaje, menu visual completo ni fase1 acreditados. No se promueve runtime ni se altera el candidato. Entrega exclusivamente documental y evidencia local, sin volcados en Git.
