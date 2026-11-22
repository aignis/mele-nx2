# M1: presupuesto y medicion de la cache existente

Se reutilizan GuestTextureCache/reserve/retire, SampledTex y WorkScope. No hay una segunda cache.
Se considero TextureCache::RunGarbageCollector/PageManager de shadPS4; su integracion completa
pertenece al experimento de E3. Este corte configura y mide la cache existente del replay,
que mantiene su deuda de sustitucion (#296), sin nuevas heuristicas de escenas.

Configuracion: ME1_TEXTURE_CACHE_MIB; en Switch, sdmc:/me1/texture-cache-mib.txt.
Entero 0..4096 MiB; defecto16, conservado. Cero desactiva retencion. Entrada invalida
se rechaza. El presupuesto suma imagen Vulkan y capacidad del snapshot host retenidos;
las texturas usadas por el job no se expulsan. Los transitorios necesarios pueden superarlo.

| MiB | Aciertos calientes | Subidas | Bytes subidos | Reservas/liberaciones GPU | Retenido B | Pico GPU B | Pared mediana ms | CPU hilo ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | 852 | 1577774304 | 900/900 | 0 | 79119360 | 577.422 | 421.875 |
| 16 | 12 | 840 | 1574628576 | 888/888 | 16777216 | 79119360 | 577.631 | 445.312 |
| 64 | 12 | 840 | 1574628576 | 888/888 | 66467904 | 79119360 | 579.915 | 437.500 |
| 256 | 804 | 48 | 12583008 | 72/72 | 229251136 | 118868992 | 54.374 | 46.875 |

Los acumulados corresponden a 24 jobs calientes alternando 1686/2268, tras dos frios y
cuatro de calentamiento. Se verifican 26 PPM completos por presupuesto, hashes presentados,
recreacion de contexto y liberacion total. Antes se conservan los 16 hashes de regresion.
Cero traducciones durante los bancos con paquete propio del build actual. La ampliacion a
256 usa el mismo ejecutable/paquete y verifica sus hashes antes de reutilizar la generacion.

Los 256 MiB permiten retener el conjunto, con 229.251.136 B al final; GPU=114.674.176 B,
snapshots=114.576.960 B. No se convierte en defecto ni recomendacion de consola.
Las medianas PC no acreditan FPS ni ganancia del juego en Switch; la carga externa no
estuvo controlada. No hubo FTP. Las referencias visuales siguen siendo un replay incompleto.

Memoria viva y acumulados son distintos: gpu_allocated-gpu_freed=gpu_live. Tras cada job,
resident=gpu_live+source_live; staging y transitorios ya estan liberados. Tras clear explicito,
todos valen cero y el numero de reservas iguala liberaciones. Los contadores incluyen dummy
sampled y staging, excluyen RT, compute, pipelines, memoria interna del driver y heap total.
gpu_peak es exacto para esos objetos; peak es observado y suma ademas capacidades host
muestreadas. No incluye scratch interno del detiler ni overhead del allocator. Evictions
incluye eliminaciones por presupuesto, invalidacion de contenido e inactividad.

WorkScope atribuye intervalos exclusivos al hilo worker, con CPU y pared acumulados
en RAM con DIAG OFF; dump al salir usa lift_perf_dump. Los intentos fallidos se cuentan.
El reloj CPU Switch consulta ThreadTickCount y marca cpu_invalid si no esta disponible.
La comprobacion RAM usa valores sinteticos >4GiB sin reservarlos; comprueba ausencia de
I/O antes del dump. El banco PC verifica que las 11 fases suman exactamente sus totales.
Los 30 jobs medidos no hacen readback: las imagenes se obtienen despues y los totales de
liberacion incluyen esos jobs de verificacion. No se mide tiempo GPU ni CPU de otros hilos.

Comandos desde out/wt-job-memory (reconstruccion PC: powershell -ExecutionPolicy Bypass -File scripts/build-me1-replay.ps1; usar su out/me1-replay/me1_replay.exe o el artefacto fijado abajo):

    python scripts/check_texture_budget_pc.py --data-root ../.. --binary ../m1-budget-final-v2/me1_replay.exe --out ../m1-budget-final-v2
    python scripts/check_texture_budget_pc.py --data-root ../.. --binary ../m1-budget-final-v2/me1_replay.exe --out ../m1-budget-final-v2 --budgets 256 --reuse
    wsl bash /mnt/v/masseffect/me1-sw2/out/wt-job-memory/scripts/check_m1_switch.sh /mnt/v/masseffect/me1-sw2/out/m1-budget-final-v2/switch

Fuentes/blobs normalizados, hashes binarios y logs en m1-budget-results.json; medidas
completas en out/m1-budget-final-v2/results.json. El primer intento queda en out/m1-budget-final:
las medidas de 0 MiB eran validas, pero la linea final se intercalo con stderr y el parser
no pudo verificarla. Se corrigio flush solo en la salida PC y se repitio en directorio nuevo.

Estado: implementado y comprobado localmente, pendiente revision independiente y consola.
No cierra F1/F4 ni memoria/alias/compute generales. Fallo real flip896 aun sin corroborar;
no se atribuye a las listas de flip2268 ni a este presupuesto.

PNG sin perdida, convertidas de los readbacks existentes (sin ejecucion grafica
adicional). Manifiesto m1-png-manifest.json fija PPM/PNG, RGB identico, revisiones
431b475/0deedb7 y prueba origen. Dos escenas, capturas1686/2268:

| MiB | Escena1686 | Escena2268 |
| --- | --- | --- |
| 0 | [PNG](../../m1-budget-final-v2/budget-0-0-presented.png) | [PNG](../../m1-budget-final-v2/budget-0-1-presented.png) |
| 16 | [PNG](../../m1-budget-final-v2/budget-16-0-presented.png) | [PNG](../../m1-budget-final-v2/budget-16-1-presented.png) |
| 64 | [PNG](../../m1-budget-final-v2/budget-64-0-presented.png) | [PNG](../../m1-budget-final-v2/budget-64-1-presented.png) |
| 256 | [PNG](../../m1-budget-final-v2/budget-256-0-presented.png) | [PNG](../../m1-budget-final-v2/budget-256-1-presented.png) |
