# Corte compute upstream f952: checkpoint PC

Actualizacion vigente: out/e3-compute-cache-original-metadata-v6 y gate-original-metadata-v6, 100 unidades recompiladas/enlazadas con cabeceras coherentes. Positivo y cinco negativos PASS otra vez, original BinaryInfo hash0xd0b46c74 y validacion/core/sync/cierre sin errores. La seccion inicial siguiente conserva detalles del checkpoint971420c; usar los registros v6 del JSON para revision vigente.

Base documental reconciliada 5744f4e, worktree V:/masseffect/me1-sw2/out/wt-e3-vcore. Fuente inmutable f952ac205b8b31f52e47c37a15e0b22b9558f2aa. Switch v4 y originales conservados; firmware/OunceVK siguen desconocidos en docs/switch-gpu-trial-report.md. El plan draw->compute->draw queda posterior; no se amplia a draw82.

## Detalle historico del primer checkpoint (v3; vigente: v6 al final)

Gate out/e3-compute-cache-gate-headless-v3/results.json: positivo y cinco negativos PASS. Ejecucion PC de la misma seq96 y fixture SHAKE: Liverpool consume SET_SH_REG+DISPATCH_DIRECT propios del banco, Rasterizer::DispatchDirect obtiene el pipeline de PipelineCache, BindBuffers hace tres ObtainBuffer del BufferCache no sparse y emite un vkCmdDispatch real. Contadores observados: dispatch1/binds1/obtains3/compiles1, tres writebacks; grid32640x1x1/workgroup64x1x1. Traduccion de 64 B GCN en el CPU donde se ejecuta el banco, no carga el SPIR-V v4 ni hace copia HLE.

Resultado descargado a GuestMemory: 8355840 B, SHA-256 06884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253. Comparacion completa con fuente del mismo run y A/B por bytes contra readback v4 conservado (sin volver a ejecutarlo). VALIDATION enabled=1 errors=0 y CACHE_BACKEND_CLOSED antes de CACHE_PASS. Subgrupo fisico32 en RTX2080Ti, sin soporte subgroup64 requerido. VMA11 allocations/90292224 B y7 bloques/131416064 B: no consumo total ni pico.

Seis eventos Protect Read (perms1, fence0) cubren fuente0x7cb68000+0x7f8000 y destino0x7c370000+0x7f8000 exactamente, sin duplicados/desproteccion. Particiones fuente622592+4194304+3538944 B y destino589824+4194304+3571712 B. El gate interno comprueba cada pagina4KiB antes del dispatch y al completar fence; conservados contadores originales PageManager, con limites para los campos de7/1 bits y dominio32.

Negativos integrados: mutar fuente congelada, cruce de2^32, lectura prematura, dispatch omitido y retencion deliberada del modulo shader. Los tres primeros fallan antes de dispositivo, omision no acredita recuperacion de submit ni descarga, y la retencion provoca VUID de destruccion y codigo1: valida el gate de cierre. Banco host adicional: once negativos/controles de frontera en out/e3-compute-memory-contract-v2; fences y copia simulados explicitamente, GPU=0. Incluye escritura fuera de salida, sentinel y alias16KiB/codigo-datos; no confundirlo con el positivo GPU.

## Adaptaciones y limites

101 unidades compiladas desde f952 y adaptadores explicitos; ninguna fuente/objeto moderno video_core ni upstream.lib. Respuestas, objetos, entradas, ejecutable, bibliotecas externas disponibles y SHA-256 en docs/upstream-compute-cache.json. Dependencias externas locales por hash; no se declara reconstruccion de submodulos historicos. Source snapshot conservado; generated diff out/e3-compute-cache-linked-v2/adaptations.patch. Traduccion inline reutiliza frontera Info/SRT del exportador previo, DMA=false; rechaza SRT indirecto y cualquier IR ReadConst restante.

Core::Memory se adapta a la interfaz acotada del banco mediante Me1::GuestMemory ya existente; no se instancia el gestor de memoria completo de runtime. Cuatro regiones (codigo, constante, fuente y destino) se hashean antes de publicar mapeos, con backing separado y rechazo de alias4/16KiB y host. No acepta acceso guest por memcpy de reserva; los punteros host de StreamBuffer::Copy requieren registro de extension y dominio host. La fuente original y los respaldos se revalidan; solo el destino admite GuestMemory::Write, ordenado tras fence de dispatch, autorizacion de descarga y fence de transferencia.

