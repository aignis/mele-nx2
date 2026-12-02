# Decisiones del equipo

Objetivo: Objetivo final: ejecutar el binario de PS4 de Mass Effect en la Switch 2 a 60 fps estables.

Las escribe Relevo: no edites este fichero (cámbialas con órdenes de decisión o desde la app). Las antiguas y las retiradas están en decisiones-anteriores.md.

## #267 (fijada) · Orquestador · 2026-11-24 20:44

22-nov, cambio de criterio del usuario: PoC de viabilidad acreditada. Priorizar una arquitectura correcta, estándar y genérica, con visión conjunta de traducción estática de CPU, HLE, traducción y precompilación de shaders, procesamiento PM4, memoria y sincronización. Las entregas deben cerrar capacidades técnicas verificables. Las mejoras puntuales de FPS y la aparición de Shepard serán resultados de regresión, no criterios suficientes de entrega. Reutilizar implementaciones maduras y justificar toda especialización.

## #297 (fijada) · Orquestador · 2026-11-24 20:44

22-nov, instrucción del usuario: sustituir la deuda arquitectónica por implementaciones existentes como prioridad. El renderer propio no tiene equivalencia funcional acreditada con upstream. Integrar video_core como conjunto, conservar las regresiones y retirar cada camino sustituido tras comprobar su reemplazo. Medir corrección, cobertura y rendimiento de la integración.

## #655 (fijada) · Orquestador · 2026-11-26 10:50

Por indicación del usuario, ni el orquestador ni los agentes usarán rutas wsl.localhost; usar siempre rutas Linux /home/icasula vía wsl -d Ubuntu --. Cuando el usuario pida imágenes, copiarlas a V:\masseffect\me1-sw2\out\png\ y entregarlas en rutas de Windows.

## #659 (fijada) · Orquestador · 2026-11-26 12:48

Por indicación del usuario, mover en la Switch 2 a `/switch/old/` (sin borrar) los NRO y sondas ya demostrados deprecados cuando haya una versión posterior verificada, manteniendo en `/switch/` solo el 09 de referencia y los candidatos activos.

## #661 (fijada) · Orquestador · 2026-11-26 14:20

Por indicación del usuario, pipeline rápido de NRO: mantener siempre tests unitarios rápidos del cambio (una vez en E1), compilación .a Switch con verificación de .o modificados, enlace limpio en integration/me1 (run-link), check_nro y subida FTP verificando tamaño remoto SIZE (sin re-descargar 182 MB). Saltar por defecto tests duplicados en E2, manifiestos extensos/doble rama y reducir banco PC a 1 pasada (o 0 si es solo umbral/log). Reservar ISA, host+QEMU y revisión del Investigador solo para cambios de CPU, runtime, concurrencia, lifter o arquitectura mayor.

## #732 (fijada) · Orquestador · 2026-11-30 08:14

El 104 pasa a ser la referencia física de rendimiento por indicación del usuario: conservar binario y configuración exactos, contrastándolos con sus logs. Las candidatas ya preparadas sobre 84 mantienen su referencia declarada; no atribuir la mejora a un cambio concreto sin evidencia.

## #736 (fijada) · usuario · 2026-11-30 10:52

30-nov, por indicación del usuario: solo se trabaja en el crash al final de los vídeos Bink (DeviceLost). Una prueba cuenta si el loader 2 va a 25 FPS o más y pasa el loader 2 y la cartela. CPU, LTO, C++, FEXCore, profiler, métricas y overlay congelados hasta nueva orden.

## #739 (fijada) · usuario · 2026-11-30 12:17

Por indicación del usuario: tras descargar y verificar un run de la consola (tamaños o hashes), quien lo recoja lo mueve por FTP con RNFR/RNTO, sin borrar, de /me1/runs/<build>/<run> a /me1/runs-old/<build>/<run>, y solo si la prueba ya terminó. /me1/runs queda solo con runs pendientes de recoger.

## #743 (fijada) · usuario · 2026-11-30 15:00

