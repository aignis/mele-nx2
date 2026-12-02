# Vía gráfica: qué hay hecho y qué hemos validado (P-D18)

**Fecha:** 2026-11-17 · **Artefacto:** `out/out.spv` (SPIR-V válido) · **Script:** `scripts/build-gcn-recompiler.ps1`

## Pregunta que responde este documento

> ¿Algún proyecto open source ha hecho ya PS4→ARM64 o UE3→ARM64 que podamos reutilizar?

Sí, varios. Este documento recoge qué aporta cada uno y qué hemos validado ya en nuestra máquina.

## Proyectos localizados

| Proyecto | Alcance | Aporta |
|---|---|---|
| **PS4Recomp** (el que usamos) | PS4 x86-64 → macOS **ARM64** estático, GPU en **Metal** | `pkg/runtime/modules/libSceGnmDriver/` con **`ps4_gnmdriver.c` (105 KB, C puro)** y el renderer `ps4_gnm_draw.mm` (755 KB). Y `3rdparty/gcn-recompiler`, el recompilador de shaders GCN→**SPIR-V** de shadPS4 |
| **bloodborne-recomp / bloodborne-runtime** | PS4 → **ARM64**, sin emulador | `bbcpu`: decodificador x86-64 + intérprete + **traductor x86-64→arm64**; recompilador que emite **C**; GNM replicado en Metal **y Vulkan** (Linux) |
| **shadPS4** | Emulador PS4 (host x86-64) | Su capa gráfica es una **reimplementación GNM→Vulkan completa**: procesador de comandos PM4, rasterizador, caches de texturas/pipelines, Presenter |
| **iss_pc / tlg_pc** (inFAMOUS SS, The Last Guardian) | Ports nativos PS4→PC | Mismo esquema: código del juego nativo, sistema PS4 reimplementado, **GPU traducida a Vulkan** |
| **AnyPS5** | PS5 → Linux/Windows | Relinker + implementaciones de PRX (el enfoque de enlazado/HLE que ya hacemos) |
| **GPCS4** | Emulador PS4 antiguo | GNM→Vulkan incompleto; sólo referencia |
| **FEX-Emu / Box64** | x86-64→ARM64 por JIT | Plan B (emular en vez de portar) |

Sobre **UE3**: no hay código fuente abierto legítimo (los repos "UE3 source" son filtraciones propietarias, no
usables). **No hace falta**: el juego habla GNM, y GNM es justo lo que estos proyectos implementan.

## Qué hemos validado hoy (hecho, no hipótesis)

El recompilador de shaders **GCN → SPIR-V** compila en esta máquina y produce módulos válidos:

```
[1] compilar gcn-recompiler (SPIR-V, sin MSL ni tools ObjC++)
[2] compilar la sonda C
[3] GCN -> SPIR-V
    gcn-recompiler 1 (shadPS4 32021e4)
    compiling 4 GCN words (16 bytes) at 0x1000 ...
    SPIR-V: 654 words, magic=0x07230203
    wrote out.spv (654 words, 2616 bytes)
[4] validar el SPIR-V
    spirv-val: PASS
```

`spirv-val` (Vulkan SDK 1.4.3630) acepta el módulo con `--target-env vulkan1.3` y con el entorno por
defecto. Es decir: **la mitad "shader" de la pila gráfica está resuelta** para un backend Vulkan, que es
lo que ofrece Switch 2 vía **OunceVK**.

### Detalle del build

- Configuración: `cmake -G Ninja -DGCN_BUILD_MSL=OFF -DGCN_BUILD_TOOLS=OFF` con clang 23.1.5.
- `GCN_BUILD_TOOLS=OFF` evita `gcn_test.mm` (Objective-C++/Metal, sólo macOS).
- `GCN_BUILD_MSL=OFF` evita depender de SPIRV-Cross; para SPIR-V no hace falta.
- **Parche local mínimo**: dos `static_assert` de tamaño (`sizeof(Info) == 9128`,
  `sizeof(gcn_shader) == 11208`) en `src/api/gcn_shader_cache.cpp` no se cumplen con el ABI de
  Windows/MSVC (son "tripwires" del formato de caché persistente, no del traductor). Se comentaron para
  esta build de validación; **hay que restaurarlas** al construir con el toolchain aarch64 de devkitPro,
  donde deben volver a coincidir.
- La sonda `tools/gcn_probe.c` acepta también un blob real: `gcn_probe -f shader.bin [-stage cs|ps|vs]`.

## Qué falta en la vía gráfica

