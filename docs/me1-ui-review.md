# Revisión de ME1-UI en Switch 2

## Resumen actual

Las lecturas puntuales de consola están entre 2 y 5 FPS. Shepard sigue invisible y se han observado `bad_alloc`, backoff e imágenes rosa, lila o blanca; sus causas siguen abiertas. La película de `ME1-UI` usó el respaldo en las 380 muestras registradas. En PC el menú tardó aproximadamente 489–508 ms por imagen en series distintas; una ventana de consola incluyó unos 435 ms de trabajo sin desglose completo. El presupuesto para 60 FPS es 16,67 ms por imagen. En las series de UI, el hilo del job consumió medianas de 359–375 ms de CPU; no se dispone de un desglose completo por fase ni de una suma aditiva de esos tiempos con los de consola. Falta medir cada fase y la memoria por propietario antes de diseñar una cola asíncrona.

## Alcance

Corte del 22 de noviembre de 2026. El árbol ejecutado en consola es `9ca95d7`. La rama de revisión añade el registro de la transferencia de `99f3700`, el hallazgo de `b1cb338` y este informe. El NRO puesto en `/switch/ME1-UI.nro` tiene 133.316.664 bytes. La lectura completa por FTP dio SHA-256 `ed6acef93daf8c2b44087e16694f818d66c1d08dd020b60bc79df08bfae0aa26`. La validación estática confirmó NRO0, PIE/RELR, plataforma libounce 2 y cero coincidencias en el escaneo de instrucciones previsto. El entorno de compilación usó OunceVK y libounce `20261117.1-1`. La cadencia estable de 60 FPS sigue siendo el objetivo del proyecto.

El candidato conserva el worker persistente, el compute de película en flips descartados, el teclado nativo, el estado PM4 compacto, la copia de escena ordenada y el contador de rutas de película. Incluye caché y lotes de texturas. El parser único `db0b73f`, la caché de pipelines `532103f` y la sonda de huellas `4b2a8af` son experimentos independientes. El [historial de cambios y artefactos locales](../PROGRESS.md) conserva los nombres de los bancos. Las rutas `out/` que aparecen aquí identifican evidencia de la ejecución original. Las capturas, fotos, volcados, datos del juego, claves y binarios quedan fuera de esta publicación.

## Revisiones equivalentes en el árbol probado

Las ramas de banco se incorporaron con otros hashes; no son necesariamente ancestros literales del candidato.

| Banco | Integrado en `9ca95d7` | Cambio |
| --- | --- | --- |
| `39f3f6b` | `78ed05d` | Caché de texturas |
| `51f1eb8` | `53e1d7e` | Subidas por lotes |
| `6b7b70e` | `8d3cd6d` | Estado PM4 compacto |
| `497ab6a` | `c27e2ff` | Copia de escena en orden PM4 |
| `7d8ba2f` | `ef2c896` | Recorte seguro |
| `0714ea6` | `21728d8` | Presentación directa de película |
| `f5f88fa` | `0df86cd` | Conversión de planos en GPU |

## Rendimiento y memoria en PC

Tiempos en milisegundos salvo indicación. «Fotograma» significa trabajo de renderer en PC sin ventana. Los tiempos de presentación y de avance del guest en Switch se miden por separado. En los bancos A/B de UI se mantuvieron la captura, dispositivo y calentamiento, se alternó el orden y se leyó la imagen fuera del cronometraje. La memoria de cada banco corresponde al propietario que se indica.