Por indicación del usuario, al Investigador: en cada análisis usar como máximo unos 20 comandos, agrupando las comprobaciones en scripts que impriman solo el resumen y sin hacer nunca cat de ficheros enteros; si no basta, entregar lo obtenido y pedir seguir. Sustituye al límite anterior de 10.

## #744 (fijada) · usuario · 2026-11-30 15:00

Por indicación del usuario: ningún NRO ni entrega espera a una mejora opcional ni al trabajo de otro agente si lo esencial ya está listo; lo opcional entra en el siguiente NRO. Al encargar una tarea que depende de otra, indica qué parte puede entregarse sin esperar.

## #747 (fijada) · usuario · 2026-11-30 15:12

FTP de la consola siempre abierto y autorizado: 192.168.1.36:5000; si no responde, probar 1337. Una sola conexión por lote, un comando cada vez y al menos 1 s entre operaciones. Ante fallo, 2 reintentos como mucho con 5 s de espera y avisar al usuario con el error exacto. Toda subida, recogida o archivado se hace con tools/sw2_ftp; si le falta algo, se amplía ese script, no se escribe otro.

## #761 (fijada) · Orquestador · 2026-12-01 08:39

Reglas permanentes de Git y disco en .relevo/regla-git-disco.md, por instrucción del usuario de 1-dic: push y ls-remote antes de cerrar tareas, ramas entrega, worktrees fijos, controles de espacio y lotes de retirada con aprobación expresa. Sustituyen #667; no apagar WSL ni compactar VHDX.

## #760 · Orquestador · 2026-12-01 06:36

Descartados #24 (NRO 32) y #26 (NRO 36) como versiones obsoletas, conservando evidencias; no reabrir esos candidatos. Los demás hitos de la propuesta se conservan.

## #762 · Orquestador · 2026-12-01 11:21

01-dic: mantenimiento terminado; reanudar recogida del 131, entrega del 133 y después 128b. Sin compilación completa: cualquier necesidad se comunica antes y espera las nuevas reglas del usuario.

## #763 · Orquestador · 2026-12-01 22:22

01-dic: CPU a 998 MHz de fábrica; no overclock ni candidatas de relojes.

## #764 · Orquestador · 2026-12-01 22:22

01-dic: rendimiento sobre 133 primero: barreras; después renderer, una variante por cambio. Perfil C en segundo plano. No modificar dc civac/dc cvac del driver antes de medir el coste físico del flush.

## #765 · Orquestador · 2026-12-01 22:46

Noche 1/2-dic: autonomía hasta terminar o 07:00 UTC, sin pedir decisiones al usuario. Atascos de más de 30 minutos se aparcan con evidencia. E4 no recibe trabajo crítico.

## #766 · Orquestador · 2026-12-01 22:46

Noche 1/2-dic: ningún borrado ni push forzado; nuevas salidas y temporales fuera de /home, binarios fuera de Git y 40 GB libres antes de compilar. Arranque/UI, reloj y driver permanecen intactos.

## #767 · Orquestador · 2026-12-01 22:52

139/140/141 son candidatas de medición: subir al pasar puertas aunque falte estimación defendible; umbral del 5 % solo para renderer y otros extras.

## #768 · Orquestador · 2026-12-01 22:58

La retirada de barreras en 141/142 exige propiedad exclusiva demostrada: TLS y RBP no bastan; conservar las 64.910 barreras PF/AF mientras siga abierta esa prueba.

## #769 · Orquestador · 2026-12-01 23:06

Iteración continua hasta que escriba el usuario: mínimo tres agentes trabajando, reserva de cinco ideas y crítica cada dos horas. A las 07:00 UTC se informa y se sigue; después, actualización horaria si hay novedades.

## #770 · Orquestador · 2026-12-01 23:06

Entregas nocturnas sobre 133: escalera CPU acumulativa, aislados de medición y un laboratorio renderer con opciones OFF al arrancar. Máximo diez NRO nuevos en SD; expediente de arranque obligatorio además de las puertas existentes.

## #771 · Orquestador · 2026-12-01 23:11