Se conserva el algoritmo PageManager/MemoryTracker y Rasterizer::MapMemory. Solo su aplicacion de proteccion host/signal handler se adapta a una auditoria de rangos/permisos bajo contrato de fixture inmutable: se apoya en las APIs existentes y hallazgos out/e2-pagemanager-review/REPORT.md. No es una opcion Horizon upstream ya validada. No detecta ni acredita CPU mutante, invalidacion general, page faults host, alias imagen/buffer ni coherencia del runtime vivo. ReadbacksMode=Disabled evita read-watch preciso; la descarga se pide con Rasterizer::ReadMemory, Liverpool activo, despues de Finish. InvalidateMemory no se usa como sustituto de descarga.

DownloadBufferMemory conserva seleccion/copia upstream, rechaza async en esta frontera, agrega TransferWrite->HostRead, invalida VMA despues de Finish y usa GuestMemory::Write comprobado; no usa TryWriteBacking f952. Recursos retenidos y GC desactivado; streams acotados32/16/4/16MiB. Cache de pipelines en memoria upstream conservada; persistencia/disco/debugger/renderdoc sin configurar, hooks explicitos sin persistencia. No es una cache nueva ni renderer paralelo.

Predicados upstream HLE/copia/clear conservados: si seleccionan un desvio el banco aborta antes de ejecutar su operacion GPU. No se usa if(false). El shader probado no selecciona esos desvíos. Solo compute; la construccion TextureCache/BlitHelper/TileManager no acredita imagenes o draws.

Se detectaron y corrigieron dos defectos del bootstrap/cierre: Instance headless no debe habilitar swapchain sin surface; PipelineCache historico deja modulos raw sin liberar. Se reutiliza destroyShaderModule de su ruta ReplaceShader al cerrar la cache tras fence, con deduplicacion y pipelines ya retirados; el destructor moderno local tambien es default, no se ha acreditado una correccion upstream aislada. Callback se mantiene vivo durante device.reset y su contador puede invalidar el PASS despues del cierre. Gate externo comprueba tambien todos los mensajes: prototipos gpu-run-reserved y gate-v2 NO son PASS validos; quedan como diagnostico.

## Reproduccion y siguiente paso

Desde este worktree, prerequisitos congelados del corte anterior:

    python scripts/build_f952_compute_cache.py --adapt --link --out out/NEW-COMPUTE-CACHE
    python scripts/test_f952_compute_memory.py --out out/NEW-MEMORY-CONTRACT
    python scripts/verify_f952_compute_cache.py --exe out/NEW-COMPUTE-CACHE/compute-cache.exe --out out/NEW-CACHE-GATE

El build vigente se cerro incrementalmente agregando spin_lock/recursive_lock/tiling/regs y glslang externos al primer enlace: comandos individuales exactos en compile-results.json/link.rsp; el script incorpora ya esa clausura para reconstruccion limpia. Antes de acreditar otro build exigir el mismo gate y hashes.

Pendiente ARM64/NRO en este primer checkpoint (resuelto despues el pass, build ARM aun pendiente): el pass SRT historico contiene implementacion x86 y un aborto ARM aun con roots vacias. Hay que portar la porcion inline independiente de arquitectura manteniendo rechazo de SRT dinamico, compilar los mismos componentes en ARM64 y sus dependencias portables, adaptar el loader/headless sin SDL, registrar subgrupo real y cierre. Todavia no hay NRO de esta ruta ni transferencia ni resultado Switch. Este checkpoint no sustituye runtime/F22/CAPS y no acredita renderer completo. No contiene imagenes: no corresponde PNG de la fixture de datos.

## Identidad original y pass portable (23-nov)

El request autoritativo tambien contiene BinaryInfo32 B en0x4b803f60, SHA-256 8b3eb091adebb68214379cbdc03cc9b3c283067d278fa79f6504ecc75e9ceec2. Se conserva su shader_hash original0xd0b46c74 para PipelineCache/HLE; XXH3 del codigo usado en checkpoint971420c queda solo como identificacion derivada historica. El codigo conserva SHA-256 79c8da4b17e864dce55e1e842e51aca77e65af6bb384a1642515717d898e1c60. Esto no invalida las copias v4 Switch ni sus hashes.

export_f952_cache_inputs.py extrae codigo64 y metadata32 desde sus lecturas exactas disponibles, sin incluir o inventar el hueco32B entre ambos. Contenedor E3CP0001 de128 B, SHA-256 327f62e9bdf01aa507d248a24b1244a27dac62ffd9e2ebe5324dcaadfab94cee, en out/e3-cache-inputs-original-metadata. Code/BinaryInfo se congelan y hashean antes de Map; metadata se coloca en su offset real dentro del mismo backing de pagina de codigo, sin crear un alias con datos. GetParams conserva BinaryInfo valido/longitud/hash originales con limites registrados; no hace busqueda host sin limite.