| Base → candidato | Escena y plataforma | DIAG y método | Resultado |
| --- | --- | --- | --- |
| `23fa9f1` → `0714ea6` | Nave, `run-20261122-movie`, flips 001–008, PC | Replay sin ventana, series de ocho, 16 muestras calientes, verificación fuera del intervalo. Diagnóstico de replay activo para verificación. La política de escritura de SD solo aplica a consola. | Mediana 1.092,540 → 593,103 (−45,7 %). Los ocho hashes coinciden. En 001, forzar nearest dio `a53f4a51…` frente a `53ba084d…` con filtrado lineal en ese banco. |
| `0714ea6` → `f5f88fa` | Nave, `run-20261122-movie`, flips 001–008, PC | Replay sin ventana, ocho muestras calientes, verificación de imagen fuera del intervalo. | Mediana 575,453 → 39,115. Cadencia efectiva 1,726 → 24,133 FPS: fotogramas divididos por el tiempo total de las ocho muestras calientes, no la inversa de la mediana. Los ocho hashes coinciden. La medición del camino directo anterior procede de otra serie. |
| `2dc4ec1` → `0f0bef0` (incluye `00fc988`) | Flips Bink descartados, PC (run original no reconstruido) (run original no reconstruido) | `--job-seq` sobre un único renderer, medición `MOVIE_CS`. Nivel DIAG exacto no consignado. | Coste estable de 118–181 a 27–34 ms. El banco previo imputó 80–95 ms a traducir compute. En `54080bd`, descartar 003 conservó el 004 `75ed7482…`. El worker de `469605b` aún carece de un A/B aislado en Switch. |
| `d2a8198` → `1efdb60` | `run-20261121-menu2/flip_2268`, PC | DIAG OFF, cuatro calentamientos y 60 muestras alternadas por variante. PM4 mide `process_dcb`. Fotograma tras GPU y limpieza, sin volcado, hash ni readback. | PM4 mediana 23,419 → 8,603 y p95 37,800 → 10,775. Fotograma 608,652 → 575,468 y p95 643,805 → 597,781. Pico de listas 54.107.432 → 34.085.352 B. Orden e imágenes coincidentes. |
| `6ad1053` → `6b7b70e` | `run-20261121-menu2/flip_2268`, PC | Microbanco del parser, DIAG de firmware sin aplicación. Recuento de solicitudes al allocator de snapshots, sin metadatos del heap. Comparación de registros, orden y targets. | Pico de listas 34.085.352 → 677.072 B. Mayor reserva 213.088 → 4.160 B. 140 draws, 20 dispatches y 3.540 paquetes. Coinciden los píxeles de 1686 y 2268. |
| `1267e7e` → `497ab6a` → `7d8ba2f` | `run-20261121-menu2/flip_1686` y `run-20261121-menu2/flip_2268`, PC | DIAG de replay ON para la instrumentación de copia, replay RT en orden PM4, lectura de los targets y contabilidad de imágenes de la copia. | Recupera el fondo y la silueta. El recorte reduce el pico adicional de 16,875 a 8,438 MiB por job, con 0 MiB de retención entre flips. Mantiene los 12 targets y la imagen presentada de la copia completa. Coste de reservar y liberar en Switch pendiente. |
| `97aa4c7` → `532103f` | `run-20261121-menu2/flip_2268`, PC | Dispositivo caliente, segunda pasada con caché, control sin caché y banco sin ventana. DIAG no consignado en el resumen histórico. | 133 pipelines reutilizados y cero nuevas creaciones en segunda pasada, 133 draws y 12 hashes RGBA iguales. Mediana 684,7 → 670,1 ms. Ganancia en hardware pendiente. |
| `038e1e6` → `db0b73f` | `run-20261121-menu2/flip_2268` y `run-20261122-movie/flip_001`, PC | DIAG OFF, 32 muestras alternadas por build y escena. Ciclos del hilo y asignaciones PM4. | Un análisis por DCB frente a dos. Ciclos PM4 −30,0 % en menú y −32,4 % en nave. Pico de heap PM4 849.096 → 747.504 B y 214.988 → 112.092 B. Pila simultánea de estado y estadísticas 427.040 → 213.520 B. El job completo carece de mejora demostrada. Pared 489,53 → 496,21 en menú y 25,16 → 26,54 en nave. Es una serie independiente de la siguiente fila de caché: 32 pares frente a 24. |
| `038e1e6` → `39f3f6b` → `51f1eb8` | `run-20261121-menu2/flip_2268`, PC | DIAG OFF, 24 muestras calientes por variante en la misma serie. Cronómetro del hilo, bytes copiados, esperas y tamaños solicitados de memoria. | Pared 496,21 → 480,25 → 477,72. CPU 375,00 → 359,38 → 359,38. Subidas 43 → 41 → 41. Bytes 62.242.372 → 57.785.924 → 57.785.924. Esperas de transferencia 43 → 41 → 16 y detile 43 → 41 → 41. Pico de texturas, snapshots y staging 71.552.000 → 79.940.608 → 79.940.608 B. El intervalo de la mejora marginal de los lotes en pared cruza cero (−8,85 a +4,09 ms). |
| `038e1e6` → `39f3f6b` → `51f1eb8` | `run-20261121-menu2/flip_1686`, PC | Misma serie DIAG OFF del renglón anterior. | Pared 508,62 → 473,68 → 468,03. CPU 375,00 → 359,38 → 359,38. Subidas 28 → 25 → 25. Bytes 69.238.820 → 63.995.940 → 63.995.940. Esperas de transferencia 28 → 25 → 16 y detile 24 → 21 → 21. Pico 79.119.360 → 87.475.232 → 87.475.232 B. |
| `54080bd` → `9ca95d7` | `run-20261121-menu2/flip_1686` y `run-20261121-menu2/flip_2268`, PC | DIAG OFF en la comparación anterior al diagnóstico de película. Cuatro calentamientos y 24 pares por captura. Verificación visual repetida en el árbol final. | Título 527,26 → 500,81 (−5,0 %), p95 552,89 → 529,54. CPU 390,63 → 375,00. Nombre 508,01 → 496,70 (−2,2 %), p95 549,04 → 535,51. CPU 382,81 → 375,00; el intervalo del cambio en ciclos cruza cero. Las esperas de transferencia pasan de 28 y 43 a 16. El pico del dominio de texturas crece aproximadamente 8 MiB por captura. |

