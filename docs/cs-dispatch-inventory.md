# Inventario de dispatches compute y veredicto de traducción a SPIR-V

**Fecha:** 2026-11-19 · **Artefacto:** `out/gnm/frame.me1cap` · **Método:** walk del DCB +
`gcn_compile` (recompilador GCN→SPIR-V) · **Validación:** `spirv-val --target-env vulkan1.3`

## Pregunta que responde

> ¿Qué dispatches compute (CS) contiene el frame capturado, a qué shader apunta cada uno, y son
> traducibles con el recompilador GCN→SPIR-V extraído (`third_party/shadps4_shader`)?

## Correcciones que habilita este inventario

- `COMPUTE_PGM_LO` vive en el offset SH `0x20c` (índice de registro `0x2c00 + 0x20c`), no en
  `0x208` (que es `COMPUTE_NUM_THREAD_Y`). El replay leía `0x208` y por eso contaba 0 shaders CS.
  Corregido en `renderer/replay/me1_replay.cpp`.
- 6 de los 7 shaders emiten `OpGroupNonUniformAny` (voto de subgrupo) y necesitaban la capability
  `SpvCapabilityGroupNonUniformVote`, que el backend no declaraba. Añadida en
  `third_party/shadps4_shader/src/shader_recompiler/backend/spirv/emit_spirv.cpp`.

## (1) Tabla de dispatches — `frame.me1cap`

1 submit, 432 paquetes, DCB guest `0x40151000` + `0x220c` bytes. **18 `DISPATCH_DIRECT`**
(0 `DISPATCH_INDIRECT`), con el patrón 9+9: dos pasadas idénticas que difieren solo en
`COMPUTE_USER_DATA[0]`.

| # | offset | dims (x,y,z) | shader CS | user_data[0] | tamaño (B) | hash footer |
|--:|-------:|:------------:|-----------|-------------:|-----------:|------------:|
| 1  | 0x03fc | 90,51,1 | `0xbf34800` | `0x0bf3ae`  | 9484 | `0x53f1d333` |
| 2  | 0x0564 | 90,51,1 | `0xbf37d00` | `0x0c3b66`  | 5824 | `0x931fd64a` |
| 3  | 0x06ac | 3,1,1    | `0xbf39500` | `0xdb59b00` | 2024 | `0x50707da1` |
| 4  | 0x081c | 90,51,1 | `0xbf33900` | `0x0d4a07`  | 3708 | `0x6fda3731` |
| 5  | 0x0984 | 90,51,1 | `0xbf36e00` | `0x0d91bf`  | 3592 | `0x3216031a` |
| 6  | 0x0aec | 45,26,1 | `0xbf39e00` | `0x0d4a07`  | 3836 | `0x91e6c9d9` |
| 7  | 0x0c54 | 45,26,1 | `0x9c33000` | `0x0d91bf`  | 1764 | `0x93159b80` |
| 8  | 0x0dbc | 45,26,1 | `0xbf39e00` | `0x0d4a07`  | 3836 | `0x91e6c9d9` |
| 9  | 0x0f24 | 45,26,1 | `0x9c33000` | `0x0d91bf`  | 1764 | `0x93159b80` |
| 10 | 0x10c0 | 90,51,1 | `0xbf34800` | `0x0d4a07`  | 9484 | `0x53f1d333` |
| 11 | 0x122c | 90,51,1 | `0xbf37d00` | `0x0d91bf`  | 5824 | `0x931fd64a` |
| 12 | 0x1374 | 3,1,1    | `0xbf39500` | `0xf0bf400` | 2024 | `0x50707da1` |
| 13 | 0x14e4 | 90,51,1 | `0xbf33900` | `0x0ea060`  | 3708 | `0x6fda3731` |
| 14 | 0x164c | 90,51,1 | `0xbf36e00` | `0x0ee818`  | 3592 | `0x3216031a` |
| 15 | 0x17b4 | 45,26,1 | `0xbf39e00` | `0x0ea060`  | 3836 | `0x91e6c9d9` |
| 16 | 0x191c | 45,26,1 | `0x9c33000` | `0x0ee818`  | 1764 | `0x93159b80` |
| 17 | 0x1a84 | 45,26,1 | `0xbf39e00` | `0x0ea060`  | 3836 | `0x91e6c9d9` |
| 18 | 0x1bec | 45,26,1 | `0x9c33000` | `0x0ee818`  | 1764 | `0x93159b80` |

## (2) Shaders CS únicos (7)

| shader CS | tamaño (B) | hash footer | crc32 | voto subgrupo | veredicto |
|-----------|-----------:|------------:|------:|:-------------:|-----------|
| `0x9c33000` | 1764  | `0x93159b80` | `0xbc07fa26` | sí | traducible |
| `0xbf39500` | 2024  | `0x50707da1` | `0x24704fb9` | sí | traducible |
| `0xbf36e00` | 3592  | `0x3216031a` | `0xe740c5ba` | sí | traducible |
| `0xbf33900` | 3708  | `0x6fda3731` | `0x0930529a` | sí | traducible |
| `0xbf39e00` | 3836  | `0x91e6c9d9` | `0x07d797ff` | no  | traducible |
| `0xbf37d00` | 5824  | `0x931fd64a` | `0x57870028` | sí | traducible |
| `0xbf34800` | 9484  | `0x53f1d333` | `0xaea1d62b` | sí | traducible |

Los 7 tamaños coinciden con los esperados: 1.764, 2.024, 3.592, 3.708, 3.836, 5.824 y 9.484 B.

## (3) Veredicto por shader

Los 7 shaders **compilan** con `gcn_compile` (GCN_OK) contra
`third_party/shadps4_shader` y producen módulos SPIR-V 1.6 completos (sin `translation_failed`).
Tras añadir `SpvCapabilityGroupNonUniformVote`, los 7 módulos pasan
`spirv-val --target-env vulkan1.3`: **7/7 PASS**.

- `0xbf39e00` (3836 B) nunca emite voto de subgrupo; ya validaba sin la capability.
- Los otros 6 emiten `OpGroupNonUniformAny` (1–32 por shader) y antes fallaban únicamente por la
  capability ausente, no por el cuerpo del shader.

## (4) Discrepancias frente a los fixtures frame20 (`out/gnm/submit_*.pm4`)

Los 13 fixtures son capturas repetidas del mismo frame en 3 variantes:

- 7× de **8716 B / 432 paquetes / 18 dispatches** (`submit_002/003/005/006/007/009/011`), idéntico
  al DCB del snapshot.
- 4× de **5444 B / 277 paquetes / 9 dispatches** (`submit_001/004/008/010`): solo la primera mitad
  (offsets 0x03fc–0x0f24).
- 1× de **9796 B / 471 paquetes / 18 dispatches** (`submit_000`): preámbulo más largo, dispatches
  desplazados +0x438 (0x0834–0x2024).

Los 7 shaders CS son idénticos en snapshot y fixtures (mismas 7 direcciones, mismos tamaños y hash
de footer): ningún shader nuevo. Los DCB difieren byte a byte entre sí y contra el snapshot, pero
solo en punteros guest: por ejemplo `frame.me1cap` frente a `submit_002` difieren en una única
escritura de registro, `0x2c18` (`SPI_SHADER_USER_DATA_PS_12`): `0x3c92080` vs `0x3a0d480`. El flujo
compute (`COMPUTE_PGM_LO/HI`, `COMPUTE_USER_DATA`, `COMPUTE_NUM_THREAD`, dims) es idéntico.
