# E2 — cobertura del código de ME1 con el lifter de PS4Recomp

**Fecha:** 2026-11-17 · **Herramienta:** `ps4-recomp` (PS4Recomp, compilado en Windows tras un parche de portabilidad de 3 líneas)
**Entrada:** `out/ME1.canonical.elf` (45,76 MB, 47.983.448 B) · **Salida completa en 15 s**

## Resultado: 99,61 % del código es levantable

| Métrica | Valor |
|---|---|
| Semillas de CFG | 43.128 |
| Funciones desde unwind data | **69.574** (la build LTCG trae `.eh_frame` completo: descubrimiento casi perfecto) |
| Funciones alcanzables | **69.710** |
| Instrucciones desensambladas | **6.495.094** |
| Opcodes distintos | 315 |
| **Soportadas por el lifter** | **6.469.700 (99,61 %)** |
| **No soportadas** | **25.394 (0,39 %)** en **108 opcodes** |
| Hits del tope de decodificación | 1 (`fn_b3f130`, 131.072 instrucciones) |
| Paradas privilegiadas | 3 |
| Syscalls en el CFG alcanzable | **0** (nada de `syscall`/`sysenter`: todo va por stubs de libkernel) |

Esto es mucho mejor de lo que el plan asumía: el riesgo "código LTCG irreconstruible" **queda descartado**.
La build entera se analiza en 7,5 s y se emite en otros 7,5 s.

## Los 0,39 % que falta (lista de trabajo acotada)

| # | Opcode | Ocurrencias | Grupo |
|---|---|---|---|
| 1 | `BEXTR` | 5.692 | BMI1 |
| 2 | `VCMPSS` | 2.921 | AVX escalar |
| 3 | `BLSI` | 2.134 | BMI1 |
| 4 | `ANDN` | 1.882 | BMI1 |
| 5 | `MFENCE` | 1.528 | barrera de memoria |
| 6 | `VMOVLHPS` | 1.058 | AVX |
| 7 | `VPSHUFD` | 971 | AVX |
| 8 | `VXORPD` | 758 | AVX |
| 9 | `VPADDD` | 728 | AVX |
| 10 | `VPMOVZXBW` | 575 | AVX |
| … | (hasta 108) | | mayoría AVX/SSE con prefijo VEX |

Implementar los 20 primeros cubre ~85 % de lo que falta; los cuatro BMI1 (`BEXTR`, `BLSI`, `ANDN`, y `BZHI` si aparece) y `MFENCE` (que en ARM64 es `dmb ish`) son mecánicos.

## Superficie HLE que necesita el lifter (distinta de la del renderer)

| Concepto | Valor |
|---|---|
| Imports únicos | **701** |
| Resueltos como shims del host | 485 |
| PRX enlazados | 0 |
| **Sin resolver** | **215** en 12 librerías |
| — `libc` | **154 símbolos** (3.107 relocaciones) |
| — `libSceFios2` | 28 (29) · `libSceHttp` 9 · `libSceNpToolkit2` 5 · `libSceNpTus` 4 · `libkernel` 4 · `libSceNet` 3 · `libSceJson2` 2 · `NpManager` 2 · `libScePosix` 2 · `libSceVideoOut` 1 · `libSceVoice` 1 |
| Base de nombres NID | 210 de 215 mapeados |
| Llamadas que caen al stub de abort | **212 llamadas** + 2.958 datos (GLOB_DAT/R_64) |
| Imports de datos críticos | `Need_sceLibc`, `_Stderr`, `_Stdout`, `sceFiosIOFilterPsarcDearchiver`, `malloc`/`free` |

**Consecuencia:** el lifter ya genera código para el 99,6 % de ME1, pero si en ejecución toca uno de esos 215 símbolos, salta al *abort stub*. La lista es corta y es exactamente el trabajo de HLE del proyecto (y coincide con lo que falló en E1/shadPS4: mspace de libc, Json2, guards de C++).

## Oportunidades inmediatas

1. **Emisión reproducible**: `ps4-recomp build <elf> -o out/lift -compile=false` → 1.054 ficheros (465 `.s` = 904,9 MB de ARM64, 589 `.c`), `build.ninja` incluido.
2. **Arreglar el tope de decodificación** de `fn_b3f130` (probable mala interpretación de jump table): 1 función, pero con 131k instrucciones podría ocultar código real.
3. **Añadir los 108 opcodes** al lifter (trabajo mecánico, en `pkg/lifter`, con el difftest como red).
4. **Portabilidad**: el repo necesita el parche de `pkg/cli/buildcancel.go` (Setpgid/Kill) para compilar fuera de POSIX — ya aplicado en local, pendiente de PR upstream.
