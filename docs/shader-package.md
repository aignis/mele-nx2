# Paquete local de shaders ME1 (fase 2)

Estado rectificado tras revisi?n E2: PC probado; carga cruzada del resolvedor AArch64 pendiente.
El roundtrip anterior no acredita la interpretaci?n nativa del runtime. Ver la rectificaci?n
en la auditor?a y `out/shader-package-corrected/hos-explain/sdmc/package-result.txt`.

El replay usa `gcn_shader_serialize/deserialize` para conservar SPIR-V, tablas de recursos,
programa SRT, fetch shader y StageSpecialization. La consulta precede a las dos llamadas a
`gcn_compile`, VS/PS y CS, tanto en PC como en Switch. Los recursos se reconstruyen por draw.

## Comandos PC

Desde la ra?z que contiene las capturas; sustituir REPLAY por el ejecutable compilado:

```powershell
REPLAY --shader-package-generate out/shaders.me1spk --job-seq out/jobdump/run-20261121-menu2/flip_1686.me1cap out/jobdump/run-20261121-menu2/flip_2268.me1cap
REPLAY --shader-package-inspect out/shaders.me1spk
REPLAY --shader-package-verify out/shaders.me1spk
REPLAY --shader-package out/shaders.me1spk --shader-no-compile --job-seq out/jobdump/run-20261121-menu2/flip_1686.me1cap
```

Los comandos de generaci?n recorren los jobs reales. `ME1_LIVE_CHAIN=1` selecciona la cadena
de targets de men?; `ME1_REPLAY_DIAG=0` evita diagn?sticos costosos. Se puede usar simult?neamente
`--shader-package entrada` y `--shader-package-generate salida` para ampliar un corpus.
Alternativas de entorno: `ME1_SHADER_EXPORT`, `ME1_SHADER_PACKAGE`, `ME1_SHADER_NO_COMPILE=1`.
Una variante ausente con traducci?n deshabilitada falla expl?citamente sin entrar en el
compilador ni usar el respaldo simple. Sin modo estricto se traduce la variante ausente.
Un paquete corrupto o incompatible siempre falla expl?citamente.

Banco completo, con paquetes y logs fuera de Git:

```powershell
python out/wt-job-memory/scripts/validate_shader_package.py --root . --replay out/shader-package-corrected/me1_replay.exe --out out/shader-package-corrected/reproduced
```

Incluye cuatro men?s 1686/1792/2066/2268, t?tulo alternado 1700/2500/4000/1700 y pel?cula
001?008. Genera, inspecciona, verifica y repite desde un proceso nuevo sin traducci?n;
compara los 16 hashes y exige `SHADER_PACKAGE compiles=0`. `JOB_CACHE compilations` conserva
su significado hist?rico de misses de la cach? residente: incluye deserializaciones y no
es el contador de llamadas al traductor. Prueba truncamiento, integridad, contrato ajeno,
blob interno corrupto con digest externo correcto, paquete vac?o y una especializaci?n
incompatible del mismo c?digo/etapas/runtime (conserva una variante y retira la otra).

## AArch64 y Switch

```bash
bash out/wt-job-memory/scripts/check_shader_package_hosrun.sh   /mnt/v/masseffect/me1-sw2/out/shader-package-corrected/corpus.me1spk   /tmp/me1-hos-build/src/hosrun /tmp/me1-package-check \
  /mnt/v/masseffect/me1-sw2/out/shader-package-corrected/requests
```

Usa el archivo `.a` reproducible del mismo worktree, no una biblioteca del checkout ra?z.
El hosrun local necesita la adaptaci?n de arranque libounce ya acreditada en
`out/movie-arch-compare/RESULT.txt`. Comprueba deserializaci?n, consultas y reserializaci?n
id?ntica byte a byte, sin Vulkan ni compilaci?n de shaders. Esto acredita la lectura cruzada
del corpus usado, no su ejecuci?n gr?fica en consola.