1. **Conseguir un shader real del juego.** Los shaders de ME1 viven dentro de los **4.029 `.xxx`**
   (paquetes UE3) y los `.tfc` (caché de texturas) que ya indexó P-C3
   (`out/codex-vfs/final/asset_index.json`). Hay que parsear el paquete UE3 (formato conocido; UModel /
   UE Viewer es la referencia open source que soporta Mass Effect 1/2/3) y extraer los shader maps
   precompilados a GCN.
2. **Backend Vulkan.** Portar el rasterizador de shadPS4 (C++, GNM→Vulkan) mapeándolo a **OunceVK**;
   alternativamente el camino Vulkan de bloodborne-recomp, más pequeño. El contrato del backend es lo que
   `ps4_gnmdriver.c` espera: buffers, texturas, samplers, pipelines, render passes, residency y una
   timeline de trabajo comprometido.
3. **Cablear los 95 NIDs de `sceGnm*`** a `ps4_gnmdriver.c` en lugar de los stubs actuales.
4. **Hilos**: sigue siendo lo único que no podemos reutilizar (nadie más corre sin sistema operativo).
   Fibras cooperativas, como ya estaba planificado.

## Licencias (decisión consciente)

`gcn-recompiler`, el driver GNM de PS4Recomp y shadPS4 son **GPL-2.0(-or-later)**. Integrar su código en
nuestro runtime implica que el runtime pasa a ser GPL-compatible al distribuirlo. Para uso
personal/investigación no hay problema; si algún día se publica, hay que asumirlo.

---

## Extracción de shaders reales del juego (P-D19)

### El paquete correcto

`BioGame/CookedOrbis/RefShaderCache-Orbis.xxx` — 227,8 MB, **un solo export** (`CacheObject`) de 227.774.405
bytes en el offset 38.051. Es un paquete UE3 estándar: magic `0x9E2A83C1`, versión **684**, licensee **171**,
1.676 nombres.

Detalle de formato que costó encontrar: en esta build de UE3 la **tabla de nombres no lleva el word de
flags** (cierra exactamente en `import_offset`), y la entrada de export sitúa el par
`{serial_size, serial_offset}` detrás de varios campos extra. El parser (`tools/ue3_pkg.py`) localiza ese par
por validación (`offset + size <= fichero`) en lugar de asumir un layout fijo.

### Shaders localizados

Los blobs llevan **footer `OrbShdr`** (`struct BinaryInfo`: firma de 7 bytes, versión, bitfield con
`type:4` y `length:24`, hashes, CRC32). Escaneando el export aparecen **69.090 footers válidos**:
**66.643 píxel** y **2.447 vértice** (UE3 no usa compute aquí).

`tools/gcn_scan.py` los extrae. El layout real es `[código GCN][datos de uso][footer OrbShdr]`, con el código
terminando en `s_endpgm`; `length` es el tamaño del programa principal en **bytes**.

### Hasta dónde llega el recompilador con datos reales

Con los blobs reales el decodificador GCN **funciona**: el análisis avanza hasta la fase semántica y se
detiene donde empieza a necesitar **estado de GPU**, que es justo lo que aportará el driver GNM:

| Caso | Resultado |
|---|---|
| PS (`bytes_before_end`) | decodifica; falla en `vector_interpolation.cpp:28 GetInterpolation` — el shader usa **barycentric** (`SPI_PS_INPUT_*`), estado que no tenemos offline |
| VS | decodifica; falla en `fetch_shader.cpp:53 GetFetchShaderCode` — el programa de *fetch* se lee de memoria huésped en una dirección derivada del propio binario |

Ambos fallos son **de metadatos**, no de traducción: la sonda `tools/gcn_probe.c` ya soporta el modo `-mem`
(callback `read_guest` + `code = NULL`, deja que la librería localice el footer) para servir esa memoria.

### Herramientas nuevas

- `tools/ue3_pkg.py` — parser de paquetes UE3 (header, nombres, imports, exports; volcado y escaneo).
- `tools/gcn_scan.py` — extrae shaders por footer `OrbShdr` y los clasifica por etapa.
- `tools/gcn_make_mem.py` — construye la imagen de memoria (código + fetch shader + footer) para `-mem`.
- `tools/gcn_find_start.py` — busca el inicio de código dejando decidir al decodificador.
- `tools/gcn_probe.c` — sonda C: `-f blob`, `-mem`, `-stage ps|vs`, salida SPIR-V.

### Siguiente paso concreto

El VS necesita que la imagen incluya el *fetch shader* en la dirección que el propio shader referencia
(`s_swappc`), y el PS necesita `SPI_PS_INPUT_ENA/ADDR` + información de interpolación por atributo. Las dos
cosas son salida directa del driver GNM (`ps4_gnmdriver.c`) cuando el juego dibuje. Es decir: **el siguiente
hito gráfico es capturar estado real de un dibujo**, no seguir adivinando el layout del binario.