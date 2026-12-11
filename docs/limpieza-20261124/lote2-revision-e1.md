# Revisión E1 de los tres precandidatos del lote 2

Base examinada: `a1b567c4:docs/limpieza-20261124/lote2-propuesta.md`. Esta es una revisión de limpieza, sin retirada autorizada. Estado oficial: `docs/estado-actual.md`.

| Ruta | Veredicto | Evidencia y motivo |
| --- | --- | --- |
| `/home/icasula/e2-audio-float-headroom` | Retenido | No se hallan referencias operativas adicionales en el alcance inspeccionado; no se pueden descartar manejadores Windows ni dependencias fuera del alcance. |
| `/home/icasula/e2-gcn-windows-recipe` | Retenido | No se hallan referencias operativas adicionales en el alcance inspeccionado; no se pueden descartar manejadores Windows ni dependencias fuera del alcance. |
| `/home/icasula/e2-f952-bink-source` | Retenido | Dependencia externa concreta en receta de compilación y cuatro manifiestos; además no se pueden descartar manejadores Windows. |

## Comprobaciones comunes

Los tres HEAD coinciden con la propuesta (50cb9f16, 837fcbf3 y e1c18eb3). `git status --porcelain=v1 --ignored --untracked-files=all`, `git ls-files --others --ignored --exclude-standard`, `git ls-files --others --exclude-standard` y `git submodule status` retornan 0 y sin contenido en los tres. Los directorios vacíos encontrados se registran por separado en el JSON; la ausencia de ficheros ignorados no significa que Git preserve directorios vacíos.

No aparecen procesos WSL con argumentos, cwd, ejecutable, root o descriptores apuntando a estas rutas en la captura. No se encontraron enlaces simbólicos hacia ellas en el recorrido efectuado. Esta captura es temporal; no garantiza ausencia de accesos posteriores.

Todos son worktrees del repositorio común `/home/icasula/e1-spin-fastpath/src/.git`, con metadatos individuales en su subdirectorio `worktrees/`. El repositorio común existe y tiene 27 entradas de worktrees al capturar. No es contenido prescindible de ninguno de los tres: conserva objetos y referencias para otros worktrees activos. Se ha consultado sin modificarlo.

## Referencia indirecta concreta que exige conservar f952

`/home/icasula/e2-f952-d00-20261124/compile-command.json:176` referencia `/home/icasula/e2-f952-bink-source/scripts/f952_bink_export.cpp`. Lo mismo ocurre en `verify-package/manifest.json:447`, `verify-package2/manifest.json:447`, `verify-package3/manifest.json:454` y `verify-package4/manifest.json:454` de ese banco. Los manifiestos versionados d00/d01..d11 también contienen esa ruta absoluta. No se ha demostrado que esas recetas se puedan reproducir tras quitar el worktree o que todas sus referencias estén resueltas en otra ruta. Esta es una dependencia de reproducción, sin afirmar que haya una compilación activa.

## Alcance y límites de Windows y de la búsqueda

Herramientas ya instaladas: `Get-CimInstance Win32_Process`, `Get-Command`, `openfiles.exe` y `rg.exe`. No se encontraron handle.exe/handle64.exe en PATH. `openfiles /query /fo csv` informa que la marca de seguimiento de objetos locales no está habilitada; su resultado sobre archivos compartidos no acredita ausencia de manejadores locales o UNC/WSL. No se cambió esa configuración, instaló software ni terminó procesos. Las líneas de comandos de la propia inspección se distinguen de consumidores externos; no equivalen a una enumeración de manejadores.

En WSL se leyeron 34548 ficheros de recetas, manifiestos, logs y documentación bajo `/home/icasula` (extensiones y filtros registrados en la descripción de la evidencia); 19 ficheros de más de 4 MiB quedaron fuera. Se excluyeron `.git`, `third_party`, `.cache`, `node_modules`, `.local`, `.cargo` y `.rustup`; no se siguieron enlaces de directorio. Se buscaron los tres nombres de ruta, por lo que referencias construidas dinámicamente o expresadas solo con variables no quedan descartadas. Se inspeccionaron además recetas y logs Windows bajo la raíz compartida con `rg -uuu`, mismos nombres y límite de 4 MiB, excluyendo .git y third_party. La búsqueda Windows registró además errores os error 2 en rutas heredadas bajo out/wt-imports/out/runtime-lift-...; quedan en lote2-windows-e1.json. Por tanto esa búsqueda tampoco acredita cobertura completa. No es una prueba universal de ausencia de referencias.

## Evidencias y conclusión

- `lote2-revision-e1.json`: resultados Git, HEAD/common-dir/git-dir, referencias con líneas, enlaces, procesos WSL, directorios vacíos y alcance de lectura.
- `lote2-windows-e1.json`: captura de procesos Windows, consulta openfiles y búsqueda rg de recetas/builds Windows.
- No se retiró ninguna ruta, rama ni worktree; tampoco se creó ninguna rama o worktree. No se lanzó QEMU, build ni prueba de juego. No se tocaron recetas ni evidencias originales.

Los tres quedan retenidos. Para reconsiderarlos hace falta resolver la dependencia de reproducción f952 y acreditar ausencia de consumidores/manejadores Windows en el momento de retirada, además de revalidar las demás condiciones de la propuesta. El respaldo bundle de E2 no sustituye esas comprobaciones.

La búsqueda adicional Get-ChildItem -Recurse de ejecutables handle bajo C:/Sysinternals y C:/Tools seguía activa en PowerShell PID 13776 al cierre de la revisión (no es consumidor acreditado de los worktrees). No se ha terminado por la instrucción de no matar procesos; no se necesita su resultado para retener las rutas y no se utiliza como prueba de ausencia de herramientas.