El presupuesto de caché es de 16 MiB entre imágenes Vulkan de texturas guest y copias fuente. Los lotes usan staging de 4 MiB o una reserva individual si la textura es mayor. Se verificó una sola subida para la textura estable `0x7682c400`, subida por cambio con el descriptor intacto, cuatro versiones visuales de `0x8470d000` y prioridad de los dos targets escritos por el draw 86 sobre su copia guest al leerlos el draw 87. Contabilizar las reservas de imágenes de la caché deja fuera los RT, la arena guest y los demás gastos del driver y del heap.

## Consola y estado visual

- `e05dea9` (`ME1.nro`), nave, misma versión alternando DIAG. Lectura puntual del overlay ~2,5 FPS en OFF y ~1,6 FPS en ON. El usuario no apreció diferencia en el selector. Run22, ventana de trazas, contó ~1,6 cambios de imagen/s en película y ~1,9 fotogramas recién dibujados/s en selector. Se midieron 17,3 ms de mediana desde fin del worker hasta el observador y 50,5 ms de ahí hasta la siguiente admisión en flips 730–770. Los tres presents ocupan parte de los últimos 13–15 ms. Quedaron por separar guest, entrega de flip y preparación del siguiente job. En esa ventana las trazas por draw produjeron 6.801.046 B. Aún falta medir su coste en la misma escena y política de escritura.
- `6ad1053` (`ME1-Perf`), observaciones de consola del run24. «Press Any Button» mostró logo y texto sobre negro, ~3,5 FPS. «Start New Career», ~5 FPS con cinemática de colores reconocibles. Conexión, ~2 FPS. Shepard quedó invisible. El juego recibió el nombre editado y apareció una UI rosa. Son lecturas puntuales, con condiciones de DIAG de cada pantalla sin confirmar.
- `038e1e6` (`ME1-GPU`), run25. Nave a 3,4 FPS en una lectura puntual con DIAG OFF y artefactos de color extensos. El total de la ruta de película fue GPU=0, respaldo=380. Después de confirmar el nombre, «Continue ✕» apareció con fondo lila y letras ausentes, 2,7 FPS en esa lectura. La ventana para esa imagen es 831–904, con último acquire correcto registrado en 904. El flip 905 ya falló antes de acquire. La reserva de 64 B para `draw_snapshot` falló en 906, con 207 entradas, tanto en principal como en respaldo. Backoff en 924.
- `9ca95d7` (`ME1-UI`), pantalla observada por el usuario en la última pasada. Shepard siguió invisible y, tras introducir el nombre y continuar, la pantalla quedó blanquecina y aparentemente bloqueada. El parcial ampliado leído por FTP a las 12:52:08 conserva el primer volcado (GPU=0, respaldo=122) y el posterior ampliado (GPU=0, respaldo=380, 380 motivos `ps_hash`). Ambos primeros rechazos figuran en flip 1. La sección IME registra aceptación nativa, Term correcto y `sink=ok` en 997. En 1039 acabaron bien acquire y worker. En 1040 el worker devolvió error antes de acquire. En 1059 se anotó el backoff en `replay.draw_shaders` con `std::bad_alloc` al compilar `VS[0]` en `0x56c26800`. El registro carece de marcas inequívocas de inicio/cierre. La imagen blanca, el motivo exacto del primer error en 1040 y la entrada tras el fallo siguen sin identificar.
- Salida de PC sobre capturas del guest de QEMU. En 1686 se lee «Press Any Button» sobre fondo planetario y el área del logo está blanca. En 1792 se leen «Start New Career», «Extras» y «Exit to Launcher» con fondo incompleto. En 2066 aparece la transición de conexión con franja azul y zona blanca. En 2268 se lee «Confirm your first name», John Shepard, con una silueta negra. El candidato retiene los 12 targets y el presentado de las referencias del título y nombre. La secuencia disponible termina antes de la confirmación posterior al IME. El criterio de hardware pendiente es ver el modelo correspondiente a John o Jane al resaltarlo, con iluminación.