El pass portable conserva byte a byte PassInfo y FlattenExtendedUserdataPass upstream, con hashes LF en el JSON; retira andamiaje Xbyak, generacion ejecutable y aborto general ARM. SRT indirecto sigue rechazado; RegisterWalkerCode siempre rechaza. El pase inline corre tambien en el gate PC v6, sin objetos modernos ni JIT x86. Contadores u64 usan CAS con rechazo antes de overflow; no se permite desproteccion/unmap antes de descarga completa.

Una comprobacion independiente de los seis eventos Protect valida4080 paginas4KiB distintas: cobertura exacta de los dos rangos requeridos y cero ReadWrite/None. El resultado vuelve a ser8355840 bytes, hash esperado y A/B identico al v4 conservado. Banco host de once controles repasa metadata congelada; sus fences permanecen simulados, sin GPU.

Comandos vigentes: python scripts/export_f952_cache_inputs.py --out out/e3-cache-inputs-original-metadata; python scripts/build_f952_compute_cache.py --adapt --link --out out/e3-compute-cache-original-metadata-v6; python scripts/verify_f952_compute_cache.py --exe out/e3-compute-cache-original-metadata-v6/compute-cache.exe --out out/e3-compute-cache-gate-original-metadata-v6; python scripts/test_f952_compute_memory.py --out out/e3-compute-memory-contract-original-metadata-v6.

La clausura ARM64 esta en preparacion independiente. No hay resultado Switch de esta ruta ni NRO aceptado aun. El contrato PM4 de este banco solo cubre los dos paquetes construidos SET_SH_REG/DISPATCH_DIRECT: otros accesos directos Liverpool, seguimiento CPU vivo, coherencia general, repeticion, presion, GC, imagenes y draws siguen pendientes.


## Cierre de revision PC sin repetir ejecuciones (23-nov)

Revision de partida 4a027f2; implementacion PC cerrada ab0c5e2. `python scripts/audit_f952_compute_checkpoint.py` vuelve a comprobar 461 hashes de archivos, fuentes, objetos y respuestas del manifiesto vigente, los seis resultados/markers del gate v6 y la cobertura exacta Protect: seis eventos Read, 4.080 paginas distintas, cero duplicados. Resultado: `out/e3-compute-cache-review-resume/audit.json`. No ejecuta GPU ni recompila el banco PC.

Los controles solicitados quedan acotados al fixture congelado: backing host separado fuera del dominio guest32; predicados originales HLE/copia/clear conservados y seleccion abortada; permisos y cobertura verificados antes del dispatch y tras fence; mutacion/alias rechazados; unica escritura secuencial al destino por GuestMemory tras fence dispatch y transferencia. El resultado se obtiene de GuestMemory mediante Rasterizer::ReadMemory con Liverpool activo. Tres escrituras cubren los 8.355.840 bytes y conservan el SHA-256 esperado y A/B v4. Los once controles host y cinco negativos GPU/preflight estan conservados, sin atribuir GPU a los fences simulados host.

La proteccion es auditoria de rangos/permisos sobre memoria inmutable, no proteccion OS ni coherencia CPU viva. Los negativos de predicados no ejecutan shaders alternativos: la conservacion/aborto se revisa en el overlay generado; solo seq96 se ejecuta por GPU. No hay prueba de recuperacion tras rechazo, GC, presion, otros PM4, imagenes/draws o backend completo.

Al retomar, no habia proceso compilador activo ni results.json/ELF/NRO ARM v3. La compilacion anterior quedo interrumpida despues de emit_spirv_select.cpp; se reanuda con objetos cacheados mediante `wsl -d Ubuntu --cd /mnt/v/masseffect/me1-sw2/out/wt-e3-vcore python3 scripts/build_f952_compute_nro.py --out out/e3-compute-cache-nro-v3`. No se acepta ni transfiere un NRO hasta terminar enlace, parche libgcc, check_nro y paquete/procedencia. Scripts de preparacion versionados en 4a027f2; ninguna ejecucion Switch de esta ruta acreditada.


## Candidato ARM final para revision

Cierre estatico de fuentes042daf7: E3-F952-CACHE-ARM-v1-5062232f19a261f6;176 unidades, enlace/libgcc/check_nro y positivo/tres negativos de contenedor PASS. NRO14503992 B SHA936f16098b32ef877985dee2b46da971e05e45e7e6b799fd94eda8894f8b51f1. Paquete local out/e3-compute-cache-nro-v3; sin transferencia ni ejecucion Switch. Procedencia completa, generacion fail-closed y limites: docs/upstream-compute-cache-arm.md/.json. Las frases anteriores de NRO pendiente conservan el estado historico de esos checkpoints; no convierten los resultados PC en resultados ARM.
