# P-C1 — Paquete de memoria huésped para el runtime ARM64

Autor y responsable: **Codex**, 2026-11-17. Desarrollo paralelo al runtime/QEMU de DeepSeek; registrado en `PLAN_ME1_SWITCH2_V4.md`. Implementado y verificado; integración del runtime pendiente (DeepSeek).

## Qué se entrega

`loader/cmd/imagepack` genera un directorio nuevo con `image.bin`, `tls.bin` y `manifest.json`. Usa el loader Go existente, ahora corregido para copiar tanto `PT_LOAD` como `PT_SCE_RELRO`, conservar BSS a cero y rechazar relocaciones o rangos inválidos.

La omisión anterior de RELRO dejaba sin copiar **3.785.008 bytes** de datos de ME1. Las relocaciones por sí solas no reponen los bytes restantes. La inclusión de RELRO coincide con las fuentes locales de referencia: `C:/src/shadPS4/src/core/module.cpp` (`PT_LOAD` y `PT_SCE_RELRO` en el mismo camino de carga) y `C:/src/PS4Recomp/pkg/elfloader/loader.go` (`isMappedProg`).

Se conserva la API `BuildImage()` para `loadercli`; ahora devuelve error en lugar de entregar silenciosamente una imagen parcial ante tablas truncadas, índices de símbolos inválidos, destinos fuera de memoria mapeada o tipos de relocación no implementados. El cargador también sigue bloques SELF cuando la correspondencia por tamaño es única; `imagepack` exige explícitamente el ELF canónico para evitar ambigüedades de contenedor.

## Generar y verificar

Desde `me1-sw2/loader` (usar una carpeta de salida nueva en cada generación):

```powershell
& 'C:\Program Files\Go\bin\go.exe' run ./cmd/imagepack -out ../out/codex-guest/mi-build ../out/ME1.canonical.elf
& 'C:\Program Files\Go\bin\go.exe' test ./...
& 'C:\Program Files\Go\bin\go.exe' vet ./...
```

Desde `me1-sw2`:

```powershell
python tools/verify_guest_package.py out/ME1.canonical.elf out/codex-guest/verified --report out/codex-guest/verified/verification.json
```

El verificador usa el lector Python independiente y reconstruye toda la imagen, revisa imports completos y metadatos TLS y compara los hashes. No utiliza `reloc_image.build`, que todavía conserva la omisión de RELRO en su implementación anterior.

El exportador publica el directorio después de escribir todos los archivos y rechaza sobrescribir uno existente. Los directorios temporales se crean junto al destino y se limpian si falla la generación.

## Contrato para DeepSeek

1. Verificar `format = me1-sw2.guest-image`, `version = 1`, los tamaños y los SHA-256. El paquete comprobado está en **`out/codex-guest/verified/`**. La primera prueba en `out/codex-guest/` es anterior al manifiesto final; usar la subcarpeta `verified`.
2. Reservar al menos `image.size` bytes y copiar `image.bin` en la base host que se vaya a poner en `x28`. El paquete **no** reserva pila, heap, TCB ni GuestContext. Si la pila empieza en `0x02f00000`, la reserva debe cubrir también esa dirección; no basta el tamaño mínimo de esta imagen.
3. Todas las direcciones son offsets huésped con base cero. `entry = 128` identifica `_fn_0x80` en el código traducido: no saltar al x86 original de `image.bin`. Los punteros a código siguen siendo direcciones huésped; el dispatcher del lifter debe mapearlas al ARM64 correspondiente.
4. Las relocaciones relativas (`8`) y a símbolos definidos (`1`, `6`, `7`) ya están aplicadas. Para símbolos propios: `R_X86_64_64` usa `S+A`; `GLOB_DAT` y `JUMP_SLOT` usan `S`. Los valores siguen la convención de direcciones huésped, no punteros host.
5. **Resolver todos los imports requeridos antes de ejecutar los caminos que los usan.** `imports[]` conserva NID, nombre completo con sufijos de librería/módulo, índice de símbolo, destino, tipo y addend firmado. `kind` distingue RELA/JUMPREL; `type` es la operación real. No escribir un puntero C host arbitrario en memoria huésped: usar la representación y los puentes que espera el lifter/HLE. El paquete no enlaza shims ni declara estos imports como resueltos.
6. `tls.bin` contiene solo la parte inicializada de TLS, con las relocaciones offline de esa región. Reservar `tls.memory_size`, copiar la plantilla y dejar el resto a cero por hilo, con `tls.alignment`. Si hay imports dentro de TLS, usar la región de la imagen después de resolverlos para preparar la plantilla efectiva. ME1 tiene plantilla de **0 bytes** y memoria TLS de **32 bytes**, alineada a **8**; un archivo vacío es correcto.
7. Crear TLS/TCB según el ABI del lifter (FS en `x27`, relativo a `x28`; puntero de contexto en `[x28+x27+0x70]`). `tls.vaddr` es la ubicación de la plantilla original, **no** una asignación de FS/TCB lista para ejecutar. El runtime debe preparar esa estructura y sus registros.
8. Conservar los permisos finales de `segments[]` como metadatos. La imagen plana incluye huecos a cero, pero no convierte esos huecos en segmentos válidos ni aplica protecciones de página.

## Resultado sobre el ME1 real

| Dato | Resultado verificado |
|---|---|
| Imagen | 41.420.360 bytes |
| Segmentos copiados | 3: dos PT_LOAD y un PT_SCE_RELRO |
| RELA / JUMPREL | 380.893 / 697 |
| Relativas aplicadas | 377.933 |
| Imports pendientes | 3.657 destinos: 2.960 RELA + 697 JUMPREL |
| TLS | 0 bytes inicializados, 32 bytes de memoria, alineación 8 |
| SHA-256 de imagen | `3ac399d430227bcbc0df319c123355a2c6d6cb8172b6f931986885b8c5b1c70c` |

La comparación Python ha validado **todos los bytes**, los imports y los metadatos. Las pruebas Go cubren RELRO, BSS, indirección SELF, TLS vacío/inicializado/relocado, NIDs con `+`/`-`, addends negativos, símbolos internos y rechazos de entradas inválidas. Esto completa la preparación offline de P-C1; todavía no prueba el arranque de ME1 en ARM64.