## Hipótesis y pruebas que las separan

| Pregunta | Evidencia disponible y explicaciones descartadas | Evidencia que falta |
| --- | --- | --- |
| ¿Qué expulsa la película a CPU? | En `9ca95d7` el motivo `ps_hash` rechazó los 380 intentos registrados. En PC y en un NRO aislado con el traductor AArch64 original bajo `hosrun`, el GCN de `run-20261122-movie/flip_001` y el estado coinciden, pero el orden de declaraciones SPIR-V difiere y las firmas históricas son `13e74b3e…` y `2626188d…`. La emulación necesitó adaptar localmente `appletOE`; no prueba el módulo efectivamente generado en consola. | Identificar el shader por el SHA-256 estándar de sus 172 bytes GCN verificados, manteniendo las guardas de recursos, bindings y planos. Confirmar en hardware el digest, la ruta y los píxeles. El arreglo de desarrollo es independiente y no está incluido en el código del candidato publicado. |
| ¿Qué causó el primer fallo de render y qué se veía? | Run24, flip 926, pidió 213.016 B para el draw 68 con índice de capacidad 128. Falló el objeto, con espacio en el índice. En una ejecución anterior los fallos y la pérdida de imagen precedieron al IME y el guest siguió emitiendo flips y leyendo cruceta. El caso de 1059 es de traducción de VS, posterior a 1040. | Conservar fase y excepción del primer error con el flip exacto. Medir memoria viva y pico por dueño al terminar jobs (snapshots, traducción/cachés, imágenes y staging, heaps host y driver). Leer también el margen del proceso, que no mide el mayor bloque libre ni separa agotamiento de fragmentación. Correlacionar intentos, presentaciones, intervalos, muestras de mando y foto del mismo frame. |
| ¿Es el IME la causa del bloqueo o del color? | Se verificaron entrega del nombre y presentaciones posteriores al Term en run24 y en `ME1-UI`. Las incidencias anteriores a abrir el teclado descartan que todas las pérdidas de imagen dependan del applet. UI rosa, lila y blanca provienen de observaciones en ejecuciones con escenas o tiempos distintos. | Registrar aceptación/cancelación, foco y mando tras el fallo, junto al primer flip tras la segunda confirmación. Capturar en QEMU desde esa pulsación hasta la barra azul y «Continue ✕». Obtener los registros, los shaders y los targets del frame afectado antes de atribuirlo a un draw. |
| ¿Falta el modelo 3D o solo su iluminación? | En 2268 la copia de escena en orden PM4 entrega una silueta al draw 92 y el 99,94 % de los píxeles alterados en la mitad derecha se mantiene tras pintar la UI. La explicación de que la UI tape por completo la escena pierde apoyo en ese replay. Consola sigue sin mostrar el modelo. | Capturar el selector John/Jane efectivo en consola y el post-IME en QEMU. Comparar entradas y salidas de los dispatches de copia, color, profundidad, recursos y shaders de iluminación alrededor de los draws consumidores, con las capturas de cada ambiente. |
| ¿Dónde queda el tiempo de selector y nave? | Run22 mostró 132 pipelines para 132 draws del flip 751. Los 435 ms incluyen más fases. La comparación por draw y cachés de PC no acredita una ganancia equivalente en consola. El pico extra de texturas de la caché y la estabilidad en Switch siguen por medir. | A/B en Switch sobre la misma ventana y versión SDK, con DIAG OFF y contadores de imágenes nuevas. Medir CPU y pared del worker, marcas antes/después de primer acquire, número de pipelines creados, tráfico, esperas, tiempo entre SubmitFlip y siguiente admisión y residencia al terminar cada job. Comparar OunceVK `20261120` por separado manteniendo libounce, devkitA64 y escena. |

