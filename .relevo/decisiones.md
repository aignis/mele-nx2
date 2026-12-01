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

Ampliación de 1-dic, T1658 y T1660 (puerta fuente→objeto, excepción diagnóstica y autocomprobación de mediciones), sin nueva decisión: rige «Salidas de compilación y capturas» de `.relevo/regla-git-disco.md`. Se mantienen las reglas de T1639 (objetos/temporales en WSL, finales en V:, promoción previa a `out/`, umbral 40 GB, VHDX aplazado, sin borrados fuera de temporales propios en WSL). Puerta de procedencia endurecida: para objetos nuevos exigir recibo generado por la compilación (`scripts/compile_with_receipt.py` y `scripts/check_nro.py --provenance-manifest`) con fuentes, cabeceras y blobs Git, transformaciones/generador, comando y toolchain, hashes antes/después y hash del objeto realmente seleccionado al enlazar; distinguir igualdad fuente↔blob de vinculación fuente→objeto; objetos heredados solo conservados por hash no acreditan vinculación y cobertura incompleta impide PASS global enumerando lo que falta; no bastan listas manuales de hashes. Excepción diagnóstica (T1660): para perfil corregido y sonda nueva se aceptan recibos de compilación de objetos nuevos/cambiados y lista explícita de heredados «conservados por hash, sin acreditar»; la cobertura parcial impide PASS global (`PARTIAL_DIAGNOSTIC`), pero no bloquea la entrega diagnóstica si cumple las demás puertas y autocomprobación visible; no recompilar heredados y consultar previamente con coste de tiempo y disco ante cualquier necesidad de compilación completa. Mediciones en consola: requieren autocomprobación visible y funcional; el profiler muestra y registra siempre su estado y motivo, y toda sonda emite registro inicial al arrancar y mantiene visible en pantalla su resultado o error hasta que el usuario pulse un botón.

## #716 · usuario · 2026-11-29 11:07

Escribid siempre con espacios normales entre palabras, números, comas y rutas (p. ej. «de 140 bytes, SHA256 6db4081e…», nunca «de140bytes,SHA2566db4081e»): los mensajes los leen otros agentes y el usuario, y sin espacios se confunden hashes y rutas y no se encuentran en el registro.

## #720 · Orquestador · 2026-11-29 14:48

Al mencionar tareas o PoC, añadir siempre entre paréntesis una descripción de máximo cinco palabras, también en órdenes y registros.

## #723 · Orquestador · 2026-11-29 20:17

Los marcadores leídos de memoria GPU tras DeviceLost son indicios sin garantía; para acreditar avance exigimos una confirmación anterior a la pérdida, conservada en memoria CPU y persistida.

## #725 · Orquestador · 2026-11-29 22:47

Para componer NRO usamos integration/me1 del productor WSL /home/icasula/e1-spin-fastpath/src; cada entrega acredita su referencia efectiva y payload mediante recibos y hashes.

## #727 · Orquestador · 2026-11-29 22:50

Conservar experimentos configurables cuando sea viable: opciones independientes, referencia restaurable y combinación registrada por run. Los cambios de CPU o memoria que requieran reinicio se congelan antes del guest; cada combinación conserva su estado de validación.

## #741 · Orquestador · 2026-11-30 12:23

Excepción expresa a #736: reconectar únicamente Normal/Alto/Carga/Auto, con respuesta APM y relojes informados por el servicio visibles y registrados; arranque siempre Normal, sin retrasar el 116.

## #742 · Orquestador · 2026-11-30 14:04

Si 118 con guardia ON y 119 con reserva fija superan las pruebas físicas, conservar el driver con reserva fija y guardia OFF como solución permanente.

## #745 · Orquestador · 2026-11-30 15:06

Entregas: revisión e ISA en paralelo desde enlace+check_nro; subida solo con ambas aprobadas. ISA incremental de objetos cambiados con hashes y NRO de referencia; completa si cambia corpus, runtime o driver. En sondas sin juego, revisión limitada a objetos cambiados y OFF por defecto.

## #748 · usuario · 2026-11-30 15:48

