# Mejoras de CPU tomadas de fnvOunce (29-11-2026)

Orquestador: el usuario pide implementar todas las mejoras aplicables de [fnvOunce](https://github.com/Bugel/fnvOunce). Es un port de Fallout: New Vegas a la Switch 2 por traducción estática a ARM64, el mismo enfoque que el nuestro. El auditor externo lo ha contrastado con nuestro árbol actual. No ha modificado ningún árbol del equipo.

## Reglas para todas las tareas

- **Una mejora por candidata, sobre la misma base.** Cada una se mide con el protocolo congelado `8588962f`: puerta funcional 30→150, umbral G = máx(15 %, 3 × ruido A/A) y validación final en la Switch.
- **Orden de entrada.** Las mejoras entran detrás de la candidata `LiftCond`, que ya está en marcha. Dentro de este documento van ordenadas por coste y beneficio.
- **Ahorro del banco.** El que solo afecta al observador o al capturador no cuenta como mejora del juego.
- **Licencia y fuentes.** fnvOunce es GPL-3.0: tomamos las ideas, no copiamos código. El repositorio está incompleto (faltan el renderer, la capa de plataforma, el profiler y `native_math.cpp`), y las cifras de fnvOunce que se citan son de PC salvo que se indique otra cosa.

Las rutas del árbol actual que se citan son de `/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/project/`.

## 1. Despacho de saltos indirectos (prioridad alta, barato)

**Qué pasa ahora.** `tools/gen_dispatch_table.py` genera `recomp_lookup_guest`, que en cada salto indirecto hace dos cosas:
- **Una búsqueda binaria sobre 69.710 entradas.** Son unos 17 accesos dispersos en memoria.
- **Un `__atomic_add_fetch(&recomp_lookup_calls, 1, …)` sobre un contador global.** Todos los hilos escriben la misma línea de caché en cada llamada virtual de UE3, y eso provoca contención entre núcleos.

**Qué hizo fnvOunce.** Reescribió el dispatcher con tabla hash (137 → 159 fps, +16 %). Después añadió una caché por sitio de llamada con el último destino (+3 %).

**Tareas:**
1. **1a.** Quitar el contador global, o hacerlo por hilo y solo cuando `recomp_sample_enabled` está activo. Es lo más barato y no cambia el resultado del despacho.
2. **1b.** Generar una tabla hash o de acceso directo, guest RIP → función, en lugar de la búsqueda binaria. Hecho: las regresiones del despacho pasan y la tabla devuelve lo mismo que la búsqueda binaria para todas las entradas del corpus.
3. **1c, después de 1a y 1b.** Caché por sitio de llamada en `dispatch_guest.S`, con el último destino guardado en una palabra atómica por sitio.

## 2. HLE resuelto por nombre en cada llamada (prioridad alta)

**Qué pasa ahora.**
- `host_shim_hit_inner` (`runtime/switch/source/lift_dispatch.c`) ya cachea por sitio las banderas que dependen del nombre (el cambio "perf1").
- Después, `hle_dispatch_frame` (`runtime/bare/libc_shims.c`) vuelve a comparar cadenas en cada llamada:
  1. `service_can_block`: unos 22 `str_eq`.
  2. `service_lock`: decenas de `str_eq` y `str_pref`.
  3. `hle_dispatch_body`: el fichero tiene 301 `str_eq(name, …)`, y solo los 5 imports más calientes tienen atajo por puntero.
- Todo lo no clasificado cae en `misc_service_lock`, un lock global que serializa entre hilos.

**Qué hizo fnvOunce.**
- Resuelve cada import a su función una sola vez, al arrancar.
- Genera en línea las importaciones triviales. Por ejemplo, `InterlockedIncrement` pasa a ser un atómico y `TlsGetValue` una lectura de campo, sin cruzar a la capa de plataforma.

**Tareas:**
1. **Investigador (solo lectura), primero.** Trazar el recorrido completo de una llamada HLE en la build de Switch y en el banco de la Thor. Medir con el perfil T975 cuánto pesan `str_eq`, `str_pref`, `service_lock` y `hle_dispatch_body`. Listar qué imports caen en `misc_service_lock` y cuáles podrían salir de él sin romper la exclusión.
2. **2a.** Resolver una vez por import, en la primera llamada o al cargar, una tupla {manejador, lock, puede bloquear}. Despachar después por índice (`switch` o tabla de punteros), sin comparar cadenas. Hecho: las regresiones de HLE y las de T981 (`d8d0201a`) pasan, y el recuento de cruces por import es idéntico al del control.
3. **2b.** Generar en el lifter, en línea, las importaciones triviales que sean puras o atómicas: lectura de TLS o TID, contadores atómicos y similares. La lista sale del punto 1.
4. **2c, solo con evidencia del punto 1.** Sacar de `misc_service_lock` los imports que no lo necesiten.

## 3. Profiler en la propia Switch 2 (prioridad media, habilita el resto)

**Qué hizo fnvOunce.** `fnv_prof.nro` mantiene una "shadow call stack": el código generado anota qué función está ejecutando. Un hilo la muestrea a 1 kHz, y `tools/prof_report.py` genera el informe por función, por subsistema y con tiempos inclusivos ([su perfil en consola](https://github.com/Bugel/fnvOunce/blob/main/docs/PROFILE_MAIN_THREAD.md)). No necesita permisos de depuración del sistema.

**Para nosotros.** Hoy solo perfilamos en la Thor, que tiene otra CPU y otro kernel. Esto da el perfil en la máquina real.

**Tarea.**
- Construir una variante de perfil separada de la de producción. Cada función traducida guarda su dirección guest en una variable por hilo al entrar y la restaura al salir. Un hilo de muestreo la lee a 1 kHz y escribe el resultado en la SD; el informe se genera offline.
- Hecho: un informe del hilo principal en consola con más de 30 s de juego, y el sobrecoste medido frente a la build sin perfil.
- La prueba en consola va agrupada con la siguiente petición física.

## 4. Orden de memoria sin `DMB` en accesos normales (experimento, solo en la Thor)

**Qué hizo fnvOunce.** No pone barreras en las cargas y escrituras normales, y solo usa atómicos `SEQ_CST` en las funciones `Interlocked*`. Aun así es jugable con hilos de trabajo.

**Para nosotros.** Es evidencia a favor de la línea de reducción de `DMB` (T837 y B1), no una prueba de que sea correcto para Mass Effect.

**Tarea.**
- Variante con `DMB` solo alrededor de las operaciones atómicas o con prefijo `lock`, medida en el banco de la Thor con el protocolo y con pruebas de estrés de varios hilos.
- No entra en ningún NRO de consola hasta que pase la puerta funcional y las pruebas de estrés.
- Coordinarla con lo que ya existe de T837 y B1 para no duplicar trabajo.

## 5. Sustituciones nativas con verificación en ejecución (cuando haya perfil)

**Qué hizo fnvOunce.** Escribe a mano versiones de las funciones más calientes y conserva la original traducida. Con `FNV_NATIVE_CHECK=1`, compara las dos en ejecución sobre datos reales: en su caso, de 33 a 134 millones de llamadas por función sin diferencias.

**Tarea.** Aplicar esta metodología a las funciones que destaquen en el perfil de consola del punto 3, empezando por las que ya tienen atajo (como `_Towctrans`) para darles un modo de verificación. Cada sustitución es una candidata aparte.

## 6. LTO en el runtime C y en `video_core` (barato)

**Qué hizo fnvOunce.** Con LTO de GCC ganó un +6 %, pero ellos traducen a C++. Nuestro código traducido es ensamblador, así que aquí solo afectaría al runtime en C, al HLE y a `libshadps4_videocore_sw2.a`.

**Tarea.**
- Compilar con `-flto` el runtime y la biblioteca gráfica, sin cambiar nada más, y medir.
- Hecho: el enlace queda limpio, `check_nro` pasa y la medición sigue el protocolo.

## 7. Audio: decodificar fuera del lock del mezclador (comprobar primero)

**Qué hizo fnvOunce.** Saca la decodificación de música y vídeo del lock que esperan las llamadas de buffer del juego.

**Tarea.**
- **Investigador (solo lectura).** Comprobar si nuestro Bink o nuestra mezcla de audio decodifican mientras sostienen un lock que también espera el hilo del juego.
- Si es así, abrir una candidata para sacar la decodificación del lock.

## Lo que no se aplica

- D3D9, DirectSound, Win32, x87, la versión de navegador y lo específico de 32 bits.
- La caché de ficheros inexistentes en la SD (cada consulta fallida les costaba 20–60 ms en consola). Probablemente ya la cubre el índice de `runtime/vfs/me1_vfs.c`; solo hay que confirmarlo si aparece en el perfil.
- La reutilización tal cual de sus análisis del lifter (`flags_scan.py`, `callee_saved.py`, `stack_slots.py`), porque dependen de traducir a C++. Sí sirven como ideas para pasadas de nuestro lifter, por ejemplo no materializar flags que nadie lee después de una llamada.

## Orden propuesto

1. Investigador, solo lectura: punto 2.1 y la comprobación del punto 7.
2. Detrás de `LiftCond`, una por candidata y medidas en la Thor: 1a, 1b, 2a, 6, 2b, 1c y 2c.
3. En paralelo, en otra rama: el profiler de consola del punto 3, que habilita el punto 5.
4. El experimento de `DMB` del punto 4, solo en la Thor, coordinado con T837 y B1.
5. Los NRO de consola componen solo las candidatas que hayan superado el umbral, agrupando las pruebas físicas.

## Fuentes

- [fnvOunce](https://github.com/Bugel/fnvOunce)
- [docs/RECOMP.md](https://github.com/Bugel/fnvOunce/blob/main/docs/RECOMP.md)
- [docs/PROFILE_MAIN_THREAD.md](https://github.com/Bugel/fnvOunce/blob/main/docs/PROFILE_MAIN_THREAD.md)
- [tools/recomp.py](https://github.com/Bugel/fnvOunce/blob/main/tools/recomp.py)