## Comparación del shader de nave y trabajo posterior

En `run-20261122-movie/flip_001`, un NRO de prueba enlazó el archivo AArch64 original del candidato y se ejecutó bajo `hosrun` con una adaptación local de `appletOE`. Los 172 bytes GCN, perfil, registros efectivos y user data coinciden con PC. Los dos SPIR-V tienen 1.611 palabras y difieren en 21: cambia el orden de 12 capacidades y de una declaración de tipo y otra constante. Ambos superan `spirv-val`; el resto del desensamblado coincide. La firma histórica del candidato es `13e74b3e…` en PC y `2626188d…` en el probe AArch64. Son resultados de emulación, no una captura del shader efectivo de consola.

El trabajo de desarrollo independiente identifica el shader por el SHA-256 estándar GCN `b2d220f547fa3aad9700d30ac1a8e012d63f2e9c02dae18b1539afd57aa9c554`. Mantiene las comprobaciones de recursos, bindings, planos y filtrado, y relee el código antes de aceptar una entrada cacheada. Un GCN alterado y bindings permutados toman el respaldo; en el primer rechazo se conserva el digest y sus 64 bits iniciales. En el replay de PC, ambos módulos con la nueva guarda y conversión GPU conservaron los ocho hashes de imagen de referencia. Al descartar el flip 003, se ejecutó su compute y los otros siete hashes coincidieron. QEMU comprobó que el primer digest y su detalle se conservan hasta el volcado con DIAG OFF. El objeto Switch compila; la validación en consola sigue pendiente. El código de esta rama de revisión sigue siendo el candidato probado `9ca95d7`; el cambio se prepara aparte para una futura entrega. La prueba de consola y la ruta realmente activada siguen pendientes.

## Identidad de capturas para reproducción

Las capturas no se distribuyen. Estos SHA-256 estándar permiten verificar la entrada local. Los flips 1686 y 2268 corresponden a `run-20261121-menu2`; los flips 001–008 de nave a `run-20261122-movie` cuando se indica ese run. Las observaciones de 1792 y 2066 y la serie antigua de flips Bink no tienen una identidad de archivo reconstruida aquí.

| Captura | Bytes | SHA-256 |
| --- | ---: | --- |
| `run-20261121-menu2/flip_1686.me1cap` | 1557078040 | `6062401fa89d769a09d56f332316de177ad32f2fe70891d933de286bc6636809` |
| `run-20261121-menu2/flip_2268.me1cap` | 1557093940 | `7b4606d16b69bd4a373c315dc0589c0376ab0d28aef786b84ad00432adb312db` |
| `run-20261122-movie/flip_001.me1cap` | 1079496668 | `72ae200eeb4966901f6dba6cc060b5ab3a58713150ba1918e644bbad0d041e90` |
| `run-20261122-movie/flip_002.me1cap` | 1079644172 | `116ffbba2e48423012db488e8ab7951f4366867e122e23d99c8ff3128effacff` |
| `run-20261122-movie/flip_003.me1cap` | 1084214572 | `794e415360ac8c499e019d3631f02b27b51ab95e8a321fb50613ddc079ea81f7` |
| `run-20261122-movie/flip_004.me1cap` | 1084229436 | `5985e9da1e4f039704885063fd670ec72a4cf45fe2c0a86b067addc58e65caf7` |
| `run-20261122-movie/flip_005.me1cap` | 1084214572 | `2dbce358817dfa89d8e9bf799952a47ad70bf1ccd09b5362533e769207ef114a` |
| `run-20261122-movie/flip_006.me1cap` | 1084229436 | `ab0ee72776b416e5dde837f10ccd204b19ad333c7f2beb7696a0e2baa3c17fed` |
| `run-20261122-movie/flip_007.me1cap` | 1084214572 | `5aa1bdc612e56012a2f3f8517c442b67ee94dea65019fc6d1445bb484cb31a39` |
| `run-20261122-movie/flip_008.me1cap` | 1084229436 | `783a1dbdec6408dec52a55346fce9faeeb8b8fbb5afff2624baa7c7f95b1acfb` |

