# B1 productizado: RBP no-frame, CFG conservador

Implementado en tools/rewrite_rbp_tso.py, rama e1/b1-tso-rbp-fix sobre
[72cbf0d0](https://github.com/aignis/mele-nx2/commit/72cbf0d02790c1425f0fdd533e1e993f5f6dbfc3).
Pase opt-in; no se modifica ninguna receta oficial, runtime, GPU, NRO ni rama de integración.

## Corrección necesaria al alcance anterior

La auditoría anterior omitía el signo menos en su predicado de base: reconocía
[RBP+...] y [RBP], pero no [RBP-...]. El cero inicial con aquel filtro NO cerraba
B1. Evidencia: code_194, _fn_0xa4532a, PC 0xa453ae, MOV RBX,[RBP-0x80].
El auditor anterior y sus datos históricos se conservan; independent_audit.py es
una copia con UN cambio de predicado, mostrado en independent-audit.diff y probado
con ambos signos/EBP. La nueva implementación es separada y no importa ese auditor.
Los recuentos corregidos, sobre las mismas 466 fuentes verificadas/reensambladas, son:

| Criterio de base RBP/EBP, ambos signos | ARM sin orden | Guest | Funciones | Bloques |
| --- | ---: | ---: | ---: | ---: |
| Estructural MOV RBP,RSP puro | 928 (723 GPR + 205 vector) | 849 | 129 | 52 |
| CFG conservador solicitado | 8.486 (6.373 GPR + 2.113 vector) | 8.272 | 588 | 219 |

Por tanto **219 objetos parcheados y 247 intactos**, en vez de 86/380. Los 2.119
anteriores son un subconjunto. El CFG incluye guardas de saltos indirectos capaces
de entrar en bloques interiores; es una sobreaproximación estática, no demostración
de que todos los caminos adicionales ocurran en el juego. No se toca RBP usado solo
como índice de otra base, vectores no-RBP, RSP implícito ni cadenas fuera de B1.

## Implementación y contratos

El pase analiza por función/PC los comentarios guest y aristas ARM emitidas
(b, b.cond, cbz/cbnz, tbz/tbnz). Solo excluye frame probado en TODOS los caminos,
establecido por MOV RBP,RSP y sin otra reasignación. POP/LEAVE retiran el frame;
RBP/EBP/BP/BPB, XCHG y prefijos VEX/LOCK se consideran. Desconocido es no probado.
Inserta únicamente DMB ISHLD tras carga y DMB ISH antes de store, incluidos GPR y
vectoriales, conservando barreras existentes, LDAPR/STLR y LSE. No utiliza scratch,
no cambia NZCV, bytes originales, etiquetas, contexto ni ABI. Conserva CRLF/LF.
No hay modo in-place: destino nuevo y disjunto; --inventory verifica el conjunto y
SHA-256 antes de producir salida y vuelve a verificar cada entrada al procesarla.
El pase existente rewrite_acquire_release.py y sus valores por defecto siguen intactos.

## Resultados finales

- 7 pruebas unitarias nuevas + compatibilidad acquire/release existente: 8/8 PASS.
  Positivos GPR/vector/RMW con ambos signos, reassignment y bypass CFG, frame puro
  y prólogo condicional probado intactos, restauración, idempotencia, barreras previas,
  registros x0-x30/q0-q31 vivos sin clobber, CRLF/EOF y rechazo de hashes alterados.
- Selección exacta frente a baseline independiente corregido: 8.486 sitios.
  Verificador separado demuestra que TODAS las líneas originales se conservan y
  solo se añaden DMB sin registros; 74.732 funciones quedan idénticas, 588 cambian.
- 219 objetos ensamblados con devkitA64 O2; 247 copiados y comparados byte a byte.
  ISA del archivo de 219 miembros: PASS, 0 MRS TPIDR_EL0, 0 instrucciones prohibidas.
- Reauditoría independiente completa de las 466 fuentes: **0 accesos base-RBP sin
  orden bajo ambos criterios**, ahora incluyendo desplazamientos negativos.
- +33.944 B en .text (8.486 instrucciones), comprobados en objetos. Transformación
  40.52 s; fase compilación/copia 14.80 s. Coste host, no tiempo guest ni FPS.
- Los 466 objetos originales de out/ y el switch-corpus.rsp original vuelven a
  coincidir por SHA-256; también permanecen intactas las copias ext4 originales.

## Reproducción aislada

```
cd /home/icasula/e1-console-crash
python3 -m unittest tests.test_rewrite_rbp_tso tests.test_rewrite_acquire_release -v
python3 tools/rewrite_rbp_tso.py /home/icasula/e1-b1-real-corpus-20261124/sources /home/icasula/b1-NEW/sources --inventory /home/icasula/e1-b1-real-corpus-20261124/inventory-paths.json
python3 docs/reports/b1-tso-rbp-fix-20261124/verify_corpus.py /home/icasula/e1-b1-real-corpus-20261124 /home/icasula/b1-NEW
python3 tests/b1_mp_switch/build.py /home/icasula/b1-mp-NEW
```

La receta genera candidate-corpus.rsp solo en el banco ext4, no instala ni enlaza
ese corpus. Banco final: /home/icasula/e1-b1-fix-negative-20261124. Las copias previas
sin signo menos en /home/icasula/e1-b1-fix-20261124 son experimentos incompletos y NO
son el producto B1. Binarios grandes se conservan en ext4; hashes, selecciones,
comandos, resultados y resúmenes de auditoría acompañan este informe.

## Litmus y equivalente Go

Componente tests/b1_mp_switch/ listo para agrupar con B2/B3: API b1_mp_run,
selección/verificación SVC de dos cores distintos, contadores/primer fallo y cierre
sin liberar argumentos vivos. start gate cede al controlador; workers MP sin I/O.
Tres modos: STR/LDR débil, STLR/LDAPR corregido y DMB exacto del pase. RBP apunta a
flag y data=[RBP-128], cubriendo también la forma que faltaba. Protocolo secuenciado
con ack evita falsos fallos por reinicio o mezcla de iteraciones. Preserva x25/x28.
Compilación O2 -Wall -Wextra -Werror, enlace relocatable sin símbolos b1_ pendientes,
verificación de instrucciones por modo y del par callee-saved: PASS. Archivo de tres
miembros (C, assembly, readtp.o instalado): ISA PASS, 0 MRS TPIDR_EL0.
Banco final: /home/icasula/e1-b1-mp-switch-20261124-delivery.

NO ejecutado en hardware ni QEMU. El runner futuro debe exigir cores correctos,
>=10^9 iteraciones completadas y cero fallos en ambos modos corregidos. Control débil
sin testigos es inconcluso, no prueba TSO. Ver tests/b1_mp_switch/README.md para el
contrato de timeout, errores y resultados. No se ha construido NRO oficial ni probe NRO.
GO_EQUIVALENT.md documenta el diff y contratos equivalentes en el emisor Go sin
modificar repos externos. Pendiente revisión independiente y litmus hardware para
aceptar/promover B1; esta entrega cierra implementación y verificación estática.

## Delta posterior de revisión #425

Ver ../b1-review425-20261124/README.md. Los recuentos anteriores son históricos;
la nueva política de entradas locales es más conservadora. Dictamen íntegro
#425 recuperado en ../b1-review425-20261124/review425-original.md; aceptación pendiente
de revisión independiente del alcance. No inferir aceptación por el litmus.

## Alcance ampliado por decisión #602

La exclusión histórica de RBP como índice queda superada por
[el delta experimental de índices](../b1-index-20261124/README.md).
Los resultados anteriores permanecen como evidencia histórica; no representan
cobertura general ni aceptación de la transformación del corpus.
