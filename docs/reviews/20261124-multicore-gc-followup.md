# Seguimiento de la revisión multicore/GC — 24-11-2026 (tarde)

Continuación de `docs/reviews/20261124-multicore-gc-review.md`. Revisión de solo lectura: no se ha
compilado ni ejecutado nada. Única acción sobre el repositorio: `git fetch origin` (actualiza
referencias remotas; árbol de trabajo intacto).

## 0. Fuentes revisadas

- `.relevo/decisiones.md`, decisiones #559–#598.
- `docs/seguimiento-multicore-gc.md` en `origin/integration/me1` b2668157.
- Logs `out/console/run-20261124-09/` (`t8-upstream.log`, `t8-oom.log`, manifiesto).
- Commits 3c5da759 (G1/G2/G5, informe `docs/reports/20261124-gc-g1-g2-g5.md`) y f7ba01c
  (G3, informe `docs/reports/20261124-gc-g3-unique-buffer.md`, rama `origin/e3/t8b-gc-g3-g4`).
- Fuentes f952 en `/home/icasula/e3-t5-f952-20261123/upstream/src/`.

## 1. Valoración general

Avance bueno y rápido: casi todos los bloqueantes de la auditoría tienen componente implementado y
revisado. Tres puntos cambian lo que conviene hacer a continuación (§3), y el documento de
seguimiento tiene desfases y fallos de formato (§5).

## 2. Lo bien resuelto

- **G1/G2/G5 (3c5da759)** cubre lo señalado en R1: drenaje de callbacks normales y prioritarios
  antes de que el anillo de staging dé la vuelta (incluido un callback prioritario ya retirado de
  la cola pero aún en ejecución); marcado CPU-modified en el callback; invalidación tras completar
  la GPU; drenaje antes del teardown; callbacks que no encolan operaciones. Prueba sólida: patrón
  GPU dependiente de la dirección, 38.436.888 B comparados byte a byte, control negativo con el
  orden antiguo (rc=133).
- **G3 (f7ba01c, 16:13)** con VMA real: movimiento de los cinco campos, `reset()`, `Create` que
  devuelve `VkResult`, crecimiento de SlotVector >2048 con BDA igual a `vkGetBufferDeviceAddress`,
  0 errores de validación nuevos. El seguimiento aún no lo refleja.
- B2, B3, B4 y B6: revisiones serias con controles negativos y auditoría ISA.

## 3. Problemas que cambian la prioridad

### 3.1 NRO 09 no midió y no demuestra que 2C-0 no sirva