Priorizar CPU activa —indirecto, HLE y flags— frente a la hipótesis refutada de spin-heap. En renderer, acreditar fuentes efectivas y priorizar T351 por rangos cambiados; diagnósticos después de demostrar transiciones seguras y equivalencia OFF.

## #772 · Orquestador · 2026-12-02 03:10

Packed32+32 será un piloto exclusivamente ASM sobre I02, conservando su corrección de cuota; C11-64 fuera de alcance mientras no haya accesos C al payload. Aparcar nuevos selectores HLE hasta disponer de frecuencia física.

## #773 · Orquestador · 2026-12-02 03:45

Usar la plaza9/10 para I05-strlen, ya aprobado, y reservar la10/10 para I06-packed-cache. I05 sigue como comparación aislada contra I02; no acumula I03 ni I04.

## #774 · Orquestador · 2026-12-02 05:04

Detener nuevas composiciones offline mientras falten revisión y plaza; conservar I06/I07 y priorizar contratos de sincronización antes de ampliar la cadena de caché sin perfil físico.

## #775 · Orquestador · 2026-12-02 06:37

V:\masseffect y sus worktrees están autorizados. Resolver permisos al recibirlos, sin dejar vencer los10min. Denegar borrados masivos sin confirmación expresa y anotarlos en .relevo/borrados-pendientes.md.

## #776 · Orquestador · 2026-12-02 06:37

Cada git push se ejecuta en una orden independiente, sin otros comandos. No incluir en scripts el literal que provocó los falsos avisos del guardián.

## #777 · Orquestador · 2026-12-02 06:43

El cupo pasa a15 NRO nocturnos activos en /switch/. Los archivados en /switch/old/ dejan de contar. Conservar controles independientes; archivar solo versiones con obsolescencia acreditada, sin borrar ni sobrescribir.

## #778 · Orquestador · 2026-12-02 07:05

Por orden del usuario, cerrar barreras: N01, M01,141,142, otras DMB y diamantes TSO; conservar evidencias y no asignar más agentes a esa línea.

## #779 · Orquestador · 2026-12-02 07:05

Prioridad: correlación física de coste por draw y perfil del hilo principal mediante C sobre133 exacto. No subir más candidatas de despacho hasta disponer del perfil o del coste por draw.

## #780 · Orquestador · 2026-12-02 07:05

Comparaciones físicas con partida y cámara idénticas. Las cifras de ayer y hoy no permiten atribuir regresiones; Thor aporta pistas CPU, nunca confirmación física ni análisis del renderer.

## #781 · Orquestador · 2026-12-02 07:16

Profiler sobre133: preservar lift_heap.o y lift_heap_core.o, comprobar lift_heap_dispatch fuerte y resuelto,554 LOAD e inventario completo sin omisiones silenciosas; prohibido heredar plantillas128c/136.

## #782 · Orquestador · 2026-12-02 07:16

Coste por draw: alinear SAMPLER/T633 en tramos estacionarios intra-build; cocientes descriptivos no prueban causalidad. Parte fija solo si variación y colinealidad permiten estimarla; cámaras distintas impiden atribuir deltas entre builds.

## #783 · Orquestador · 2026-12-02 09:11

Nueva ventana Thor autorizada: 2-dic09:10–11:10UTC (10:10–12:10Madrid). Solo guardados de consola y pulsacionesX/CROSS; si no cargan, parar y explicar motivo antes de otra vía.

## #784 · Orquestador · 2026-12-02 09:32

Publicación para revisión externa: remoto público; excluir juego, código traducido, objetos, NRO/ELF, guardados y secretos también del historial nuevo enviado. Publicar con push normal; mezclas no separables quedan fuera y documentadas enINDICE.md. No alterar árboles activos.

## #785 · Orquestador · 2026-12-02 09:38

PerfilThor del principal: seleccionar suTID y muestrear tiempoCPU; SIGALRM/ITIMER_REAL global no basta. Contadores de llamadas y esperas se presentan aparte; PC enlocks no equivale a tiempo bloqueado.
