# B1: delta de corrección de revisión #425

Base: [b6a66407](https://github.com/aignis/mele-nx2/commit/b6a66407e22ddf6f49fabdcfba536b7009a6c2c4).
Rama e1/b1-tso-rbp-fix, árbol WSL existente. Pase opt-in; sin integración ni NRO.

## Alcance de la respuesta

El Investigador ha facilitado el [dictamen íntegro #425](review425-original.md)
desde su historial. El delta propuesto es
[790422fb](https://github.com/aignis/mele-nx2/commit/790422fbf266d7d2b67b12ceaad118f7800c4bdf).
El contraste del Investigador confirma que aporta correcciones y pruebas para los
tres bloqueantes; la aceptación de B1 sigue pendiente de revisar independientemente
el alcance del analizador. No falta ya el texto del dictamen y no se repiten pruebas.

La respuesta individual y sus límites son:

1. Entradas indirectas al CFG: cada etiqueta local `L_fn_*_loc_*` es una entrada
   adicional con RBP no demostrado. No se hereda el frame del bloque vecino por
   disposición en el fichero. Solo queda excluido un acceso con frame probado en
   todos los caminos, después de MOV RBP,RSP y sin otra reasignación. La política
   sobreaproxima incluso etiquetas alcanzables directamente: prioriza corrección,
   no minimiza barreras. La prueba negativa evita el caso engañoso en el que una
   escritura explícita de RBP ya forzaba el parche por otra razón.
2. Destinos numéricos: los desplazamientos ARM relativos fijos se resuelven a
   etiquetas antes de insertar DMB, dentro de tramos de instrucciones de 4 bytes.
   Directivas delimitan el tramo; destino no resoluble o desalineado produce error.
   Las referencias locales `1f`/`7b` se mantienen. El verificador del corpus decodifica
   B/BL, B.cond, CBZ/CBNZ y TBZ/TBNZ en los objetos y contrasta destino con la posición
   ensamblada de la misma etiqueta original, incluidas etiquetas numéricas repetidas.
   Comprueba además instrucciones originales, operandos no relativos y relocaciones.
   Conservar líneas, por sí solo, no es evidencia de conservación de destinos.
3. Formas no soportadas: la gramática valida base RBP/EBP, desplazamiento y registro
   índice con escala. Una dirección o instrucción de memoria no soportada produce
   ValueError incluso si el frame habría quedado exento. Se añaden las formas reales
   indexadas y LD1R de VBROADCASTSS, y las cargas con extensión de signo. El patrón ARM
   incluye bases ya materializadas en x16; no se limita a `[x28,xN]`. RBP usado solo
   como índice de otra base permanece fuera del alcance B1.

Pendiente de revisión independiente: cobertura de todos los destinos publicados;
tablas y expresiones fuera de las ramas reconocidas; inventario completo de formas
reales de memoria y writeback. Los resultados siguientes no sustituyen esa revisión.
El litmus hardware posterior (#595–598) tampoco valida la transformación del corpus.

## Evidencia y coste

Banco final ext4: `/home/icasula/e1-b1-review425-final3-20261124`.
Corpus de entrada sellado: `/home/icasula/e1-b1-real-corpus-20261124`.
581.203 DMB en 460 objetos; 6 objetos intactos. El incremento atribuible a DMB es
2.324.812 bytes de .text. Es una ampliación importante frente a las 8.486 barreras
anteriores; no se ha medido coste guest ni se propone integrar esta selección.
El informe histórico anterior conserva sus resultados, que no son los del delta.

La prueba QEMU extrae el store real de code_194.s / _fn_0xa39720 / guest 0xa3973e.
Casos CBZ .+8, CBZ 8 y TBZ .+8, tomados/no tomados: PASS. Control negativo con el
reescritor b6a66407: error de destino observado (rc=1 esperado); corregido rc=0.
Tres objetos devkitA64 O2 del caso numérico: ISA PASS. No es una prueba de orden
ARM débil y no sustituye al litmus hardware ni al análisis del corpus.

Reauditoría: 0 accesos base-RBP sin orden. Quedan 199 accesos sin orden con RBP
como índice de otra base, explícitamente fuera de B1. No se afirma cero global.

Código máquina: PASS, 466 objetos; 40,577,792 instrucciones originales de los
460 objetos modificados y 3.778.643 destinos locales comprobados, junto con todas
las relocaciones de .text. Los seis objetos restantes se comparan byte a byte.
ISA del archivo de 460 miembros: PASS; 0 MRS TPIDR_EL0 y 0 prohibidas.
Resultados completos del corpus, ISA y reauditoría: ver ficheros JSON/log de esta
carpeta. Los ficheros grandes y objetos quedan en ext4.
La reauditoría deriva del auditor histórico separado, con las entradas adicionales,
las formas de memoria ampliadas y cálculo de número de línea sin coste cuadrático.
No importa el reescritor de producción. Comparte la política conservadora definida
arriba: no se presenta como una nueva revisión independiente por otro agente.

## Reproducción

```
python3 -m unittest tests.test_rewrite_rbp_tso tests.test_rewrite_acquire_release -v
python3 tools/rewrite_rbp_tso.py /home/icasula/e1-b1-real-corpus-20261124/sources /home/icasula/b1-NEW/sources --inventory /home/icasula/e1-b1-real-corpus-20261124/inventory-paths.json
python3 tests/b1_review425.py /home/icasula/b1-NEW
python3 docs/reports/b1-review425-20261124/independent_review425.py /home/icasula/b1-NEW/sources /home/icasula/b1-NEW/reaudit.json --cfg
python3 tests/b1_numeric_qemu.py /home/icasula/b1-numeric-NEW
```

El verificador puede reutilizar objetos existentes del mismo banco: no los acepta
por su mera presencia, sino que compara todo el ensamblado real con el origen y el
resultado fuente actual. Para reproducir la compilación completa usar banco nuevo.
No modifica el corpus original ni switch-corpus.rsp. No escribe en Windows.

## Alcance ampliado por decisión #602

La exclusión histórica de RBP como índice queda superada por
[el delta experimental de índices](../b1-index-20261124/README.md).
Los resultados anteriores permanecen como evidencia histórica; no representan
cobertura general ni aceptación de la transformación del corpus.
