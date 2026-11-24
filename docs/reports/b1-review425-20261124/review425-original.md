# Dictamen original #425 sobre b6a66407

Texto íntegro facilitado por el Investigador el 24-nov-2026 desde su historial,
tras no localizar una copia en las trazas del proyecto. Se conserva como dictamen
histórico sobre b6a66407, no como valoración del delta 790422fb.

> Conclusión: BLOQUEADO `b6a66407` a nivel de componente hasta cerrar la prueba de entradas indirectas al CFG y verificar que la reescritura no altera destinos codificados como desplazamientos fijos.
>
> - `tools/rewrite_rbp_tso.py:49–75` solo propaga estados desde la primera instrucción y por destinos locales encontrados en ramas emitidas. Un salto indirecto no reconocido no añade aristas: si su destino interior también es alcanzable por un camino con frame establecido, ese destino puede quedar con estado `{True}` y excluirse, aunque el salto indirecto llegue con otro RBP. El auditor «independiente» usa el mismo modelo de aristas, por lo que sus ceros no descartan ese caso. Tratar destinos indirectos posibles como entradas desconocidas, o demostrar con el dispatcher y las tablas del corpus que no pueden entrar a esos bloques; añadir una regresión con bypass indirecto y reauditar.
> - El verificador comprueba que solo se insertaron líneas DMB y que los objetos ensamblan, pero eso no prueba por sí solo la conservación semántica de ramas, tablas o expresiones con desplazamientos fijos al cambiar tamaños. Auditar esos usos sobre las 219 fuentes modificadas y contrastar sus destinos enlazados; las referencias simbólicas que resuelve el ensamblador sí pueden recalcularse.
> - Para los accesos reconocidos, el pase inserta `dmb ishld` tras cargas y `dmb ish` antes de escrituras, sin alterar registros ni NZCV. Su patrón exige `[x28, xN…]`; no demuestra cobertura general de otras formas o writeback. Hay que inventariar las formas reales y rechazar explícitamente una forma RBP no soportada, en vez de omitirla silenciosamente.
>
> La evidencia registra 8.486 inserciones en 588 funciones y 219 bloques, 8/8 pruebas, 247 objetos copiados idénticos, 466 originales y el `.rsp` conservados, y auditoría ISA limpia de los 219 recompilados. Los ceros de reauditoría están limitados al mismo criterio de reconocimiento y CFG indicado arriba. El litmus MP existe y sus objetos se auditaron, pero no se ha ejecutado en Switch 2; sigue siendo una puerta adicional tras corregir los bloqueantes.

## Contraste posterior facilitado por el Investigador

790422fb aporta correcciones y pruebas para los tres bloqueantes. Falta revisar
independientemente el alcance del nuevo analizador antes de aceptar B1:

- Entradas: confirmar que las etiquetas locales sembradas como desconocidas cubren
  todos los destinos publicados por el dispatcher y las tablas del corpus.
- Destinos: confirmar la cobertura de tablas y expresiones fuera de las ramas
  reconocidas por el analizador y el verificador. La comprobación de 3.778.643
  destinos locales no demuestra por sí sola esa cobertura adicional.
- Memoria: confirmar el inventario de formas reales y el rechazo de las no
  soportadas, incluido writeback. El cero del auditor comparte la política
  conservadora y no equivale a revisión independiente del modelo.

Las 581.203 DMB son un cambio funcional; coste guest sin medir. El litmus real
posterior tuvo cero testigos corregidos en ventanas SMOKE, pero no valida la
transformación del corpus. Las decisiones #595–598 conservan su evidencia hardware.
No se repiten pruebas ni se promueve B1 a aceptado con esta actualización documental.