## Qué cubren los bancos AArch64 y cómo reproducir

QEMU ejecutó las pruebas de HLE simuladas (402 comprobaciones, aceptación y cancelación, supresión de `+` hasta soltarlo, reactivación con una pulsación nueva) y las de VideoOut, submit+flip y ring de jobs (87 comprobaciones en el cambio de volcados `1627338`). Verificó también la conservación de la causa del backoff y el primer fallo de reserva por camino en bancos simulados. El test de película sembró rutas y motivos y verificó rotación, lectura del resumen y ausencia de aperturas antes del volcado con DIAG OFF. La sonda de huellas reprodujo ese comportamiento con el primer rechazo aunque el primer motivo general fuese otro. Estas pruebas usan applet y servicios simulados. La salida visual de las capturas se obtuvo con Vulkan de PC. El applet nativo y la presentación por OunceVK son aspectos que requieren Switch.

Desde la raíz del repositorio, con compilador AArch64, QEMU user y las dependencias indicadas en los scripts:

```sh
make -C runtime/host -f Makefile.iotest run
bash scripts/test-gnm-render-qemu.sh
python3 scripts/check_nro.py out/build/candidato.nro
```

En Windows con las bibliotecas GCN y Vulkan del entorno, colocar las capturas propias en las rutas indicadas. Dejar la GPU libre antes de ejecutar el banco. Repetir los comandos en base y candidato con compilaciones independientes y comparar los ficheros de cada lista por SHA-256. Los hashes del renderer de las líneas `JOB_SEQ` usan el algoritmo histórico de la aplicación.

```powershell
git worktree add --detach out/review-base 54080bd
git worktree add --detach out/review-candidate 9ca95d7
# En cada checkout, construir las dependencias según sus scripts y preparar los insumos propios
./scripts/build-me1-replay.ps1
./scripts/test-gnm-render.ps1
$env:ME1_REPLAY_DIAG = '0'
New-Item -ItemType Directory -Force out/review-1686,out/review-2268,out/gnm/frame20-shaders
foreach ($flip in 1686,2268) {
  & ./out/me1-replay/me1_replay.exe --rt-chain --max-draws 600 --present-base 0x56420000 `
    --rt-dump "out/review-$flip/" "out/jobdump/run-20261121-menu2/flip_$flip.me1cap"
  Get-ChildItem "out/review-$flip/*.ppm" | Get-FileHash -Algorithm SHA256
}
$env:ME1_REPLAY_DIAG = '1'
$env:ME1_LIVE_CHAIN = '1'
$env:ME1_VERIFY_MOVIE_DIRECT = '1'
$movie = 1..4 | ForEach-Object { 'out/jobdump/run-20261122-movie/flip_{0:000}.me1cap' -f $_ }
& ./out/me1-replay/me1_replay.exe --job-seq @movie
$movie[2] = '~' + $movie[2]
& ./out/me1-replay/me1_replay.exe --job-seq @movie
```

El banco de tiempo de UI se puede reconstruir sobre `JobRenderer::render` y `gfx_thread` en [el replay](../renderer/replay/me1_replay.cpp). Cargar la misma captura una vez por ejecutable, usar `ME1_LIVE_CHAIN=1` y `ME1_REPLAY_DIAG=0`, conservar un `JobRenderer` por variante, registrar 4 calentamientos y ejecutar 24 pares alternando A/B y B/A. Contar desde el preanálisis del DCB hasta el regreso del render y la espera de la GPU, con el readback y hash fuera del tramo. Medir pared con `steady_clock`, CPU con `GetThreadTimes`, ciclos con `QueryThreadCycleTime`, y tomar contadores y pico en [la cadena de RT](../renderer/replay/me1_rt_chain.inc). El cronometraje del proceso completo invocado por la CLI anterior permite un control funcional, con un coste adicional de carga y salida que las cifras publicadas excluyen.
