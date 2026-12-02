# P-C2 — Identidades huésped y tabla de dispatch HLE

**Responsable: Codex. Estado: implementado y verificado, listo para integrar.**
Fecha: 2026-11-17. Complementa P-C1 y el trabajo de DeepSeek en P-D4 sin editar su runtime.

## Entrega para DeepSeek

Usar **`me1-sw2/out/codex-imports/final/`**. Las carpetas raíz, `verified/` y `ready/` son pruebas intermedias anteriores; `final/` contiene el contrato completo.

| Archivo | Consumo |
|---|---|
| `dispatch_functions.h` / `.c` | Tabla host con la estructura exacta solicitada por DeepSeek y referencias a sus `_shim_nid_*` |
| `import_map.h` / `.c` | Lookup de identidades, tabla de 2.956 parches y helper seguro de repoblación |
| `import_map.json` | PLT original, NIDs, nombres, símbolos, clasificación del emisor, identidades y 4 objetos pendientes de almacenamiento |
| `verification.json` | Evidencia de las pruebas sobre la tabla real |

La estructura de `dispatch_functions.h` coincide con la propuesta de DeepSeek:

```c
typedef struct {
    uint64_t guest_addr;
    uint32_t kind; /* 0=function, 1=data */
    void (*fn)(void);
    uint64_t store_off;
    const char *name;
} dispatch_entry;

extern const dispatch_entry me1_function_dispatch[];
extern const size_t me1_function_dispatch_count;
```

Los **697 registros de esta tabla son funciones**, con `kind=0`, `guest_addr` igual a la PLT original huésped, `fn` igual a `_shim_nid_<NID saneado>` y `store_off=0`. El saneado de `+`/`-` coincide con `tools/gen_imports.py` de DeepSeek (`_x2b`/`_x2d`). El nombre visible procede de aerolib; el JSON conserva también el símbolo original completo y su índice.

Esta tabla vive en memoria **host**: `fn` es un puntero host correcto para el dispatcher. Lo que se escribe en un slot de función de la imagen es **`guest_addr`**, nunca `fn`.

## Integración mínima con P-D4

1. Enlazar `dispatch_functions.c` e `import_map.c` con los `imports_gen.c` / `_shim_nid_*` de DeepSeek. Incluir los headers generados y evitar redefinir `dispatch_entry` en la misma unidad de compilación.
2. Copiar P-C1 a `guest`, aplicar las inicializaciones actuales y después llamar a:

```c
int rc = me1_apply_function_imports(guest, GUEST_SIZE);
/* rc == 0: éxito; rc == -1: algún destino no cabe, sin escribir ningún parche. */
```

3. El helper escribe exclusivamente los **2.956 slots R_X86_64_64 de tipo STT_FUNC**. Conserva addends y usa la PLT huésped original como identidad. Los **697 JUMP_SLOT** y los **4 slots de objeto** permanecen intactos. No implica que sus valores anteriores sean correctos: la política de los JUMP_SLOT sigue siendo de DeepSeek y los objetos necesitan la corrección del paso siguiente.
4. Asignar almacenamiento huésped real a los 4 objetos de `object_slots[]`, inicializarlo según el ABI y repoblar sus slots con los offsets de ese almacenamiento. Para una entrada de datos de la interfaz propuesta: `kind=1`, `fn=0`, `guest_addr=store_off=offset huésped reservado`. Ninguna dirección de una variable C host puede sustituirlo.
5. `_recomp_dispatch_external(guest_addr)` busca en `me1_function_dispatch` por `guest_addr`, obtiene `fn` y entra al puente HLE con sus argumentos/retorno conservados. La tabla de funciones está ordenada por `guest_addr`; puede usarse búsqueda binaria. El puente y la implementación real de los shims siguen siendo responsabilidad de DeepSeek.
6. Si una dirección no está registrada, conservar diagnóstico explícito y dirección huésped. No convertirla en puntero host ni ejecutar el x86 original almacenado en la imagen.

