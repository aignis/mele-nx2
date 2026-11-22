# E3: primer corte de memoria no identidad (2026-11-22)

Base 773007b845938b98fb78c17697d8f669c93bf5c9, rama e3/upstream-switch-experiment, worktree out/wt-e3-vcore. Checkpoint E1 433e4c5 incorporado como 5517630. No se modifica C:/src/shadPS4, los worktrees de E1, dist ni candidatos. TLS/join aparcado con hallazgos solo estaticos en out/e3-thread-contracts/CHECKPOINT.txt del workspace principal.

## Capacidad acreditada y reutilizacion

Se amplia GuestMemory ya existente en renderer/offscreen; conserva Map, Translate, callbacks y propiedad compartida de backing. Translate exige un unico respaldo contiguo. Read/Write validan todos los segmentos antes de copiar y permiten atravesar rangos guest contiguos con respaldos host separados. Se rechazan huecos, cero, overflow y solapamiento de mapas. El banco verifica sentinels, igualdad de bytes del mismo run, alias CPU de dos direcciones al mismo backing y propiedad tras soltar los shared_ptr externos. El control con el header de 773007b falla en el primer Write cruzado; es un limite previo del adaptador, no un defecto demostrado de upstream.

PC adaptado PASS (exit 0); baseline rechaza cruce (exit 1 esperado). Resultados, comandos, hashes de fuentes y binarios en out/e3-memory/results.json. Se compilo ademas el banco a objeto AArch64 a78c; no se ejecuto ese objeto. NRO de memoria y ELF pasan check_nro; no se han ejecutado en Switch ni transferido. El NRO es una prueba CPU de memoria, NO el backend GPU. Escribe sdmc:/ME1-UPSTREAM-MEMORY.txt y sdmc:/ME1-UPSTREAM-MEMORY-error.txt; declara video_core_submit=0. Reutiliza fsdevMountSdmc/freopen y build/patch/check del probe CAPS de E1, sin consoleInit.

## Comandos desde este worktree

    python scripts/test_upstream_guest_memory.py --out out/e3-memory
    wsl /opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++ -std=gnu++23 -O2 -D__SWITCH__ -mcpu=cortex-a78c+crypto -mtp=soft -fPIE -c /mnt/v/masseffect/me1-sw2/out/wt-e3-vcore/tests/upstream/guest_memory.cpp -o /mnt/v/masseffect/me1-sw2/out/wt-e3-vcore/out/e3-memory/guest_memory-a78c.o
    wsl bash /mnt/v/masseffect/me1-sw2/out/wt-e3-vcore/scripts/build_upstream_memory.sh /mnt/v/masseffect/me1-sw2/out/wt-e3-vcore/out/e3-memory/nro

Artefactos: out/e3-memory/nro/ME1-UPSTREAM-MEMORY.nro y ME1-UPSTREAM-MEMORY-patched.elf. Hashes en docs/upstream-memory-first-cut.json y out/e3-memory/nro/hashes.txt. Primer intento del script tenia CRLF y fallo antes de compilar; se corrigio a LF y el comando final completo pasa. Una compilacion manual PC anterior apunto a un directorio ausente; corregido antes de ejecutar los bancos.

## Contrato, coste y limites

No hay cambios de cache, parser PM4, scheduler ni algoritmo GPU. Este helper NO se ha conectado a Liverpool/MemoryManager ni habilita el submit que E1 dejo bloqueado. No acredita draw, dispatch, coherencia GPU, alias buffer/imagen, WAIT ni CPU multihilo. Los rangos deben permanecer estables durante cada acceso; no hay locking, unmap ni generaciones. Como memcpy, el buffer host de entrada/salida no puede solaparse con los segmentos transferidos. No ofrece atomicidad frente a otros hilos: validacion previa evita escrituras parciales por huecos, no observacion concurrente.

Coste actual: por acceso se crea vector de spans, con busqueda lineal por segmento (O(rangos * segmentos)) y una copia de cada byte; mapa conserva shared_ptr. Es un adaptador de prueba, sin medida de rendimiento representativa y sin justificarlo como ruta final. Evitar usarlo como nueva cache. La infraestructura upstream considerada es Core::MemoryManager::CopySparseMemory/TryWriteBacking, con tabla BackingPages y algoritmo de caches existente. CopySparseMemory ya traduce paginas, pero rellena huecos con cero: no trasladar ese comportamiento al lector estricto de capturas sin declarar y probar su contrato.

## Siguiente corte de integracion

El mapa independiente out/e2-upstream-adapters/REPORT.md y sources.json del workspace principal debe guiar la adaptacion. Upstream 9ac8b23bdc0f278d5b41ae5b0181cf142deba0f9 tiene cambios locales; cada archivo/objeto debe fijarse por hash. Reutilizar MemoryManager/PageManager/BufferCache/TextureCache, manteniendo claves en dominio guest. No convertir direcciones enteras de recursos en punteros host globalmente.

Puntos comprobados: pm4_cmds.h Address mezcla tipos puntero y VAddr (DMA, fences, indirectos, semaforos); regs_shader.h Address/GetParams y SRT necesitan longitud valida; Buffer::Copy hace memcpy desde puntero convertido; Liverpool escribe WRITE_DATA directamente. Un cambio solo en LoadCapture o Address<T> sin tamano dejaria accesos sin validar y romperia claves guest. Adaptar por acceso con tamano y modo, y conservar algoritmos upstream; no reubicar paquetes ni reconocer shaders.

Antes de submit real: conectar backing/coherencia y estos accesos, completar ownership y errores del worker, obtener capacidades OunceVK reales (incluidos sparse/BDA/colas), cerrar compilacion/enlace AArch64. El preflight de E1 no acredita enlace; el primer error Liverpool pasa por Boost.Asio/socket_ops. Revisar logs completos, no sustituir Kernel/VideoOut por stubs de exito. La excepcion PC historica 0xc0000005 anterior a primer UPSTREAM_MAP sigue sin causa demostrada. Este corte no la diagnostica ni la reproduce.

Tras adaptacion: submit original retenido hasta finalizacion y controles por operacion con oraculos CPU/sentinels/igualdad fuente-destino del mismo run, negativos y consumo de recursos. Hashes F3.2/replay son regresiones correlacionadas. Validacion independiente pendiente antes de integrar; E1 mantiene integracion al runtime principal.
