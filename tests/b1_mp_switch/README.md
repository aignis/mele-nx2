# B1 MP para Switch 2: componente aislado

`python3 tests/b1_mp_switch/build.py /home/icasula/b1-mp-NEW` compila devkitA64 O2,
soft TLS, sin outline atomics, con -Wall -Wextra -Werror. Produce `b1-mp-switch.a`,
objetos, hashes, desensamblado e ISA. No genera NRO, no enlaza libnx dentro del
archivo y no toca el juego. El consumidor agrupa este componente con B2/B3 y
enlaza contra libounce/libnx; `b1_mp.h` es la interfaz pública. La compilación de
esta entrega pasa ISA: 0 MRS TPIDR_EL0, 0 instrucciones prohibidas. No ejecutado
en Switch ni QEMU: cero resultados hardware se atribuyen a este componente.

Ejemplo para el futuro runner (libnx inicializado, fuera de callbacks/UI):

```c
B1MPConfig c = {.iterations=1000000000ULL, .timeout_ns=600000000000ULL,
               .mode=B1_MP_WEAK, .writer_core=-1, .reader_core=-1};
B1MPResult r;
int status = b1_mp_run(&c, &r); /* conservar TODOS los campos de r en el log */
/* Repetir con RELEASE_ACQUIRE y FENCED en estado nuevo. */
```

`b1_mp_run` consulta InfoType_CoreMask; exige dos cores distintos permitidos,
crea dos workers, fija máscara de un bit con SVC y la vuelve a consultar ANTES
de arrancar. Cada worker registra CPU al principio/final y comprueba CPU cada
4.096 checks. Fallo SVC, máscara errónea, migración o solo un core disponible
produce error explícito, nunca PASS. Los cores negativos eligen automáticamente
los dos primeros disponibles. Workers no hacen I/O ni callbacks del juego.

Modos assembly (x25/RBP apunta a flag, data=[RBP-128], flag=[RBP], x28/base guest vale cero):

| Modo | Publicación | Observación |
| --- | --- | --- |
| WEAK, control que permite el fallo | STR data; STR flag | LDR flag; LDR data |
| RELEASE_ACQUIRE | STR data; STLR flag | LDAPR flag; LDR data |
| FENCED, forma exacta del posprocesador | DMB ISH; STR data; DMB ISH; STR flag | LDR flag; DMB ISHLD; LDR data; DMB ISHLD |

Data, flag y ack están separados 128 bytes. Writer espera ack==seq-1 mediante
LDAR, publica data=seq/flag=seq y reader espera flag==seq, comprueba data==seq y
responde ack=seq mediante STLR. Writer no puede pisar data de esa iteración hasta
el ack. No se resetea flag entre iteraciones: el número de secuencia evita marcas
viejas y falsos fallos por mezcla entre iteraciones. La sincronización ack ordena
iteraciones distintas, pero no añade orden entre data/flag de la misma prueba.
Assembly devuelve flag/data en x0/x1, preserva x25/x28 y SP/AAPCS. Solo usa x7/x16
como scratch caller-saved; no usa TLS hardware ni guest_context.

Criterio hardware: los dos casos corregidos deben completar al menos 10^9
iteraciones, bad==0, cores/máscaras correctos y status==OK. En WEAK, bad>0 confirma
sensibilidad al fallo permitido; bad==0 es un control sin testigo, no prueba TSO.
Timeout, error de afinidad o corrida incompleta jamás cuentan como cumplimiento
de 10^9 iteraciones. Se registran contadores y primer fallo para depuración.

Límite: 600 s máximo por corrida, comprobado cada 4.096 checks tanto en avance
como al esperar flag/ack/start; una pausa del SO puede retrasar su observación.
El start gate duerme brevemente para no bloquear al controlador si comparte core
con un worker bajo Horizon. La fase MP solo depende de los dos cores distintos.
No hay cancelación asíncrona ni handlers; al expirar se publica stop y se unen
los workers antes de liberar memoria. Ante error del kernel al unir/cerrar, se
retiene el estado heap completo (Thread y argumentos incluidos), evitando UAF;
el caller recibe error y debe terminar esa sesión de pruebas. El timeout no
pretende limitar una SVC de join que esté averiada ni una suspensión del proceso.