Switch busca autom?ticamente `sdmc:/me1/shaders.me1spk`; si no existe conserva la ruta de
traducci?n habitual. El modo estricto se activa con `ME1_SHADER_NO_COMPILE=1` antes de lanzar
jobs. La transferencia del NRO/paquete y la validaci?n real en consola siguen pendientes.

## Contrato y l?mites

`ME1SPK01`, seguido de 64 caracteres SHA-256 est?ndar del payload. Enteros del contenedor
son u32 little endian. Payload: longitud y texto del contrato, n?mero de entradas; por
entrada, longitud y clave textual, longitud y blob. La clave contiene hardware stage,
software stage, direcci?n guest, SHA-256 del GCN, SHA-256 del runtime y del perfil.
La direcci?n se conserva de forma conservadora por fetch y referencias relativas al PC.
Para cada clave pueden existir varias especializaciones; se eligen exclusivamente mediante
`gcn_shader_is_compatible` con recursos y user_data actuales.

Formato del blob 11, sufijo de contrato f4. CMake y Makefile usan el mismo generador de
identidad por contenido, incluyendo fuentes, cabeceras, dependencias y shim de Switch.
Los POD y secuencias incorporan guardas de tama?o; los bitsets se codifican por palabras
u64 expl?citas para evitar el almacenamiento diferente de MSVC y libstdc++.
El resto de POD mantiene su ABI nativa: el corpus x86-64 Windows ? AArch64 libounce se
valida expl?citamente y no se promete portabilidad a otras ABI o a etapas no cubiertas.
El perfil/runtime de la clave proceden de estructuras p?blicas inicializadas a cero.

L?mites de lectura: 128 MiB de archivo, 4096 entradas, claves/contrato de 4096 bytes,
16 MiB por blob y 1 MiB de GCN por identidad. El serializador limita el flatbuf a
1.048.576 dwords antes de reservarlo. Se verifica integridad antes de deserializar.
La escritura usa temporal y reemplazo. Los paquetes se conservan en `out/`, fuera de Git.
La cach? de pipelines Vulkan y los tours de juego quedan en seguimiento independiente F2.2.

## Resultado local 22-nov, c?digo 04aa239

112 variantes (39 VS, 59 PS, 14 CS), 111 claves: existe una clave con dos
especializaciones reales. Paquete 1.841.994 bytes, SHA-256
`d216e9f49534fdb45dcec7d241decd15c21259bb0593521f25414428e09f5226`.
Los 16 jobs conservan sus hashes desde el paquete con `compiles=0 hits=112 misses=0`.
Los 26 targets de 1686/2268 coinciden con las referencias anteriores. Los 112 blobs
pasan el roundtrip AArch64 y todos los controles negativos pasan. Logs locales en
`out/shader-package-check`. La ejecuci?n gr?fica en consola est? pendiente.


### Controles a?adidos tras E2

```powershell
python out/wt-job-memory/scripts/test_shader_blob_limits.py --package out/shader-package-corrected/corpus.me1spk --replay out/shader-package-corrected/me1_replay.exe --out out/shader-package-corrected/limits
python out/wt-job-memory/scripts/test_gcn_build_id.py
```

`--probe-prefix` en el banco `validate_shader_package.py` exporta registros y lecturas
usadas por clave/compatibilidad/recursos/flatbuf. El cuarto argumento del banco hosrun
selecciona el directorio de esas solicitudes. El banco ejecuta `ShaderPackage::resolve`
y compara claves, variante, recursos y flatbuf, adem?s del roundtrip.
Actualmente detecta el rechazo por runtime nativo de `request-14` en AArch64; no se da por
pasada la carga cruzada. `ME1_TEST_COMPUTE_MUTATION=1` y
`ME1_TEST_COMPUTE_MUTATION_ONLY=1` ejecutan el control de V# inline con clave compute
intacta en `--job-seq` y paran antes de crear el contexto Vulkan.
El paquete usado en ese control necesita una salida `ME1_SHADER_EXPORT` distinta para
conservar la variante mutada como artefacto local. La fase estricta exige cero traducciones;
solo despu?s se habilita una traducci?n de control para probar reemplazo y restauraci?n.
