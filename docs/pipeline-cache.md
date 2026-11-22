# Pipelines por dispositivo y VkPipelineCache persistente

Adaptacion de `532103f` a los jobs, lotes de uploads y vidas utiles actuales. Se conservan
pipeline, pipeline layout y descriptor set layout por dispositivo. La clave usa SPIR-V
real tras sus ajustes, bindings, push constants, vertex input, estados de raster/depth/
stencil/blend y formatos de dynamic rendering. No incluye direcciones de recursos por draw.
Los descriptores y las vistas siguen actualizandose con cada draw. Los handles compute
prestados conservan su indice y se excluyen de la destruccion del job.

La ruta cubierta incluye los pipelines graficos de la cadena, los compute del guest y los
dos kernels de conversion de pelicula. El tiler conserva su cache existente. Los contadores de creacion de esta entrega cubren la
nueva cache de objetos; excluyen el tiler y la ruta simple. La ruta simple
de respaldo conserva sus pipelines por job. Esto no es preconstruccion de todo el juego.

## Limites, memoria y vida util

512 entradas por dispositivo por defecto (`ME1_PIPELINE_OBJECTS`, maximo 4096). Al llenar
el limite se crean objetos transitorios para ese draw/dispatch: no se omite el render.
Las entradas mueren antes del dispositivo, despues de esperar la cola. Las salidas de
error destruyen los layouts/pipelines parcialmente creados. Una recreacion del contexto
vuelve a crear los objetos, aunque pueda cargar el cache binario del driver.

`VkAllocationCallbacks` contabiliza live/peak de las reservas host que el driver comunica
para los objetos retenidos y su cache. No mide VRAM ni asignaciones internas no comunicadas.
El banco informa tambien memoria privada del proceso; incluye los guest precargados y no
se puede atribuir toda diferencia a esta cache. La memoria de claves cuenta su contenido
y entradas, sin prometer incluir todos los nodos del allocator STL.

## Persistencia

Switch: `sdmc:/me1/pipelines.vkcache`. PC: solo si se establece `ME1_PIPELINE_CACHE_FILE`.
Maximo 32 MiB por defecto (`ME1_PIPELINE_CACHE_BYTES`, tope absoluto 64 MiB).
Formato ME1VKC02: SHA-256 del payload, vendor/device, driverVersion/API, pipelineCacheUUID,
deviceUUID, driverUUID, longitud y datos opacos Vulkan. Se comprueba tambien el encabezado
Vulkan interno. Incompatibilidad, corrupcion, exceso de tamano o E/S fallida permiten crear
una cache vacia. Un rechazo de vkCreatePipelineCache reintenta sin datos; si tampoco puede
crear una cache opcional, los pipelines se crean sin ella.

El guardado usa temporal y reemplazo; ante fallo conserva el ultimo archivo valido.
En el NRO se hace un checkpoint antes del volcado final y mientras SD esta montada.
No se debe copiar al Switch el archivo del driver de PC: se genera en el dispositivo.
DIAG OFF guarda contadores en RAM por job y vuelca `LIFT_PERF PIPELINE_CACHE` al salir,
incluidos bytes cargados/guardados, rechazos, E/S, hits y estado de carga/guardado.

## Banco utilizable

```powershell
$env:ME1_REPLAY_DIAG='0'
$env:ME1_LIVE_CHAIN='1'
$env:ME1_SHADER_PACKAGE='V:/masseffect/me1-sw2/out/pipeline-cache-check/corpus-pc-v2.me1spk'
$env:ME1_SHADER_NO_COMPILE='1'
$env:ME1_PIPELINE_CACHE_FILE='V:/masseffect/me1-sw2/out/pipeline-cache-check/driver.vkcache'
$replay='out/pipeline-cache-check/me1_replay_candidate.exe'
& $replay --pipeline-bench out/jobdump/run-20261121-menu2/flip_1686.me1cap out/jobdump/run-20261121-menu2/flip_2268.me1cap
```

Precarga los dos guest antes de medir. Dos jobs frios, cuatro calentamientos y 24 muestras
alternadas sin readbacks. Expone CPU/pared por fase, llamadas y tiempo de creacion, cargas
de shaders y memoria. Los readbacks y hashes se comprueban despues. Luego recrea el renderer
y exige los mismos pixeles con nuevos objetos. `ME1_PIPELINE_VERIFY_PREFIX` guarda targets
fuera del tramo medido. `ME1_NO_PIPELINE_OBJECTS=1` da la referencia sin reutilizacion.

Prueba E/S e identidad en un archivo exclusivo de pruebas:

```powershell
$env:ME1_PIPELINE_CACHE_FILE='V:/masseffect/me1-sw2/out/pipeline-cache-check/faults.vkcache'
& $replay --test-pipeline-cache out/jobdump/run-20261121-menu2/flip_1686.me1cap
```

Pasan 19 controles con pixeles conservados: formato truncado, integridad, vendor/device/
driver/API, tres UUIDs, longitud, encabezado Vulkan, tamano excesivo, rechazo de driver
inyectado, lectura/escritura/reemplazo fallidos, limite de dos objetos y error de creacion
con limpieza y recuperacion. Los rechazos de driver y E/S inyectados prueban las ramas de
recuperacion; la interaccion real con OunceVK y SD queda para consola.

## Resultado PC del 22-nov

| Serie | Mediana caliente pared (ms) | Mediana CPU (ms) | Creaciones en 24 jobs calientes |
| --- | ---: | ---: | ---: |
| Sin objetos, driver solo en RAM | 522,274 | 398,438 | 2532 |
| Objetos, driver solo en RAM | 533,876 | 406,250 | 0 |
| Objetos, archivo inicialmente ausente | 512,369 | 406,250 | 0 |
| Objetos, archivo ya cargado | 499,465 | 375,000 | 0 |

Son series independientes y secuenciales, no un ensayo pareado. No acreditan una mejora
consistente del tiempo total por reutilizar objetos ni una aceleracion en Switch.
La CPU tiene cuantizacion de 15,625 ms. El cache global del driver fuera de la aplicacion
no se controlo. En el par frio, la serie con archivo ausente consumio 122,287 ms creando
pipelines y con archivo cargado 11,088 ms; es una observacion de arranque, no un beneficio
estadistico demostrado. Las diferencias calientes no se atribuyen a la carga del archivo.

El par de capturas crea 64 objetos retenidos frente a 211 llamadas sin reutilizacion;
los siguientes jobs crean cero. Claves/entradas contabilizadas: 5632 B; callbacks host live
866.200 B frente a 408 B sin objetos. Archivo de driver: 1.549.517 B (1.549.377 de payload).
Los callbacks vuelven a cero al destruir cada dispositivo. Coinciden las 26 imagenes (12 targets y presentado por pantalla) por
serie y los hashes tras recrear contexto. En el recorrido final de 16 capturas coinciden
todas las referencias y no se traduce; pelicula crea nueve pipelines en su primer frame
y cero en los siete siguientes.

Evidencia local: `out/pipeline-cache-check/results.json`, `measurements.txt`, `*-cold.txt`,
`*-hot.txt`, `baseline.txt`, `objects.txt`, `faults-final.txt`, `final-frames-checked.txt` y
`ram-counters.txt`. Los paquetes, capturas, NRO y logs permanecen fuera de Git.
Pendientes: validacion grafica del paquete nativo, persistencia real del driver y medidas
en Switch; tours/escena 3D y preconstruccion mediante un corpus de pipelines (F2.2 restante).