- La única línea PROFILE (`run-20261124-09/t8-upstream.log:660`, build b3caa71c…, run
  fb4cf700…) tiene `valid=0 frames=0` y todos los campos de afinidad a 0 (`guest_valid`,
  `cp_valid`, `pending_ops_valid`, `audio_valid`). No hay prueba de que la afinidad se aplicara ni
  tiempos por frame. "Sin mejora sostenida" (#588) no permite evaluar 2C-0.
- La parte de 09 en ese log termina a las 14:45:11.081 (pipeline `0x8c88d982b58a00d1`) sin assert;
  `t8-oom.log` tiene 0 B. La causa del crash de 09 es desconocida; "igual que 07/08" se refiere al
  punto del juego, no a la firma.
- El fichero mezcla las ejecuciones de 08 (líneas de 11:24) y de 09 (desde 14:39). NRO 10 debe
  truncar o rotar `t8-upstream.log` por ejecución (p. ej. sufijo `run_id`).

### 3.2 El camino crítico del crash es más corto

- 07/08/09 corren sin GC de buffers (seguimiento, #588). En f952, sin `VK_EXT_memory_budget`
  (`CanReportMemoryUsage()` falso), el GC de buffers dispara a 1 GB y el agresivo a 2 GB
  (`buffer_cache.cpp:47-51`, `buffer_cache.h:44-45`); el de texturas usa `trigger_gc_memory=0`
  (`texture_cache.cpp:39-43`), es decir, siempre corre.
- Un GC preventivo en `OnSubmit` con G1/G2/G5 podría bastar para un primer NRO 10 sin la
  recuperación OOM de G4. G4 no debería bloquear NRO 10.
- **Riesgo de G3 sin G4:** G3 elimina el `ASSERT_MSG` de `UniqueBuffer::Create` y el constructor
  de `Buffer` deja el objeto vacío ante fallo VMA. Integrado sin G4, el fallo empeora: un `VkBuffer`
  nulo, o el assert de BDA en `ChangeRegister<true>`, en lugar de un fail-stop con mensaje.
  Si G3 entra en NRO 10 sin G4, mantener una parada explícita en el punto de fallo
  (`t8_oom_report(...)` + abort), en el hook ya documentado en el informe de G3.
- NRO 10 debe registrar periódicamente `total_used_memory` de buffers y de texturas para saber qué
  caché crece antes del OOM.

### 3.3 Reparto del esfuerzo

B1–B4 y B6 son requisitos de 2C-1, y aún no hay dato de que la CPU guest sea el cuello de botella.
Recomendación: aparcar B1 (ya bloqueado por el Investigador) y W1 hasta tener FRAME en consola;
concentrar esfuerzo en NRO 10 (GC + telemetría).

## 4. Matices técnicos

- **G2 probado sobre memoria coherente.** El informe dice que el override fuerza la rama no
  coherente en una asignación coherente: verifica el orden de llamadas, no el comportamiento de
  NVK. La frase del seguimiento "18 invalidaciones `!is_coherent`" sugiere coherencia medida.
  Pendiente: registrar `download_buffer.is_coherent` en Switch 2.
- **Saltar páginas CPU-dirty según el tracker (por verificar).** En PC el tracker se alimenta de
  la protección de páginas; en Switch las escrituras CPU las detecta el hash del DirtyScanner al
  escanear. Una escritura posterior a la grabación del comando, aún no escaneada, no se vería en
  Switch y el callback la pisaría. La prueba pendiente de "CPU-write posterior" debe ejecutarse con
  el mecanismo de Switch (o escanear el rango en el callback antes de copiar).
- **Litmus B1 (a9ab8b53).** El control débil da 48 % de testigos (25.262.947 de 52.279.349).
  Con esa tasa, 0 testigos en 29.166.335 (STLR/LDAPR) y 7.931.903 (DMB) es evidencia fuerte de que
  el patrón funciona: cota superior del 95 % ≈ 3/n ≈ 1,0e-7 y 3,8e-7 por muestra. "Inconcluso" es
  demasiado estricto; el criterio de 10⁹ de la auditoría era desproporcionado para esta forma.
  Alcance: valida el patrón, no la reescritura del corpus (`tools/rewrite_rbp_tso.py`).
- **Litmus B2/B3 sin control positivo en hardware.** Falta la misma prueba con la caché antigua
  (`ldp`/`stp` sin seqlock) y con `put_label` antiguo (dos stores `u32`). Sin observar desgarro
  en el control, "0 errores" no demuestra sensibilidad.
- **Fase Horizon.** 991.473.664 iteraciones frente a 0, ambos en core 0, prioridad 44: coherente
  con que Horizon no reparte tiempo entre hilos de igual prioridad. En 1C y 2C-0, un bucle de espera
  sin cesión en el núcleo guest deja sin CPU al resto de hilos de ese núcleo; conviene mantener la
  instrumentación de spin-yield.
- **Sobrecoste de FRAME.** +15,43 % de mediana en microarnés host (9107388e). Medir ON/OFF en juego
  antes de fiarse de los tiempos.

### Propuesta compatible con #591 (sin 09b)

Un único NRO 10 con conmutadores leídos de un fichero de configuración en la SD: GC on/off,
afinidad 2C-0 on/off, nivel de telemetría. Permite A/B con el mismo binario y separar el efecto del
GC del de la afinidad.

## 5. Fallos del documento de seguimiento (`docs/seguimiento-multicore-gc.md`, b2668157)

1. **Desfase:** la fila G3 dice "sin asignar / corrección pendiente", pero f7ba01c ya implementa y
   prueba G3 en `origin/e3/t8b-gc-g3-g4`. "Orden recomendado" sigue proponiendo aplicar B5 y
   evaluar 2C-0, ya hecho en 09.
2. **Tabla resumen:** columna Estado vacía en 16 de 17 filas; la fila FRAME copia el texto de
   Multicore.
3. **Codificación:** "?" en lugar de →, ⁹, ñ y – ("dise?o", "Revisi?n", "10?"). "10?" es ambiguo:
   la tabla de fases usa `SMOKE_BELOW_1e8` y el texto habla de 10⁹.
4. **Historial roto:** líneas en blanco dentro de la tabla (líneas 116, 121, 126, 132, 134, 139 y
   143 del fichero); desde cada una, las filas se muestran como texto plano.
5. **Redacción de G2:** aclarar que la invalidación se forzó sobre memoria coherente (§4).
6. **Enlace a la auditoría:** remite a un fichero local no versionado. Versionar
   `docs/reviews/20261124-multicore-gc-review.md` (y este seguimiento) en `integration/me1`.

## 6. Siguientes pasos recomendados

1. NRO 10: G1/G2/G5 + GC preventivo en `OnSubmit`; G3 solo con fail-stop explícito o junto con G4.
2. Telemetría que funcione más allá del arranque: comprobar en consola `PROFILE valid=1`,
   `frames>0` y campos de afinidad `*_valid=1`; log por ejecución; `total_used_memory` de buffers
   y texturas; `download_buffer.is_coherent`.
3. Conmutadores en SD para A/B en el mismo binario (GC, afinidad, telemetría).
4. Controles positivos de hardware para B2/B3; reformular B1 con cota binomial.
5. Aparcar B1 y W1 hasta tener datos FRAME de consola; 2C-1 solo si FRAME muestra CPU guest
   dominante.
6. Corregir el documento de seguimiento según §5.
