# GPU no sparse: BDA funcional y GCN original (E3, 2026-11-22)

Base ea9d1a1; rama e3/upstream-switch-experiment, raiz comprobada V:/masseffect/me1-sw2/out/wt-e3-vcore. Solo se escriben fuentes/scripts/documentacion propios y outputs de este worktree. Runtime principal, worktrees de E1, checkout externo y candidatos se conservan. c0ad00d y ea9d1a1 siguen como regresiones historicas con sus limites.

## Resultado vigente

Actualizacion Switch posterior al corte PC: ambos NRO v4 ejecutados; evidencia y limites en docs/switch-gpu-results.json y seccion final. Las menciones sin ejecucion/transferencia mas abajo describen el checkpoint de preparacion historico.

PC RTX 2080 Ti: tres positivos y cinco negativos pasan con VK_LAYER_KHRONOS_validation y validacion de sincronizacion activas, cero errores. Verificador independiente en scripts/verify_nonsparse_gpu.py; comandos, entorno, SHA-256, resultados y logs en out/e3-gpu-verification-final-v4-entropy/results.json. Tanto BDA como GCN declaran dominio guest de 32 bits, paginas de 16 KiB y buffers normales sin sparse. Los NRO v4 pasan check_nro junto con sus ELF, pero NO se han ejecutado en Switch ni transferido.

El banco BDA es un shader sintetico de contrato. El otro ejecuta el CS GCN original de seq96, traducido desde 64 bytes inmutables, con su grid capturado 32640,1,1 y workgroup 64,1,1; copia completa de 8355840 bytes. La constante de 1152 bytes procede de la captura; el origen de 8355840 bytes es entrada CPU controlada, primero patron periodico y despues SHAKE256. El destino empieza como sentinel. No se acredita el productor draw82 ni fuente producida por draw vivo, imagen final, Rasterizer o backend completo.

## Reutilizacion y coherencia de revision

Fuente shadPS4 f952ac205b8b31f52e47c37a15e0b22b9558f2aa congelada en out/e3-nonsparse-source/coherent, manifiesto por archivo en source-manifest.json. Se reutiliza UniqueBuffer/MemoryUsage de su buffer.cpp, con vmaCreateBuffer normal, flags y politica de VMA originales. Se compila vk_common.cpp de esa misma revision con VMA desde cabecera. No se enlaza ningun objeto de video_core/Shader::Info/RuntimeInfo moderno.

La compilacion offline GCN usa 69 unidades: las 64 del recompiler historico (una derivada con frontera SRT explicita), pixel_format, number_utils, decoder y dos adaptadores/main de ensayo. Todos los tipos internos proceden de f952 y ven el mismo header de dominio. Se usan las bibliotecas externas locales Sirit/fmt/spdlog/xxhash/Zydis/Zycore con sus cabeceras compatibles y hashes medidos; NO se declara reconstruccion de los submodulos originales ni build integro de shadPS4. compile-results.json y results.json fijan cada fuente/objeto/rsp y el enlace.

Adaptaciones offline explicitas: configuracion fija IsDumpShaders=false e IsDirectMemoryAccessEnabled=false, usando esas opciones existentes; log a stderr y nombre de hilo diagnostico; asserts fallan con excepcion en este proceso aislado. ReadUdReg que necesitara puntero guest indirecto rechaza; GenerateSrtProgram rechaza roots SRT en lugar de instalar el manejador upstream que sustituye accesos fallidos por ceros. El pase de flattening para el caso inline permanece. Ademas se comprueba que el IR resultante no contiene ReadConst: DMA=false no puede ocultar una lectura guest dinamica en este banco. No hay HLE compute, reconocimiento de shader/copia ni sustitucion por clear/copy Vulkan. El diff acotado de memoria esta en out/e3-gcn-f952-full/bounded-inline-compiler.patch. SRT/dinamicos quedan sin validar y sin soporte en esta frontera.

