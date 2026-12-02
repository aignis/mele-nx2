# P-C3 — VFS de lectura /app0 y catálogo de assets

**Responsable: Codex. Estado: implementado y verificado en Windows; integración futura en el runtime.** Fecha: 2026-11-17.

Esta entrega es independiente de la depuración ARM64/HLE de DeepSeek. No requiere que DeepSeek interrumpa P-D4/P-D7 ni modifica sus shims, dispatcher, corpus o fuentes bare-metal.

## Archivos

- `runtime/vfs/me1_vfs.h` y `.c`: API C11 de normalización, lookup, stat, apertura de lectura, read, seek, tell y close.
- `tools/build_asset_index.py`: catálogo offline a partir de nombres y tamaños. No lee ni incorpora el contenido de los assets al catálogo.
- `tests/test_vfs.py`: pruebas sin datos del juego; compila y ejecuta el VFS C contra fixtures temporales.
- `out/codex-vfs/final/asset_index.h`, `.c` y `.json`: catálogo generado del ME1 local. `verification.json` registra la validación.

El dump original no se modifica. Los archivos del juego se montan por separado; el catálogo no incorpora sus bytes ni fija la raíz absoluta del PC, por lo que puede regenerarse o trasladarse a otro entorno junto a la copia del usuario.

## Funcionalidad

`/app0` corresponde a una raíz host configurada por el llamador. Se aceptan rutas absolutas de ese mount y rutas relativas a él. La búsqueda no distingue mayúsculas ASCII; el catálogo conserva la grafía real del archivo para abrirlo correctamente también sobre un filesystem que sí las distinga.

Las rutas normalizan `/`, `\\`, componentes `.` y separadores repetidos. `..` se resuelve dentro del mount; escapar por encima de su raíz da error. Otros mounts y rutas de unidades Windows se rechazan. La primera versión admite nombres ASCII imprimibles; el ME1 local cumple esa condición en todos sus archivos.

La apertura usa únicamente `rb`. El tamaño real se comprueba contra el catálogo al abrir: una discrepancia devuelve `ME1_VFS_STALE`. `stat` consulta el tamaño indexado. `read` devuelve número de bytes leídos y distingue EOF normal de fallo de lectura. `seek`/`tell` emplean offsets de 64 bits (`_fseeki64` en Windows, `fseeko` en el camino POSIX) y rechazan offsets negativos finales o desbordamientos. Se puede hacer seek más allá de EOF, con lectura posterior de 0 bytes.

El generador rechaza colisiones de nombres sin distinguir mayúsculas, entradas enlazadas/reparse, archivos no regulares, errores de recorrido y una salida dentro del dump. El runtime espera que el catálogo y el árbol montado correspondan a la misma copia; no comprueba hashes de todo el juego ni permite escrituras.

## API para una futura HLE

```c
#include "me1_vfs.h"
#include "asset_index.h"

Me1Vfs vfs;
Me1VfsFile file = {0};
uint8_t bytes[4096];
size_t got;

int rc = me1_vfs_init(&vfs, host_app0_root,
                      me1_asset_catalog, me1_asset_catalog_count);
if (!rc) rc = me1_vfs_open(&vfs, "/app0/BioGame/OrbisTOC.bin", &file);
if (!rc) {
    rc = me1_vfs_read(&file, bytes, sizeof bytes, &got);
    /* Consumir los got bytes, incluso si es una lectura corta. */
    int close_rc = me1_vfs_close(&file);
    if (!rc) rc = close_rc;
}
```

Los `FILE*`, punteros de catálogo y buffers de esta API son **host**. La HLE futura debe validar/copiar rutas y buffers huésped y mantener sus descriptores de archivo como identificadores, sin exponer punteros C en memoria huésped. Este módulo no depende de `GuestContext`, `x28`, `shim_ret` ni de los shims de libc que está desarrollando DeepSeek.

Inicializar `Me1VfsFile` a cero y cerrarlo antes de reutilizarlo. `Me1Vfs` copia la cadena raíz pero toma prestado el catálogo, que debe vivir tanto como el mount. Inicialización y lookup validan el catálogo ordenado. Un archivo de catálogo de tamaño cero es válido.

Errores públicos: `OK=0`, `INVALID=-1`, `NOT_FOUND=-2`, `MOUNT=-3`, `RANGE=-4`, `IO=-5`, `STALE=-6`. Son códigos del módulo, no errno PS4; el adaptador HLE deberá convertirlos.

## Generar y comprobar

Desde `me1-sw2`, usar una carpeta de salida nueva:

```powershell
python tools/build_asset_index.py ../UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1 --out out/codex-vfs/otra-build
python tests/test_vfs.py
```

Compilar `runtime/vfs/me1_vfs.c` y el `asset_index.c` generado, con ambos directorios de headers en el include path. Requiere la biblioteca C del host y offsets de archivo de 64 bits. El camino Windows está compilado y probado; los caminos POSIX/libnx y la consola todavía no se han validado. El runtime bare-metal actual no incorpora filesystem/libc suficiente para consumirlo directamente.

## Resultados sobre la copia local

- **5.568 archivos**, **15.221.982.923 bytes** catalogados por metadatos.
- 4.029 `.xxx`, 1.444 `.isb`, 52 `.bik`, 35 `.tfc` y el resto de archivos de ME1.
- **9 pruebas PASS**, que incluyen 4 escenarios C ejecutables: rutas/mounts, lectura/EOF/seek, catálogo inválido y tamaño obsoleto. Se comprueba seek mayor de 2 GiB en un archivo pequeño de solo lectura, sin reservar espacio ni escribir datos.
- Lectura C del contenido completo de `Autoload.ini` (863 bytes), `OrbisTOC.bin` (458.840) y `OrbisTOC.txt` (38), usando rutas en otras mayúsculas; tamaños y FNV-1a de 64 bits coinciden con una lectura Python independiente.

Estos resultados validan un acceso básico de lectura a archivos. No implementan parsing interno de OrbisTOC, directorios, escritura/guardado, Fios2 asíncrono, caché/streaming ni el backend de filesystem de Switch 2. Esas capas pueden construirse encima sin cambiar el arranque CPU actual.