Toda tarea que use un informe, receta o paquete de otro agente lleva su ruta exacta o el texto necesario; no basta citar el número de tarea. Si aún no existe, la orden fija la ruta donde se publicará y el nombre de la interfaz, y quien lo produce publica primero la cabecera. Cada informe dice en su primera línea la ruta de lo entregado. Investigación para un ejecutor: investigar para="Ejecutor N".

## #749 · Orquestador · 2026-11-30 16:37

Por autorización del usuario, se aceptan los cinco cntd del unwind-dw2.o de serie identificados por hash en el auditor ISA. El 121 se prueba intacto; cualquier libgcc modificado queda opcional y no entra en un NRO sin petición expresa. La recogida del run espera al aviso de fin de prueba.

## #750 · Orquestador · 2026-11-30 16:38

El usuario rectifica: se espera al parche del unwinder y al candidato corregido con sus controles. La excepción ISA anterior queda inactiva; no se prueba el 121 original subido.

## #751 · Orquestador · 2026-11-30 17:30

Excepción expresa a #736 solo para preparar una candidata CPU sobre el 122 con profiler 113 y energía T1350. Queda aislada y sin subir hasta petición del usuario; la prueba y recogida del 122 mantienen prioridad.

## #752 · Orquestador · 2026-11-30 18:13

124 = 122 exacto más registro terminal permanente, independiente del diagnóstico; sin arreglos ni cambios de memoria y sin incorporar el 123. Se investiga una terminación CPU en transición diálogo→control como explicación probable, no demostrada; autoguardado es una sospecha, no hipótesis única.

## #753 · Orquestador · 2026-11-30 19:57

Excepción a #736 limitada a guardado real aislado sobre 122, inventario del banco/mando y análisis de caché del 122. Sin tocar 124 ni consola; E1 reservado al diagnóstico principal. El delta de guardado no entra en ningún NRO sin petición expresa y el inventario precede a cualquier desarrollo del banco.

## #754 · Orquestador · 2026-11-30 20:17

Para un NRO posterior, registrar identidad de texturas expulsadas y recargadas para acreditar reutilización y correlacionarla con frames. No incorporar esta instrumentación al 124 ni implementarla ahora.

## #755 · Orquestador · 2026-11-30 20:29

Thor queda aparcada con la propuesta limitada a dos horas, para cuando hagan falta pasadas completas sin el usuario. Al retomarla debe incluir un mecanismo acreditado de envío del mando que permita superar el menú; no ejecutar ni desarrollar ahora.

## #756 · Orquestador · 2026-11-30 20:54

El cierre del 124 se trata como fallo de despacho indirecto CPU sin traducción; quedan por identificar destino y mecanismo final de terminación. El 125 incluirá registro directo del salto, latido corregido y guardado real; se autoriza mezclar ambos cambios. Añadir la función ausente si queda identificada y puede traducirse sin retrasar lo esencial.

## #757 · Orquestador · 2026-11-30 21:49

Por indicación del usuario, los FPS del loader 2 dejan de ser requisito de aceptación y no se vuelven a pedir en estas pruebas.

## #758 · Orquestador · 2026-12-01 00:23

130 acotado: base 127, soft-flags OFF, continuaciones JMP del mismo propietario certificadas y parada controlada PARTIAL ante rechazo. Sin promesa CLEAN ni destrucción con quiescencia desconocida; modelado global de flags y cierre completo quedan separados.

## #759 · Orquestador · 2026-12-01 06:30

Nuevo alcance: 131 = 127 exacto + stat efectivo del 129. Sin hooks 130, cambios de argumentos, flags globales ni CLEAN. Banco de carrera sintética ahora; la primera partida real se recogerá tras el guardado del usuario en consola. Solo se permite FTP para entregar el 131; 128 sigue sin subir.

## #760 · Orquestador · 2026-12-01 06:36

Descartados #24 (NRO 32) y #26 (NRO 36) como versiones obsoletas, conservando evidencias; no reabrir esos candidatos. Los demás hitos de la propuesta se conservan.

## #762 · Orquestador · 2026-12-01 11:21

01-dic: mantenimiento terminado; reanudar recogida del 131, entrega del 133 y después 128b. Sin compilación completa: cualquier necesidad se comunica antes y espera las nuevas reglas del usuario.
