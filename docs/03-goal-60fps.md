# Objetivo de rendimiento: Legendary Edition a 60 fps

**Objetivo:** las tres campañas de *Mass Effect Legendary Edition* a **60 fps estables** en Switch 2.
ME1 es el primer hito; el presupuesto de abajo aplica a los tres porque comparten motor (UE3,
ver 684 / licensee 0xAB) y los mismos caminos de renderer.

## 1. Por qué 60 fps es razonable aquí (y dónde duele)

| Factor | Situación | Efecto |
|---|---|---|
| Motor | UE3, objetivo original 30 fps en PS4 base, 60 en modo rendimiento | contenido ligero para la GPU |
| CPU del objetivo | 8× Cortex-A78 @ ~1 GHz (Switch 2) | **la restricción real**: mismo orden que los 8× Jaguar @ 1,6 GHz de PS4, con IPC algo mayor y menos reloj |
| Código traducido | AOT a ARM64, sin JIT; sobrecoste esperado bajo (memoria TSO con LDAPR/STLR) | ~5–15 % frente a ejecución nativa |
| GPU del objetivo | Ampere (T239), 9 GB para juegos | sobra para 1080p si el renderer no abusa de pases |
| Experimento previo | `masseffect-nx` (ME 2007, X360 → Switch 1) corre a ~25 fps en hardware mucho menor | señal positiva: MELE es más exigente, pero Switch 2 también es mucho más consola |

**Conclusión:** 60 fps se defiende si el hilo principal (lógica+render) cabe en **16,6 ms** y la GPU
en **360 MB/frame** a 1080p. El riesgo no es el techo gráfico, es el **coste por frame en CPU**
del código traducido y del command processor.

## 2. Presupuesto por frame (objetivo, a validar en E7)

| Recurso | Presupuesto (16,6 ms) | Cómo se mide |
|---|---|---|
| Hilo principal (juego + command processor) | ≤ 11 ms | `PS4_GNM_LOG_LONG_FRAMES`, perfil propio del NRO |
| Encode Vulkan (hilo dedicado) | ≤ 3 ms | timestamps del backend |
| Present + swapchain | ≤ 1 ms | contadores del presenter |
| Margen | ≥ 1,6 ms | — |
| Ancho de banda GPU | ≤ 60 % de 68 GB/s (portátil) | contadores de OunceVK si los expone |

## 3. Matriz de resolución objetivo

| Modo | Resolución | fps objetivo | Notas |
|---|---|---|---|
| Dock | 1920×1080 | 60 | escala de resolución dinámica si el frame se pasa de 16,6 ms |
| Portátil | 1280×720 | 60 | mismo contenido, menos píxeles |
| Suelo aceptable | 1600×900 / 1152×648 | 45–60 | sólo si el CPU no llega: bajar resolución no arregla CPU |

**Regla:** si a 720p el frame sigue por encima de 16,6 ms, el cuello es CPU y hay que optimizar
código traducido (no resolución).

## 4. Palancas, en orden de coste/beneficio

1. **Caché de pipelines y shaders en SD** (PSO archive) — evita stutter; en `masseffect-nx` fue la queja principal (X2/R9).
2. **Persistencia de la caché de traducción GCN→SPIR-V** entre zonas.
3. **Prewarm por zona**: lista de pipelines de la primera visita, compilada en segundo plano.
4. **Streaming de `.xxx`/`.tfc` desde SD con caché LRU** en vez de precarga (menos picos).
5. **Resolución dinámica** y, si hace falta, upscale espacial (FSR1/MetalFX-like en Vulkan).
6. **Optimizaciones del lifter**: menos instrucciones por acceso (LDAPR/STLR ya es el caso), inline de shims calientes, evitar saltos de shim en llamadas internas.
7. **Reparto de hilos**: el command processor en su propio hilo desde el principio (decisión de diseño en E4, no un parche posterior).

## 5. Criterios de aceptación por juego

| Juego | Criterio de "hecho" |
|---|---|
| ME1 | 60 fps en Eden Prime + Ciudadela + combate con Mako, 1080p dock, con ≤ 1 % de frames > 16,6 ms |
| ME2 | 60 fps en Normandía + Omega + una misión de combate |
| ME3 | 60 fps en Ciudadela + Palaven + una batalla abierta (lo más cargado de la trilogía) |

Medición: HUD de frame times + captura de 60 s por zona, con la misma ruta de pad grabada
(`PS4_PAD_SCRIPT`-style) para que las comparaciones sean reproducibles.
