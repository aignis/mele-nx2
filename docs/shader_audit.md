# Auditoría de shaders del juego (compilar-solo)

Fuente: `GlobalShaderCache-Orbis.bin` + `RefShaderCache-Orbis.xxx` (extractor `tools/shader_audit/extract.py`, 62483 shaders únicos por (hash, longitud)). Compilador: `third_party/shadps4_shader` (`tools/shader_audit/shader_audit.cpp`).

**62283/62483 compilan (99.68%).** Sin los opcodes añadidos el 21-nov (SAVEEXEC/S_CMOV...): 62283/62483 (99.68%).

| etapa | shaders | compilan | fallan |
|---|---|---|---|
| CS | 14 | 14 | 0 |
| PS | 60586 | 60386 | 200 |
| VS | 1883 | 1883 | 0 |

## Opcodes no soportados (shaders afectados)

Ninguno: ningún shader dispara `LogMissingOpcode` ni un fallo de decodificación.

## Fallos

- 200 × `recompiler: export.cpp:N MaskFromExportFormat: Unreachable code! Unimplemented uncompressed export format N`

## Límites de la prueba

- Estado de ejecución sintético: registros Liverpool a cero, 16 SGPR de user data, memoria de invitado a ceros salvo un fetch shader de 8 atributos para los VS y, para los PS, 28 combinaciones de `SPI_PS_INPUT_ENA` y 2 de formato de exportación (se acepta si compila alguna). Mide que el flujo de instrucciones se traduce; no valida el resultado en pantalla.
- Los 200 PS que fallan piden un formato de exportación `ZERO` en un render target aunque se probaron 5 formatos (probablemente exportan a un MRT que el estado sintético no enlaza); no son opcodes.
- Tipos de etapa de la cabecera `OrbShdr`: 0 = PS, 1 = VS, 4 = CS (inferido por el contenido; no hay GS/HS/LS/ES en las cachés).
- Se validaron con `spirv-val --target-env vulkan1.3` 1.562 módulos (1 de cada 40 traducidos): 1.561 válidos; el inválido es un CS con `LocalSize 0 0 0` por el estado sintético.
