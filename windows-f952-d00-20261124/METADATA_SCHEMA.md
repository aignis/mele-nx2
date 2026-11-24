# Esquema `d00_metadata.json` para `f952_abi_adapter.hpp`

Contrato exacto (claves, tipos, alias aceptados y reglas de validación) que parsea `f952::parse_f952_metadata()` y valida `f952::match_f952_bindings()` en `windows-f952-d00-20261124/f952_abi_adapter.hpp`.

## Objeto raíz

Todas las secciones de primer nivel son obligatorias:

| Clave | Tipo JSON | Obligatoria | Descripción |
| --- | --- | --- | --- |
| `push_data` | `object` | Sí | Layout nativo `Shader::PushData` de shadPS4 f952 (`src/shader_recompiler/resource.h:132`, 120 bytes). |
| `runtime_info` | `object` | Sí | Metadatos de compilación/ejecución del dispatch (`code_addr`, `subgroup_size`, `workgroup_size`, `user_data`). |
| `bindings` | `array<object>` | Sí | Lista de descriptores en set 0. Emparejados **exclusivamente** por `(guest_va, size_bytes, access, format)`, nunca por ordinal. |

Nota sobre enteros `uint32` / `uint64`: `JsonValue::as_u64` / `as_u32` aceptan tanto número JSON entero no negativo (`1487248128`) como cadena decimal o hexadecimal con prefijo `0x` (`"0x58a59b00"`).

---

## 1. Sección `push_data`

Corresponde al struct nativo `f952::PushData` (120 bytes, separado de `gcn_push_data` de 280 bytes):
- `0..15`: `float xoffset, yoffset, xscale, yscale`
- `16..79`: `uint32_t ud_regs[16]` (empaquetados en orden ascendente de bits según `ud_mask`, regla `Shader::Info::PushUd` en `info.h:175`)
- `80..119`: `uint8_t buf_offsets[40]` (residuo `< 256` por `buffer_slot < 40`)

| Clave | Alias aceptado | Tipo JSON | Obligatoria | Validación |
| --- | --- | --- | --- | --- |
| `size_bytes` | `size` | `uint32` | No (defecto `120`) | Debe cumplir `1 <= size_bytes <= 120` (y `<= 128`). |
| `ud_mask` | (también aceptado en `runtime_info.ud_mask`) | `uint32` (int o `"0x..."`) | Sí (en `push_data` o `runtime_info`) | Máscara de bits `<= 0xFFFF` de los 16 registros `user_data[0..15]` usados por el shader. |
| `ud_regs_offset` | — | `uint32` | No | Si aparece, debe ser exactamente `16`. |
| `buf_offsets_offset` | — | `uint32` | No | Si aparece, debe ser exactamente `80`. |

---

## 2. Sección `runtime_info`

| Clave | Tipo JSON | Obligatoria | Validación |
| --- | --- | --- | --- |
| `code_addr` | `uint64` (int o `"0x..."`) | No | Si aparece, se verifica contra `DispatchSnapshot::code_addr` del PM4 (p. ej. `"0x56e34800"` para `d00`). |
| `subgroup_size` | `uint32` | No | Si aparece, se verifica contra `subgroupSize` real del dispositivo (`32` en RTX 2080 Ti). |
| `workgroup_size` | `array<uint32>[3]` | No | Si aparece, debe tener exactamente 3 elementos (p. ej. `[64, 1, 1]`). |
| `user_data` | `array<uint32>[16]` | No | Si aparece, debe tener 16 dwords y coincidir exactamente con `DispatchSnapshot::user_data[0..15]`. |
| `ud_mask` | `uint32` | Condicional | Obligatoria aquí si no se proporcionó en `push_data.ud_mask`. |

---

## 3. Sección `bindings` (elementos del array)

Cada binding declarado en set 0 del SPIR-V debe existir en `bindings`, y cada entrada de `bindings` debe existir en set 0 del SPIR-V (sin descriptores huérfanos ni bindings duplicados).

