# P-C8 — archivos desde memoria huésped (Codex)

Estado: implementado y validado en Windows. Complementa P-C3; no modifica `runtime/bare/`, los shims o el corpus de DeepSeek.

`runtime/vfs/me1_guest_files.h/.c` recibe offsets y longitudes huésped, copia rutas acotadas, valida el destino completo antes de leer y mantiene 32 archivos abiertos mediante tokens enteros de 64 bits. Ningún `FILE*` ni puntero host se publica al huésped. Los tokens no se reutilizan después de close durante la vida de una instancia; al agotar UINT64_MAX se rechazan nuevas aperturas. Las lecturas fuera de memoria no avanzan el cursor.

Operaciones: init, open, read, seek/tell de 64 bits, stat por ruta, close y close_all. Solo lectura. Los errores son los códigos `ME1_VFS_*` existentes; aún no son errno PS4. Los resultados y parámetros de salida de esta API son host; el shim futuro debe escribirlos al huésped con su ABI y validación correspondiente.

## Integración futura

Inicializar `Me1Vfs` con el catálogo P-C3 y la raíz host; pasar después ese mount, base y tamaño de memoria a `me1_guest_files_init`. Poner la ruta terminada en NUL en memoria huésped y usar su offset en `me1_guest_file_open`; usar el token devuelto en read/seek/close. La memoria, catálogo y mount deben vivir tanto como el adaptador. No copiar la estructura host a memoria huésped. Cerrar todos los handles antes de reinicializar. Esta versión requiere serialización externa si se incorpora ejecución con varios hilos.

El backend utiliza la libc/filesystem del host mediante P-C3. No puede enlazarse directamente al bare-metal de QEMU actual sin un backend de archivos. La entrega prepara la frontera de memoria y handles para el runtime futuro; no instala imports PS4, Fios asíncrono ni guardados y no acredita lectura desde el juego ARM64 todavía.

## Verificación

Desde `me1-sw2`:

```powershell
python tests/test_guest_files.py
python tests/test_guest_files.py --real-root ../UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1
python tests/test_vfs.py
```

Resultado observado: tres escenarios C ejecutables PASS: fixture de 16 bytes, `Autoload.ini` real (863 bytes) y `OrbisTOC.bin` real (458.840 bytes). El harness compara tamaño y FNV-1a del contenido completo leído a memoria huésped frente a Python independiente. También verifica centinelas del buffer, rangos/desbordamientos y strings sin NUL, ausencia de avance ante error, EOF, seek >2 GiB y offsets negativos inválidos, handles cerrados, capacidad de 32 archivos y agotamiento de tokens. Compilación C11 con `-Wall -Wextra -Werror -pedantic`; los nueve tests previos del VFS siguen pasando. No modifica ni copia archivos del dump.

DeepSeek puede continuar con MMU/arranque sin esperar esta pieza. Cuando alcance el primer import de archivos, debe identificar su ABI exacto y elegir backend antes de conectarla. Codex mantiene estos archivos y sus pruebas.
