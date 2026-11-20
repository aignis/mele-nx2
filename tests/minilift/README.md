# Mini guests x86-64 liftados

`mini_fcmp.c` comprueba ZF/PF/CF de `comiss`, `ucomiss` y `comisd` para NaN, igualdad, menor y mayor. `mini_atomic.c` comprueba `lock xadd`, `lock cmpxchg` de 32 bits en direcciones alineadas y no alineadas, y `cmpxchg16b` alineado. La variante `atomic-unaligned` termina con un `cmpxchg16b` no alineado: en x86 la excepción es el resultado esperado, por lo que se prueba por separado.

`mini_refcount.c` comprueba incrementos y decrementos con `lock xadd` y el intercambio único del payload con `xchg`. `mini_rendezvous.c` ejecuta un rendezvous entre hilo principal y worker: el principal espera en la condición con el mutex, el worker cambia el predicado y señala, y el principal despierta y hace join.

Desde la raíz del proyecto, en Windows:

```
python scripts/prepare_mini.py fcmp
python scripts/prepare_mini.py atomic
python scripts/prepare_mini.py atomic-unaligned
python scripts/prepare_mini.py refcount
python scripts/prepare_mini.py rendezvous
```

El script utiliza clang, lld y PS4Recomp; compila un ELF Linux freestanding, lo liftea y sustituye las entradas de las funciones `mini_mark` y `mini_exit` por las dos identidades del trampolín. Las implementaciones Linux originales sirven únicamente de referencia nativa; sus `syscall` no se ejecutan en el guest liftado. La tabla de despacho se genera solo a partir de los chunks del mini ELF.

En WSL, desde `tests/minilift`, `make CASE=fcmp run-host` y `make CASE=atomic run-host` ejecutan los corpus ARM64 bajo QEMU y deben terminar con `PASS`. La variante `CASE=atomic-unaligned` debe alcanzar `CMPXCHG16B unaligned EXPECT_FAULT` y abortar: ejecutarla solo en un entorno que no conserve volcados de memoria.

`make CASE=refcount run-host` y `make CASE=rendezvous run-host` también deben acabar en `PASS`. El rendezvous debe mostrar `MAIN cond_wait BEFORE`, el progreso del worker y `MAIN cond_wait OK`, en ese orden.

Para Switch 2, cargar `/opt/devkitpro/devkita64.sh`, definir `DEVKITPRO=/opt/devkitpro` y ejecutar `make -f Makefile.switch CASE=fcmp all`, repitiendo con `atomic` o `atomic-unaligned`. Los NRO se copian a `dist/`, con la imagen guest en RomFS; las marcas se escriben en `sdmc:/mini-<caso>.partial`. Siempre validar cada NRO con `scripts/check_nro.py` antes de probarlo.

El adaptador reutiliza la arena y la inicialización de estado de `runtime/switch` y el trampolín, el despacho indirecto y el código de hilos existentes de `runtime/bare`/`runtime/switch`. En `rendezvous`, las seis entradas de hilo/mutex/condición se encaminan al `hle_dispatch` real compilado desde una copia generada de `runtime/bare/libc_shims.c`, con el parche existente del host; las dependencias ajenas a esta prueba fallan de forma visible si se alcanzan.