El main GPU es un adaptador temporal de plataforma de prueba: cola/fence Vulkan, descriptores y pipeline de compute estandar. Todavia NO instancia Instance/Scheduler/Rasterizer/BufferCache completos. Se consideran sus consumidores f952 en el preflight coherente previo; su conexion exige completar memoria/plataforma y guard de dominio. Este banco no es una cache nueva ni reemplazo del renderer. El parser Liverpool de c0ad00d pertenece a otro corte/revision y no se enlaza mezclando layouts.

## Compiladores y perfil

Clang-cl 23.1.5, target x86_64-pc-windows-msvc, commit LLVM 392dfff97d29b59d77e5cac6d4b6ef2585fe7117; devkitA64 GCC 15.2.0, cortex-a78c+crypto, mtp=soft, PIE. Versiones completas, glslc y SPIRV-Tools en out/e3-gpu-final-metadata/compiler-versions.json. El shader sintetico BDA usa glslc --target-env=vulkan1.2 -O y defines de dominio 32/pagebits14 obtenidos del header compartido. El GCN usa traductor/emisor SPIR-V f952, SPIR-V 1.6, subgroup32, workgroup64x1x1, needs_buffer_offsets=false y ruta de tres SSBO guest inline, offset descriptor cero. El dispositivo comprueba subgroup32 antes de ejecutar.

Raw GCN SHA-256 79c8da4b17e864dce55e1e842e51aca77e65af6bb384a1642515717d898e1c60; XXH3 de codigo 0x54e20d6f172cb66d; SPIR-V SHA-256 98141aef8a2030cda62907884f2e634117a40121dfc39549f548b26c75f397d0. Request, constante y transcript de dimensiones se fijan por hash. Se compara tambien que las tres direcciones/tamanos/escrituras exportadas coinciden con seq96-dispatch.json. Esto valida esos campos utilizados del registro serializado, no equivalencia de todos los layouts/registros entre revisiones.

El perfil conservador deja flags FP32 no habilitadas y el emisor escribe dos avisos de denormales/preservacion. Esos avisos reflejan el perfil del banco, no demuestran una carencia de hardware. La inspeccion SPIR-V no encuentra aritmetica OpF del CS; se acredita copia de bits, incluida fuente SHAKE, no semantica FP general. Ambos modulos pasan spirv-val (BDA Vulkan1.2, GCN Vulkan1.3), con comandos guardados en spirv-validation.json.

Defecto detectado y corregido antes de la entrega: los prototipos GCN v1/v2 no habilitaban features de 8/16 bits que el SPIR-V declara incluso para aliases de buffers. No usar sus PASS de bytes o NRO como evidencia de Vulkan valido. El v4 consulta y habilita shaderInt64, shaderInt16, shaderInt8, storageBuffer8BitAccess y storageBuffer16BitAccess, ademas de BDA, o falla nombrando el requisito. No se habilita sparse. Se selecciona una cola con graphics+compute. La validacion Vulkan/sync final tiene cero errores; las variantes previas permanecen solo como diagnostico. La primera compilacion del callback diagnostico uso tipos C donde Vulkan-Hpp exige tipos vk::; se corrigio antes de los builds finales.

## BDA: tabla, dominio y oraculo

Tabla de 262144 entradas uint64 (2097152 bytes); bitmap de 32768 bytes; ring de faults de 65536 bytes. Misma CACHING_PAGEBITS/CACHING_NUMPAGES de f952 adaptadas al dominio declarado, sin direcciones host=guest. Dos paginas guest, primera [0,16384) y ultima [0xffffc000,2^32), tienen backing CPU y regiones GPU reales; la tabla apunta a dos mitades distintas de un buffer normal subido desde GuestMemory. Se verifican tabla completa, bitmap/ring y transferencia; todos empiezan inicializados.

