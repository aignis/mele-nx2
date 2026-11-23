# Probe local PM4 ? yield, 23-nov-2026

Nota de versi?n: este informe describe 38451cd. El runner actual y el contrato extendido est?n en docs/hle-yield-correlated-local-20261123.md; para reproducir esta primera versi?n usar el script del commit 38451cd.

Resultado: mecanismo reproducido en ARM64/QEMU con PM4 queue, scheduler cooperativo y ctx_switch reales. Un callback host sint?tico puede consumir CPU antes de la selecci?n runnable, con otra fibra RUNNABLE, HLE estable y switches estables. El retorno normal del callback permite seleccionar y ejecutar esa fibra. Esto NO demuestra defecto del renderer, causa Horizon ni identidad de la fibra que ejecutaba en el juego.

## Implementaci?n y contrato

Instrumentaci?n optativa `LIFT_YIELD_PROBE`, desactivada por defecto, en las fuentes reales `lift_threads.c` y `lift_pm4_queue.c`. No utiliza --wrap. No cambia elecci?n round-robin, estados, cuotas, esperas, renderer ni recursos. Publica entrada de yield, entrada/salida PM4, callback, rechazo reentrante por pumping, retorno PM4, decisi?n (destino -2 = ninguno; -1 = main), intento de switch y llegada efectiva/retorno. SWITCH est? antes de ctx_switch y acredita intenci?n; ARRIVE se publica en thread_start o despu?s de que ctx_switch retorna en el destino. No confundir SWITCH con ejecuci?n efectiva. El probe acredita ambas mediante replay y visitas al worker real.

Los marcos en pila guardan token ?nico, parent, profundidad, fase y lifetime por slot -1..47; cada salida restaura todo el payload del padre y conserva metadatos del evento saliente. Las entradas anidadas y los marcos de fibras distintas no se pisan. Los resets al inicializar, crear o retirar fibra invalidan marcos antiguos mediante lifetime. El worker terminado permanece en el yield terminal existente; su marco yield pendiente no equivale a callback activo.

`lift_yp_read` hace una lectura acotada sin reintentos: 0 unknown, 1 valid, 2 busy; devuelve ceros en unknown/busy. Publicaci?n y payload usan at?micas seq_cst lock-free de 64 bits y generaci?n par/impar, siguiendo el observador HLE existente. Un solo escritor OS (runtime cooperativo), lectores independientes. No asigna, bloquea ni hace IO en publicaci?n de producci?n. `LIFT_YIELD_PROBE_TEST` habilita exclusivamente en el test un hook que conserva hasta 4096 eventos en RAM y falla si se excede; imprime despu?s del tramo medido. No se ha hecho stress de lector OS concurrente para este nuevo payload.

El registro es por fibra: un callback pendiente puede estar suspendido durante un yield anidado. Para afirmar ejecuci?n actual hace falta seguir SWITCH ? ARRIVE y el slot ejecutante; una instant?nea aislada de callback pendiente no basta. La instrumentaci?n de decisi?n/switch cubre me1_yield, incluidas llamadas internas del scheduler sin interposici?n. No cubre como origen de switch me1_switch_to; el contrato de producci?n deber? etiquetar tambi?n esa ruta antes de interpretar globalmente ARRIVE.

## Prueba y evidencia

Fixture `runtime/switch/test/test_pm4_yield_probe.c`: arena sint?tica, un WAIT_REG_MEM sobre label que suspende la cola real y un paquete posterior que llama al callback sint?tico. Main libera el label y entra en yield; el worker ya est? RUNNABLE. Usa el observador HLE real con un marco sint?tico en site 0x1cf4ce0; NO ejecuta el cuerpo real de GetProcessTimeCounter, libc generada, corpus, dispatch HLE del juego, Vulkan, SD ni NRO. El site solo sirve de etiqueta de control, no identifica el ejecutante Horizon.

Resultados finales:

- PM4_YIELD_PASS mode=0 callbacks=1 visits=1 selections=2 switches=2 resumes=1 reentries=0 restored=0 cpu_ns=0
- PM4_YIELD_PASS mode=1 callbacks=1 visits=1 selections=2 switches=2 resumes=1 reentries=0 restored=0 cpu_ns=30033800
- PM4_YIELD_PASS mode=2 callbacks=1 visits=2 selections=4 switches=4 resumes=3 reentries=2 restored=1 cpu_ns=60053900

Modo 0 retorna sin bucle deliberado. Modo 1 mantiene callback activo al menos 30 ms de CPU con otra fibra RUNNABLE; exige HLE/generaci?n/token y switches invariantes durante ese tramo y ejecuci?n posterior del worker. Modo 2 hace dos tramos de 30 ms separados por me1_yield reentrante; la guarda pumping rechaza la entrada PM4 anidada, se ejecuta el worker, vuelve al callback padre y luego retorna normalmente. Se verifica expl?citamente el token/profundidad/fase padre restaurado. CPU medida por CLOCK_THREAD_CPUTIME_ID en QEMU; no extrapolar duraci?n al hardware.