| Clave | Alias aceptado | Tipo JSON | Obligatoria | Valores y validación |
| --- | --- | --- | --- | --- |
| `spirv_binding` | `binding` | `uint32` | Sí | Número de binding en `DescriptorSet 0`. Único. |
| `kind` | `descriptor_type`, `type` | `string` | Sí | Case-insensitive: `"storage_buffer"` (`"buffer"`, `"ssbo"`, `"guest_buffer"`), `"flatbuf"` (`"flat_buffer"`), `"sampled_image"` (`"texture"`, `"image_read"`), `"storage_image"` (`"image_write"`, `"rw_image"`), `"sampler"`. |
| `guest_va` | — | `uint64` (int o `"0x..."`) | Sí (excepto `sampler` y `flatbuf`, donde puede ser `0`/omitirse) | Dirección virtual guest exacta; debe ser `!= 0` para buffers/imágenes guest. |
| `size_bytes` | — | `uint64` | Sí (excepto `sampler` y `flatbuf`) | Tamaño lógico en bytes (`!= 0`). Para imágenes coincide con `pitch * padded_h * channels` o `width * height * channels`. |
| `access` | — | `string` | Sí | `"read"` (`"ro"`, `"readonly"`, `"read_only"`, `"sample"`, `"gather"`), `"write"` (`"wo"`, `"writeonly"`, `"write_only"`), `"read_write"` (`"rw"`, `"readwrite"`, `"storage"`). `sampled_image` exige `read`; `storage_image` prohíbe `read`. |
| `format` | — | `string` | Sí | Normalizado: `"raw"` (`"unformatted"`, `"ssbo"`, `"bytes"`, `"buffer"`), `"R8_UINT"` (`"r8ui"`, `"dfmt1_nfmt4"`), `"RG8_UINT"` (`"r8g8_uint"`, `"rg8ui"`, `"dfmt3_nfmt4"`), `"RGBA32_UINT"`, `"R32_UINT"`, `"R8_UNORM"`, `"RG8_UNORM"`, `"R32_SFLOAT"`, `"RGBA8_UNORM"`, `"RGBA8_UINT"`, `"sampler"` (`"none"`). |
| `buffer_slot` | `buf_offset_slot` | `uint32` | Sí (solo buffers y flatbuf) | Índice explícito y único en `PushData::buf_offsets[0..39]` (`< 40`). Sin fallback al orden del JSON; se rechaza si falta o está duplicado. |
| `prefer_native_view` | — | `bool` | No (defecto `false`) | Solo imágenes. Si es `true` con `ImageFormat=Unknown`, solicita vista nativa en lugar de ensanchada `RGBA32_UINT`. |
| `width` | — | `uint32` | No (imágenes) | Si aparece, se verifica contra el ancho de la imagen del banco. |
| `height` | — | `uint32` | No (imágenes) | Si aparece, se verifica contra el alto de la imagen del banco. |
| `pitch` | — | `uint32` | No (imágenes) | Si aparece, se verifica contra el pitch de la imagen del banco. |

---

## 4. Reglas de emparejamiento y verificación SPIR-V

1. **Emparejamiento no ordinal**: cada binding se busca en `BankResourceCatalog` únicamente por `(guest_va, size_bytes, access, format)`.
   - `0` coincidencias -> error fatal (`missing buffer/image binding`).
   - `> 1` coincidencias con respaldo físico distinto -> error fatal (`ambiguous buffer/image binding`).
   - Acceso incompatible (`write` sobre recurso solo lectura) -> error fatal.
2. **Verificación SPIR-V `OpTypeImage` antes de enlazar vistas**:
   - Exige `Dim=2D`, `Depth=0`, `Arrayed=0`, `MS=0` y concordancia `Sampled` (`1`=sampled, `2`=storage).
   - Exige `SampledType=u32` para imágenes `*_UINT` (previene `VUID-vkCmdDispatch-format-07753`).
   - `ImageFormat=Unknown (0)` + `u32` -> selecciona vista ensanchada `VK_FORMAT_R32G32B32A32_UINT` compatible con el banco (salvo `prefer_native_view=true`).
   - `ImageFormat=Rgba32ui (30)` -> exige vista ensanchada `VK_FORMAT_R32G32B32A32_UINT`.
   - `ImageFormat=R8ui (39)` / `Rg8ui (37)` -> exige vista nativa `VK_FORMAT_R8_UINT` / `VK_FORMAT_R8G8_UINT` (y rechaza si no coincide con el formato de la imagen del banco).
   - Cualquier otro formato explícito incompatible (p. ej. `R16 (14)`, `Rgba16Snorm (16)`, `Rg16Snorm (17)`) -> error fatal.

---

## 5. Ejemplo mínimo válido para `d00` (`generic-flip_001.me1cap`)

```json
{
  "push_data": {
    "size_bytes": 120,
    "ud_regs_offset": 16,
    "buf_offsets_offset": 80,
    "ud_mask": "0x0000"
  },
  "runtime_info": {
    "code_addr": "0x56e34800",
    "subgroup_size": 32,
    "workgroup_size": [64, 1, 1]
  },
  "bindings": [
    {"spirv_binding": 0, "kind": "storage_buffer", "guest_va": "0x4f200000", "size_bytes": 1152,     "access": "read",       "format": "raw",     "buffer_slot": 0},
    {"spirv_binding": 1, "kind": "storage_buffer", "guest_va": "0x58a59b00", "size_bytes": 146880,   "access": "read",       "format": "raw",     "buffer_slot": 1},
    {"spirv_binding": 2, "kind": "storage_buffer", "guest_va": "0x598f4640", "size_bytes": 73440,    "access": "read",       "format": "raw",     "buffer_slot": 2},
    {"spirv_binding": 3, "kind": "storage_buffer", "guest_va": "0x58a8f7c0", "size_bytes": 10024560, "access": "read",       "format": "raw",     "buffer_slot": 3},
    {"spirv_binding": 4, "kind": "storage_buffer", "guest_va": "0x5ae61000", "size_bytes": 128,      "access": "read",       "format": "raw",     "buffer_slot": 4},
    {"spirv_binding": 5, "kind": "storage_buffer", "guest_va": "0x58a59b00", "size_bytes": 146880,   "access": "read_write", "format": "raw",     "buffer_slot": 5},
    {"spirv_binding": 6, "kind": "sampled_image",  "guest_va": "0x56e3ae00", "size_bytes": 4700160,  "access": "read",       "format": "R8_UINT", "width": 2880, "height": 1632, "pitch": 2880},
    {"spirv_binding": 7, "kind": "storage_image",  "guest_va": "0x583a0700", "size_bytes": 4700160,  "access": "write",      "format": "R8_UINT", "width": 2880, "height": 1632, "pitch": 2880},
    {"spirv_binding": 8, "kind": "sampler",        "guest_va": 0,            "size_bytes": 0,        "access": "read",       "format": "sampler"}
  ]
}
```