Nueve invocaciones de shader: primera/ultima palabra de primera y ultima pagina devuelven los cuatro valores del origen; direccion 2^32, UINT64_MAX-3 y acceso de cuatro bytes que cruza 2^32 devuelven status=1, table_loads=0, fault_touches=0; direccion 1 desalineada devuelve status=3 sin lookup; pagina 1 dentro del dominio pero ausente devuelve status=2, un lookup y marca solo bit1 del bitmap. El guard de dominio y longitud precede al indice de tabla y al acceso al bitmap. El shader de prueba materializa ese contrato; NO se ha portado aun al DefineGetBdaPointer historico, que sigue pendiente para shaders DMA.

Negativos externos: omitir dispatch o no publicar la entrada de la ultima pagina produce fallo de comparacion, sin aceptar como exito una carga invalida. El control de entrada ausente sigue el rechazo/fault explicito y no desreferencia BDA nulo. No se ejecuta FaultManager::ProcessFaultBuffer ni se acredita su parser/retirada.

## GCN: dimensiones reales, recursos y negativos

Artefactos de traduccion en out/e3-gcn-f952-full. Formato E3GCN002: numero de recursos, push-data, grid capturado y triples flags/direccion/tamano con bytes. Dimensiones validadas contra code_guest del transcript; SPIR-V conserva LocalSize64. Tres recursos guest: 0x4fcf1080/1152 lectura, 0x7cb68000/8355840 lectura y 0x7c370000/8355840 escritura. Todas las extenciones se validan por resta contra 2^32 y presupuesto antes de crear dispositivo; maximo16MiB por recurso y64MiB agregados. Grid y tamano de copia tambien se comprueban contra buffers y limites de dispositivo.

Se despachan 32640 grupos, sin reemplazar instrucciones del CS. Se comparan todos los 8355840 bytes y se escribe el readback; verificador Python independiente compara el archivo completo con el payload de origen, ademas del oraculo C++. Pasa con patron previo y con fuente SHAKE256(seed ASCII E3-f952-full-grid-source-v1), que evita que el periodo de64KiB del patron anterior oculte lecturas envueltas. La fuente SHAKE tiene SHA-256 06884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253 y el readback coincide. Esa es la fixture empaquetada para NRO; constante, codigo, dimensiones y metadatos de recursos permanecen iguales.

Negativos: omitir dispatch falla por bytes; un recurso cuyo rango cruza el dominio falla antes de crear dispositivo; un grid que excede los recursos falla tambien antes de crear dispositivo. Validacion/sync sigue sin errores en estos controles. El banco no acepta paquetes incompatibles como si fuesen entradas nulas ni intenta continuar silenciosamente.

## Barreras, memoria y vida util

Uso de buffers normal storage/transfer y BDA cuando corresponde, allocator VMA con BUFFER_DEVICE_ADDRESS y dispositivo con features explicitas. Upload por memoria mapeada y vmaFlushAllocation; HostWrite->TransferRead; copia al recurso y orden TransferWrite->ComputeShaderRead/Write; despues ComputeShaderWrite y TransferWrite->TransferRead (cubre tambien el control sin dispatch), transferencia a readback, TransferWrite->HostRead, fence y vmaInvalidateAllocation ANTES de leer. BDA usa tambien orden transfer-write entre fill/publicacion de entradas. Validacion/sync final activada mediante ME1_VALIDATE_GPU=1, VK_LAYER_PATH del SDK y VK_LAYER_VALIDATE_SYNC=1. Las pruebas anteriores con VK_LAYER_ENABLES eran aceptadas con aviso de setting deprecado; no son los logs finales.

Se retienen backing GuestMemory, uploads, todos los buffers, modulo/pipeline/descriptores y command pool hasta finalizar fence. Destruccion RAII antes de allocator/device/loader, sin lambdas diferidas. No hay estado guest vivo mutando durante la ejecucion. No se usan GC, presion ni descarga async; los defectos #318/#319 y el parche insuficiente de E2 siguen abiertos.