Replay independiente de todos los eventos: token ?nico, parent/profundidad correctos, restauraci?n completa y, por cada SWITCH, siguiente evento ARRIVE en el destino con contador efectivo aumentado exactamente en uno. Llegadas efectivas: 2/2/4. Control final sin runnable: ninguna selecci?n ni switch adicional. Negativos lost-parent, missing-selection y missing-callback fallan assertions; missing-arrival termina el binario pero el replay lo rechaza. El exit 0 de ese negativo NO se cuenta como comportamiento v?lido. `results.json` registra expl?citamente el detector de cada negativo.

La regresi?n previa test_pm4_queue pasa en ARM/QEMU (WAIT, suspensi?n/reanudaci?n ordenada, IB, byte swapping y timeouts). Ensamblado AArch64 -O2, sin la macro, id?ntico al padre 1c5ace3 para lift_threads y lift_pm4_queue, omitiendo solo la directiva .file. No se ha acreditado binario Horizon instrumentado.

Evidencia local final: `out/e1-pm4-yield-probe-v6` en la ra?z del proyecto (fuera de Git): fuentes hashadas, comandos, salidas, negativos, ELF y manifiesto de hashes. Las carpetas v1..v5 son intentos anteriores, no la entrega. v1 pas? los tres casos pero fall? al consultar Git Linux sobre un worktree Windows; se resolvi? exportando baseline con Git Windows, sin reinterpretar ese intento como prueba completa.

SHA256 de results.json: 870ff02522c9f34679915754a85b3e66603f1ce838523d221c29912b419ee522.

Reproducci?n: exportar con Git las versiones byte a byte de `runtime/switch/source/lift_threads.c` y `lift_pm4_queue.c` de 1c5ace3cec9d550687f4d1efa8b79839b2f62fc3 a un directorio BASELINE, junto con `revision.txt` con ese SHA. En WSL/Linux ejecutar `python3 scripts/check_pm4_yield_probe.py --out NUEVO_DIRECTORIO --baseline BASELINE`. Requiere aarch64-linux-gnu-gcc y qemu-aarch64-static; crea el directorio de salida y rechaza reutilizarlo. En worktree Windows exportar baseline usando Git Windows; no usar git Linux con su .git de ruta V:.

## Contraste est?tico y criterio para llevar el corte al juego

Confirma la posibilidad planteada en docs/stall-host-static-20261123.md y docs/hle-stall-horizon-active-20261123.md: switches plano no implica ausencia de intentos yield. No prueba que los callbacks reales sean largos o infinitos. WAIT individual conserva los l?mites existentes; este test libera el label y no utiliza un timeout como discriminante. CondWait conserva sus dos bucles yield sin l?mite; con otras fibras RUNNABLE, switches deber?a avanzar salvo trabajo anterior a selecci?n u otra ruta host. WaitSema limita 64 yields, WaitEventFlag 500, Usleep depende del reloj hasta 10 s y GetProcessTimeCounter puede entrar en me1_time_yield. No se prioriza CondWait sin runnable como explicaci?n de las 24 HLE suspendidas. Los sitios son PLT compartidas, no callers identificados del juego. Prefijo/ep?logo de trazas e IO siguen siendo candidatos separados: este probe no los descarta.

Antes de otro NRO: contrastar estos resultados con el Investigador. Para trasladar el corte exigir un registro global coherente del slot realmente ejecutante y de la transici?n SWITCH/ARRIVE, contadores de intentos/selecciones/llegadas/retornos y correlaci?n lifetime/token con el HLE, sin inferir ejecuci?n de un marco suspendido. Cubrir tambi?n switches directos; etiquetar paquete/job/PC del callback real si la fase queda en PM4. Persistencia acotada desde un lector independiente, sin imprimir/SD en el escritor medido; conservar build/run, busy/unknown y continuidad entre muestras. Validar reentrada, reutilizaci?n de slot y negativa de llegada ausente en ese integrador. La lectura por slot existente no constituye por s? sola ese registro global.

Criterio discriminante en juego: dos muestras ?ntegras del mismo run con aumento CPU, mismo slot ejecutante y token callback PM4 sin salida, sin nuevos intentos de selecci?n ni llegadas efectivas, y runnable acreditado temporalmente. Si se observan decisiones sin destino, investigar disponibilidad runnable; si hay destino pero no ARRIVE, investigar transici?n; si ARRIVE progresa, no atribuir la meseta a scheduler detenido. Fase fuera de PM4 obliga a continuar en cuerpo/prefijo/ep?logo HLE. Una imagen de estado aislada o un switch anterior al destino no basta.

No se prepara, transfiere ni sustituye ning?n NRO/candidato FTP. Pendiente revisi?n del Investigador; no hay PASS Horizon ni promoci?n de runtime, renderer o fase 1.