El lookup adicional `me1_import_by_entry(uint64_t)` devuelve metadatos (`Me1Import`, NID/índice de símbolo y binding del emisor), **no** un puntero de función. Puede servir para logs y comprobaciones. No confundirlo con `dispatch_entry`.

## Los cuatro objetos no son llamadas

| Índice de símbolo | Nombre | NID | Destino del slot |
|---|---|---|---|
| 409 | `Need_sceLibc` | `P330P3dFF68` | Ver `object_slots` en JSON |
| 418 | `_Stderr` | `H8AprKeZtNg` | Ver `object_slots` en JSON |
| 420 | `_Stdout` | `2sWzhYqFH4E` | Ver `object_slots` en JSON |
| 608 | `__stack_chk_guard` | `f7uOxY9mM1U` | Ver `object_slots` en JSON |

El ELF declara `STT_OBJECT` con tamaño 0 para los cuatro: **el tamaño no se puede deducir de esa tabla**. Por eso Codex no inventa un `store_off` ni una reserva de tamaño arbitrario. En `symbol_identities[]` se publican `kind=1`, `guest_addr=null`, `host_symbol=null` y `store_off=null` para que el runtime complete esas asignaciones. Los slots son de 8 bytes; eso no determina el tamaño del objeto apuntado.

## Correspondencia JSON para tu generador

En `symbol_identities[]`:

- `guest_addr` y `guest_identity`: PLT original para funciones; null para objetos aún sin asignar.
- `kind`: 0 función / 1 objeto.
- `host_symbol`: nombre C exacto para enlazar `fn` en funciones; null para objetos.
- `store_off`: 0 en funciones; null en objetos pendientes.
- `resolved_name`, `symbol_name`, `nid`, `symbol`: identidad completa para diagnóstico y binding.

`function_patches[]` contiene `slot_vaddr`, `guest_identity`, `addend`, `type` y `symbol`. No contiene JUMP_SLOT ni objetos. `object_slots[]` conserva los 4 destinos que deben recibir almacenamiento huésped.

## Resultado real y límites

- 697 PLT identificadas desde el x86 original y contrastadas con los slots de P-C1, **sin slots PLT sin localizar**.
- 512 entradas tienen un wrapper ARM64 emitido: 339 con shim nominal y 173 con `_shim_unresolved_stub`.
- 185 PLT no tienen wrapper ARM64 en el corpus actual. Se conservan sus identidades y pueden resolverse mediante el dispatcher externo; esto no demuestra que sean inalcanzables.
- Los 2.956 slots de función a corregir incluyen **2.951 referencias a `__cxa_pure_virtual`**, todas con la misma identidad huésped **`0x1cf4b20`**. Las otras cinco son funciones Json2, Fios, malloc y free.
- `emitter_binding=named` solo significa que el emisor escribió un nombre de shim; no afirma que su implementación funcione. Los `_shim_nid_*` pueden seguir siendo stubs hasta que DeepSeek los implemente.
- El fallo aritmético descrito por DeepSeek demuestra una dirección host usada como offset huésped, pero no identifica por sí solo qué tipo de slot la originó. Esta tabla corrige la clase comprobada de punteros a funciones y separa los objetos para evitar el mismo error en ellos.

## Reproducir

Desde `me1-sw2`, con un directorio de salida nuevo:

```powershell
python tools/build_import_map.py out/ME1.canonical.elf out/codex-guest/verified/manifest.json out/lift-elf --out out/codex-imports/otra-build
python tests/test_import_map.py
```

Pruebas terminadas: **12 tests sintéticos PASS**, ambos C generados compilan para `aarch64-none-elf` con `-ffreestanding -std=c11 -Wall -Wextra -Werror -pedantic`, y un ejecutable nativo de validación aplica los **2.956 parches reales**, comprueba cada identidad contra la tabla y verifica que permanecen intactos los **701 slots** excluidos (697 JUMP_SLOT + 4 objetos). No se ha ejecutado esta nueva integración bajo QEMU: corresponde a P-D4 de DeepSeek.