Memoria PC medida con vmaCalculateStatistics, NO inferida del heap anunciado: BDA ocho allocations suman4489584 bytes y cuatro bloques reservan100696064 bytes; GCN siete allocations suman41781504 y cinco bloques reservan83821696. No confundir allocationBytes con blockBytes ni con pico total de driver/CPU. La entrada CPU del GCN agrega16712832 bytes mas metadatos; el compilador offline tiene su propio consumo no medido. Estas cifras no acreditan presupuesto libre ni consumo de Switch. El cache completo con sus grandes streams no se instancia.

## NRO preparados, sin ejecucion Switch

BDA: out/e3-bda-nro-final-v4/ME1-BDA-F952.nro, shader embebido. Log SD ME1-BDA-F952.txt y stderr ME1-BDA-F952-driver.txt; build ID E3-F952-BDA-v4. GCN: out/e3-gcn-nro-final-v4/ME1-GCN-F952.nro, con ME1-GCN-F952.spv y ME1-GCN-F952-resources.bin preparados para raiz SD. Log ME1-GCN-F952.txt, stderr -driver.txt y readback ME1-GCN-F952-output.bin; build ID E3-F952-GCN-v4. El NRO puede estar en carpeta de aplicaciones, pero sus dos datos se abren en sdmc:/ con esos nombres exactos. No se ha hecho FTP.

Ambos reutilizan arranque fsdevMountSdmc/freopen existente, sin consoleInit. libnx u128 se renombra localmente en include para evitar colision con u128 de shadPS4; no cambia tipos de interfaz usados. Vulkan-Hpp usa vkGetInstanceProcAddr de OunceVK y no dynamic-loader/dlopen en Switch. Mismos shaders/recursos y comprobaciones que PC; no hay traductor GCN ni JIT x86 ejecutandose en Switch: el GCN original se precompila en PC. Esos tres artefactos GCN estan vinculados a la prueba SHAKE mediante package-manifest.json. Logs imprimen build ID pero no auto-SHA del ejecutable/datos; la atribucion criptografica requiere contrastar archivos transferidos con manifiesto.

check_nro NRO+ELF pasa; patch_replay_libgcc declara cinco instrucciones SME/GCS guardadas parcheadas en cada ELF, con hashes antes/despues disponibles. GCC15.2/cortex-a78c+crypto/mtp=soft/PIE y libouncevk.a se fijan en flags/hashes. Esto acredita empaquetado estatico; BDA, tipos8/16/64, barreras, presupuesto y estabilidad de OunceVK quedan por ejecutar. Veredicto futuro: leer ID, gates y PASS/FAIL con bytes/status; el cierre automatico de la app no basta. Se conservan candidatos.

No se han generado imagenes ni draws: son readbacks de buffers de datos. Se entregan .bin y hashes, sin inventar PNG ni hacer runs para capturas. El formato122 como VkImage, storage images, alias buffer/imagen, productor draw82 y cadena draw->compute->draw siguen pendientes.

## Reproduccion del corte vigente

Desde este worktree, fuente y dominio previos de ea9d1a1:

    python scripts/build_f952_gcn_export.py --source out/e3-nonsparse-source/coherent --preflight out/e3-nonsparse-domain32 --out out/e3-gcn-f952-full --request V:/masseffect/me1-sw2/out/f32-frontier-final/seq96-request-0.me1req --constant V:/masseffect/me1-sw2/out/f32-frontier-final/seq96-guest-1338970240.bin --dispatch V:/masseffect/me1-sw2/out/f32-frontier-final/seq96-dispatch.json
    python scripts/build_nonsparse_creation.py --bda --source out/e3-nonsparse-source/coherent --preflight out/e3-nonsparse-domain32 --out out/e3-bda-final-v4
    python scripts/build_nonsparse_creation.py --gcn-dir out/e3-gcn-f952-full --source out/e3-nonsparse-source/coherent --preflight out/e3-nonsparse-domain32 --out out/e3-gcn-final-v4
    python scripts/verify_nonsparse_gpu.py --bda out/e3-bda-final-v4/normal-creation.exe --gcn out/e3-gcn-final-v4/gcn-gpu.exe --compiled out/e3-gcn-f952-full --dispatch V:/masseffect/me1-sw2/out/f32-frontier-final/seq96-dispatch.json --out out/e3-gpu-verification-final-v4-entropy

