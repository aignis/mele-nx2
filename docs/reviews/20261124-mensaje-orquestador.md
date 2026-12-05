Orquestador: el auditor externo te deja instrucciones para el NRO 10. Aplícalas en este turno.

**Plan.** Adopta `V:\masseffect\me1-sw2\docs\reviews\20261124-nro10-camino-critico.md` como plan del NRO 10. Contiene:

- la apuesta actual;
- los puntos 1–8 y 5b, con dueño y criterio de hecho;
- lo que queda fuera del camino crítico;
- diez reglas de funcionamiento.

Empieza cada resumen al usuario con la línea de la apuesta. Antes de cerrar cada turno, comprueba que ningún punto se ha quedado sin dueño.

**Órdenes, por prioridad:**

1. **Composición del 10.** Asígnasela a E2, que compuso 09. Incluye en ella:
   - los puntos 1–5 y la traza de 5b;
   - una comprobación de que los overlays de E1, E3 y E2 aplican juntos sobre `buffer.cpp`, `buffer_cache.cpp` y `backend.cpp`;
   - el interruptor en la SD para activar o desactivar el GC de buffers, salvo que el usuario diga lo contrario.

   E2 prioriza `drain()` (punto 4) sobre la telemetría (punto 5) y sobre la documentación.
2. **Traza de asignaciones (5b) a E3**, en su mismo overlay de `buffer_cache` y `texture_cache`. Que la monte a la vez que el GC limpio o justo después, escribiendo por el sink de 97bc1794 que expone E2.

   Debe registrar:
   - creación y destrucción de buffers e imágenes (id, dirección, tamaño, uso, si es dedicada);
   - el primer uso de cada buffer por tick;
   - cada `JoinOverlap`;
   - cada GC (víctimas, omitidas por motivo, bytes liberados);
   - el OOM;
   - las estadísticas de VMA y las asignaciones vivas cada N submits;
   - un contador de registros perdidos.

   La traza tiene que ir en el 10.
3. **Simulador de GC (5b)** al primer ejecutor que quede libre, sin bloquear el despliegue. Su criterio de cierre: con la política del 10, reproduce las decisiones de GC registradas en la traza. Si no las reproduce, no sirve.
4. **E1:** primero la parada ante fallo de creación (punto 2), después el cierre ABI (punto 3). Si el punto 2 se alarga, pasa el 3 a otro ejecutor en lugar de esperar.
5. **Investigador:** solo revisiones de los puntos 1–5b mientras alguno esté esperando. B1 y el resto del multicore quedan detrás.
6. **Seguimiento:** E2 lo actualiza en lotes cada 30–60 minutos o al cerrar un punto, no por cada mensaje. En el próximo lote versiona sin alterarlos este fichero y `20261124-nro10-camino-critico.md`, y enlázalos.
7. **Revisiones por hito:** un punto se revisa cuando su dueño lo da por completo con todas sus pruebas. Tras un bloqueo se revisa solo el delta que lo corrige.

**Respuesta que espero:** una tabla con los puntos 1–8 y 5b, el dueño de cada uno, el estado y la próxima entrega. Señala cualquier orden que no puedas cumplir y por qué.
