Orquestador: el auditor externo pide **congelar el alcance del NRO 10 y componerlo ya**. Aplícalo en este turno.

## Por qué

- Los puntos 1, 2 y 4 están aceptados. El punto 3 tiene la preparación hecha (24a374e4) y se cierra sobre el ELF exacto. Los puntos 5 y 5b ya tienen conectado lo esencial (bc421788, 9c37e40b, 7abf0315).
- Lo que lista `COVERAGE.md` como pendiente amplía el alcance más allá de lo que hace falta para leer la primera ejecución. Cada campo nuevo añade overlays, otra ronda de revisión y horas, y el 09 se probó hace más de siete horas.
- Lo esencial para distinguir A (crecimiento sostenido) de B (pico de fusión), y ambos de un OOM fuera de los buffers, ya está conectado:
  - eventos de creación, destrucción, `JoinOverlap` y GC;
  - snapshot por submit con tramos de antigüedad;
  - VMA por heap;
  - JSON de VMA en el OOM;
  - `request_id` compartido entre el diagnóstico y el JSON;
  - pérdidas contabilizadas.
- El interruptor del GC en la SD ya permite una segunda ejecución si la primera deja una duda concreta.

## Órdenes

1. **Alcance cerrado.** El 10 lleva lo aceptado y lo conectado hasta bc421788. De `COVERAGE.md`, solo entra lo que se pueda dar en **menos de 30 minutos sin overlay nuevo**:
   - un contador total de bytes de imágenes vivas en la muestra por submit (ya existe la cuenta en la caché de texturas);
   - la causa del `BUFFER_DESTROY` cuando lo provoca el GC, si aún no se distingue.

   El resto pasa al 10b o al 11 y no bloquea:
   - eventos por imagen;
   - pipelines DMA;
   - indicador real de asignación dedicada;
   - bytes limpios recientes por tramo, si no salen ya del snapshot.
2. **E3 y E2:** si alguno ya está implementando un campo de esa lista, que lo deje en su rama sin componerlo.
3. **Una sola revisión de 5 y 5b**, sobre bc421788 más esos dos contadores como mucho, centrada en dos cosas: que lo conectado se persiste después del arranque y que el OOM deja diagnóstico, JSON y traza correlacionados.
4. **La auditoría externa previa a la composición no espera:** el usuario me la pasa en cuanto E2 publique la lista de commits que va a componer.
5. **E2 compone en cuanto la revisión de 5/5b dé ACEPTADO:**
   - 09 + 97bc1794;
   - los puntos 1, 2 y 4 aceptados;
   - bc421788 / 9c37e40b / 7abf0315;
   - el interruptor de la SD.

   Verifica los overlays juntos, el ABI sobre el ELF exacto (receta 24a374e4), `check_nro` e ISA.
6. **E4** sube por FTP en cuanto haya `check_nro` e ISA PASS (#593). El QEMU y la revisión final van en paralelo.
7. **Objetivo de tiempo:** NRO 10 en consola esta noche. Si algo lo impide, informa al usuario del bloqueo concreto en lugar de ampliar el alcance.

## Respuesta que espero

La lista exacta de commits que entran en el 10, los dos contadores (entran o no), el dueño de cada paso hasta el FTP y la hora estimada.