NRO, dentro de WSL usando rutas absolutas /mnt/v equivalentes:

    bash scripts/build_nonsparse_bda_nro.sh OUT_BDA SOURCE DOMAIN PC_BDA
    bash scripts/build_f952_gcn_nro.sh OUT_GCN SOURCE DOMAIN PC_GCN COMPILED_GCN VERIFIED_ENTROPY_BIN
    python scripts/package_f952_gcn.py --build out/e3-gcn-nro-final-v4 --compiled out/e3-gcn-f952-full --verified out/e3-gpu-verification-final-v4-entropy

SOURCE=out/e3-nonsparse-source/coherent; DOMAIN=out/e3-nonsparse-domain32; PC_BDA/PC_GCN son los dos builds v4; COMPILED_GCN=out/e3-gcn-f952-full; VERIFIED_ENTROPY_BIN=out/e3-gpu-verification-final-v4-entropy/entropy-resources.bin. OUTs son los directorios NRO final-v4. Compilacion y empaquetado por separado permitieron retener el NRO ya comprobado y adjuntar la fixture exacta verificada, sin cambiar binario.

Manifiesto versionado docs/upstream-gpu-functional.json. Hashes SHA-256 de fuentes miden bytes del checkout; se incluye tambien normalizacion LF para distinguirlos de blobs Git con conversion EOL. Las salidas viejas v1/v2/v3, smoke de un grupo y los intentos fallidos quedan como evidencia historica; no son la entrega vigente.

Pendientes de integracion: portar el contrato de dominio a la ruta BDA original del emisor antes de habilitar DMA; conectar Core::Memory/PageManager/BufferCache/Rasterizer y consumidores f952 como conjunto con memoria no identidad; acotar streams y ownership de submits/recursos vivos; IRQ/WAIT/VideoOut; imagenes/alias; estabilidad y presupuesto en Switch. No se acredita equivalencia del renderer propio ni cierre de backend por estos bancos. Retirada e integracion solo despues de revision independiente y a traves de E1.

## Switch 2: evidencia recuperada el 22-nov a las 22:54

Originales conservados en V:/masseffect/me1-sw2/out/console/e3-gpu-read-20261122-225452. Se verificaron IDs E3-F952-BDA-v4 y E3-F952-GCN-v4; BDA_FUNCTION_PASS con nueve casos y GCN_GPU_PASS con 8355840 bytes comparados/copiados. Readback de 8355840 bytes SHA-256 06884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253, igual a la fixture empaquetada. Los cinco archivos originales, tamanos y hashes exactos constan en docs/switch-gpu-results.json. No se repitieron pruebas.

Switch anuncia gates BDA/int64 y GCN int16/int8/storage8/storage16 activos; cola0 flags0xf, sparseBinding=1, sparseResidencyBuffer=0, sparse_requested=0. BDA VMA: 8 allocations/4489584 B, 3 bloques/67141632 B. GCN: 7 allocations/41781504 B, 4 bloques/50267264 B. Son estadisticas instantaneas del allocator, no pico total, memoria libre o consumo completo CPU/driver.

Ambos informes terminan VALIDATION enabled=0 errors=0: no acredita validacion Vulkan/sync en Switch. stderr contiene aviso de NVK no conforme para uso de prueba y mensajes de cache; no se observa un error explicito de ejecucion en esos archivos. La linea VALIDATION posterior al bloque acredita destruccion de buffers, pipelines y fences sin fallo observado. No hay codigo de retorno capturado ni marcador de cierre completo. Los PASS y el readback acreditan estos bancos concretos, no estabilidad prolongada, GC, caches/Rasterizer completos ni renderer integrado. No son imagenes: no se genera PNG de datos SHAKE. Siguiente corte propuesto, sin implementar: docs/upstream-draw-compute-draw-plan.md.
