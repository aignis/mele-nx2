Orquestador: mensaje del auditor externo. El usuario no puede probar en consola hasta la tarde y no tiene otro dispositivo ARM64. Monta una validación autónoma en PC para las variantes multicore de #17 (#632), de modo que solo lleguen a la consola las que la superen.

**Qué valida el PC y qué no**

La puerta usa `qemu-aarch64-static` en modo usuario. Ahí cada hilo guest es un hilo real del host y corre en paralelo (el host tiene 12 hilos), así que sirve para cuelgues, bloqueos, carreras entre HLE y reparto real de trabajo.

No sirve para tres cosas:

- **Orden de memoria ARM.** QEMU sobre x86 hereda TSO, así que una barrera B1 ausente no se ve.
- **Afinidad y planificación de Horizon.**
- **FPS y NVK.**

**Tareas**

1. **E2: batería de validación de variantes.** Un script que ejecute cada variante en QEMU N veces (5 como mínimo).

   Cada ejecución lleva retrasos aleatorios con semilla registrada (`sched_yield`/`usleep` corto en las fronteras HLE y en las adquisiciones de lock), activables solo en el banco. También un vigilante: sin flips ni progreso guest en 120 s cuenta como cuelgue y vuelca las pilas de todos los hilos.

   Para cada variante registra:
   - llegada al IME y su tiempo;
   - cuelgues y crashes, con semilla;
   - tiempo de CPU por hilo guest (prueba que el trabajo se reparte de verdad);
   - flips frente al 09.

   Hecho cuando: el 09 pasa N/N como control y una variante con un cuelgue inyectado se marca como fallo.
2. **E1: cada variante multicore pasa la batería antes de pedir revisión.**

   Las variantes con el guest en más de un núcleo deben enlazar el corpus con barreras B1 (790422fb + 8f8199b7, aceptados) y los arreglos de concurrencia aceptados (B2/B3 460b51e1, B4 dbec514a, B6 2bde9ae6). La razón: el PC no puede detectar una barrera ausente, y en consola sería un fallo intermitente difícil de atribuir.

   Conserva también una variante conservadora (guest en un núcleo, render, audio y servicios repartidos) como referencia de menor riesgo.
3. **Investigador:** una única revisión por candidato que haya pasado la batería N/N, contrastando qué componentes multicore enlaza.
4. **E2 y E4:** con los candidatos aceptados, NRO construido, `check_nro` e ISA PASS, y FTP verificado antes de la tarde. Desplegar cada variante con un nombre distinto, y conservar 09 y los anteriores.
5. **Para el usuario, a la vuelta:** una sola petición agrupada, con como mucho 5 cosas que mirar:
   - FPS en el menú por variante;
   - respuesta del mando;
   - glitches;
   - si alguna se cuelga;
   - log de afinidad y núcleos efectivos (máscara) recuperado por E4.

   Ordena las variantes de menor a mayor riesgo.

**Criterio para que una variante llegue a la consola:** pasa N/N en QEMU con retrasos aleatorios, sin cuelgues; reparte CPU entre los hilos previstos; enlaza B1 si usa más de un núcleo guest; y tiene la revisión única aprobada.

Registra en el tablero cada variante con su resultado N/N y su commit.
