# Primer testigo de ambigüedad en los inputs del esquema v1

Continuación de [7907dcad](https://github.com/aignis/mele-nx2/commit/7907dcad9dd97136d3ab392bccaa1b5de97f22b3),
según la indicación del Orquestador: las víctimas registradas son solamente el
resultado esperado y no pueden alimentar la selección.

Esquema de referencia: [b073777a](https://github.com/aignis/mele-nx2/commit/b073777ada080e4c5dcaf95dca47cbad71a53d59).
La falta aislada aquí es LRU_UPDATE/TOUCH (id, lru_tick y orden), o un snapshot
previo equivalente. Las demás carencias siguen en
[NEEDED-FROM-E3.md](../gc-replay-v1-20261124/NEEDED-FROM-E3.md).

## Primera decisión ambigua

Fixture cruda v1 de ocho eventos: RUN_BEGIN; BUFFER_CREATE 11 y 12 en tick 1,
ambos de 65536 B; FIRST_USE 11 y 12 en tick 1; GC_DECISION en tick 200;
BUFFER_DESTROY; END. Se mantiene la codificación packed provisional de la primera
entrega; esto no asigna un nuevo binding al contenedor E2.

Primera decisión: evento 6 (seq=6), tick 200. El oráculo registrado dice víctima 11.
Se fijan iguales en ambos mundos la entrada al GC normal, límite de edad 160,
cuota 32, límite de recorrido 512 y limpieza de ambos buffers. El corte LRU es 40.
Solo varía un uso repetido en tick 190 que FIRST_USE ya no registra:

| Estado previo | lru_tick de 11 | lru_tick de 12 | Uso no registrado | Víctima calculada | Bytes |
|---|---|---|---|---|---|
| A | 1 | 190 | buffer 12 en tick 190 | 11 | 65536 |
| B | 190 | 1 | buffer 11 en tick 190 | 12 | 65536 |

Los eventos de entrada anteriores a GC_DECISION son idénticos. Se conserva un único
fichero completo, SHA256
`8075d85736f54e628920e6b2c1d0cef044fa6f69040e1ca12ae4a40af2a7bc51`.
La proyección de entrada (cabecera + cinco eventos previos) tiene SHA256
`0e24da8b6beb4e548bd83bc5a86d918764d52393276eb679f052648e3684ec02` en ambos mundos.
El resultado observado coincide con A y contradice B; usar ese resultado para
escoger A sería circular. La traza necesita el estado previo que distingue A de B.
No se afirma que ambos mundos coincidan con el resultado esperado registrado:
lo que coincide es toda la información de entrada disponible para predecirlo.

`scripts/gc_v1_ambiguity_witness.py` aplica exclusivamente la regla dirigida de edad
sobre snapshots dados y no recibe traza, oráculo ni bytes esperados como argumentos
de selección. No implementa ni certifica el selector de producción. En el control
adicional se cambian únicamente el GC_DECISION esperado y su BUFFER_DESTROY a id 12;
las predicciones A=11 y B=12 permanecen iguales. El lector contable valida ambos
ficheros. Esto separa de forma comprobable selección previa y cotejo posterior.

## Comprobación

```sh
python3 -m py_compile scripts/gc_v1_ambiguity_witness.py
python3 scripts/gc_v1_ambiguity_witness.py /home/icasula/e1-gc-replay-ambiguity-20261124
```

Ambos comandos EXIT=0. Las aserciones verifican distintas víctimas, mismos bytes,
misma proyección de entrada, validez contable de ambas fixtures y ausencia de
influencia del oráculo. Resultados, fixtures, stdout y hashes están versionados
junto al informe. PROGRESS.md actualizado; no se ejecuta ME1 ni se modifica runtime,
integration/me1 o NRO. Se espera el contrato de E3 para construir el selector real.
