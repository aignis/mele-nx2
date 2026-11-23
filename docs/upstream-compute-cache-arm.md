# Candidato ARM64 de seq96: revision antes de transferencia

La evidencia funcional PC permanece en ab0c5e2/d08f452. Este documento describe un candidato nativo ARM64; ningun PASS PC se atribuye a ARM ni acredita backend completo. El NRO final pasa enlace/estaticos y queda preparado para revision; la ejecucion en consola sigue pendiente. No se transfiere durante este bloque.

## Generacion comprobada

4df5bb5 introduce CheckedSource y sub_once: cada sustitucion literal o regex de fuente exige exactamente una coincidencia antes de aplicarla. Cero o multiples abortan. El builder ARM usa el mismo contrato para sus transformaciones adicionales; las normalizaciones de nombres/rutas no son transformaciones de codigo fuente.

Comando de generacion aislada, sin compilar ni ejecutar GPU:

    wsl -d Ubuntu --cd /mnt/v/masseffect/me1-sw2/out/wt-e3-vcore python3 scripts/build_f952_compute_nro.py --out out/e3-compute-cache-nro-v3 --generate-only

Comando del banco de generacion:

    python scripts/test_f952_compute_overlay.py --out out/e3-compute-overlay-strict-gate --arm out/e3-compute-cache-nro-v3 --arm-stage-audit out/e3-compute-cache-nro-v3/source-rewrite-audit.json

Resultados conservados: 97 etapas revisadas (42 del overlay comun y 55 del camino ARM, que incluyen esas 42); 194 mutaciones ausente/duplicada rechazadas. Las mutaciones actuan sobre el texto inmediatamente anterior a cada sustitucion. Ademas, 20 mutaciones de las diez inserciones efectivas son rechazadas por verify_effective. Los 18 archivos generados por el overlay comun son identicos por bytes al generador de 4a027f2, que conserva el codigo de d08f452. No se repite GPU PC: el endurecimiento no cambia ese codigo funcional. El nuevo diagnostico de capacidades afecta solo al main del candidato ARM. La auditoria de461 hashes se conserva tal como se ejecuto en d08f452; el hash historico del generador cambia intencionadamente al endurecerlo. No se presenta como auditoria de hashes actuales: la nueva evidencia de equivalencia por bytes y los negativos de generacion justifican esa unica sustitucion del generador sin repetir GPU PC.

Las diez comprobaciones efectivas cubren abortos HLE, predicados imagen, copia imagen, clear imagen, meta clear y copia HLE, comprobacion congelado/protecciones antes de dispatch, limite de fallback host, descarga con barrera/invalidacion/fence y escritura GuestMemory, y frontera del compilador. Cada marcador esperado debe aparecer exactamente una vez en los archivos efectivos que se van a compilar. El informe incluye los SHA-256 de esos archivos; no verifica solo el texto del generador.

## Semantica y limites del ensayo

Se reutilizan codigo GCN64 B, BinaryInfo32 B con shader_hash0xd0b46c74, registros CS y recursos congelados del request seq96. Los paquetes SET_SH_REG y DISPATCH_DIRECT se reconstruyen en el banco, con grid32640x1x1 y workgroup64x1x1; no son una reproduccion completa del flujo PM4 capturado. Liverpool, Rasterizer, BufferCache y PipelineCache f952 se ejecutan en el candidato; no se carga el SPIR-V v4.

El banco exige CACHE_PASS, contadores dispatch1/binds1/obtains3/compiles1, protecciones Read y escritura completa al destino. La revision del ensayo exige ademas writes3 en CACHE_RESULT, como en el PC retenido. El resultado se obtiene de GuestMemory por Rasterizer::ReadMemory con Liverpool activo despues de los fences, se compara por bytes con la fuente y se vuelca entero. Salida esperada8.355.840 B SHA-25606884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253. Hasta ejecutarlo en consola, estos son requisitos, no resultados ARM.

CACHE_DEVICE registra subgrupo fisico consultado y soporte de peticion64 segun Instance; CACHE_CAPS registra BDA/timeline/sync2/subgroup-control consultados y la peticion64 o0. La cola seleccionada debe tener compute. La cadena DeviceCreateInfo habilita los valores consultados para BDA/timeline/sync2/subgroup-control. No se ha medido shaderSubgroupSize dentro del shader; effective_subgroup_unobserved=1 lo declara. Si se solicita64 y el pipeline se crea, es el contrato Vulkan solicitado, no una medida independiente del hardware.

El ID propio deriva de fuentes y configuracion; el manifiesto externo vincula ese ID al SHA final del NRO. No se incrusta el hash del binario en si mismo. CACHE_RUN usa armGetSystemTick para ligar logs y cierre. CACHE_CLOSE se publica tras CACHE_BACKEND_CLOSED, CACHE_PASS y cierre de stdout/stderr, con mismo build/run. El retorno final/desmontaje SD requiere observar el launcher; el marcador no acredita cierre completo del proceso.

Los desv?os alternativos HLE/copia/clear conservan sus predicados y abortos, pero aun no tienen negativos funcionales ejecutados con shaders que los seleccionen. Los negativos de generacion y contenedor ELF/NRO no sustituyen esos ensayos. Los cinco negativos del gate PC y once controles host conservan sus alcances: no son ejecuciones ARM. Proteccion auditada de fixture inmutable, sin CPU vivo/page faults; recursos retenidos, sin GC/presion, imagenes, draws, runtime completo ni menu.

## Reproduccion y revision del candidato

    wsl -d Ubuntu --cd /mnt/v/masseffect/me1-sw2/out/wt-e3-vcore python3 scripts/build_f952_compute_nro.py --out out/e3-compute-cache-nro-v3
    wsl -d Ubuntu --cd /mnt/v/masseffect/me1-sw2/out/wt-e3-vcore python3 scripts/review_f952_compute_nro.py --build out/e3-compute-cache-nro-v3
    python scripts/package_f952_compute_nro.py --build out/e3-compute-cache-nro-v3

El builder conserva comandos, fuentes/objetos con SHA, ELF original, ELF parcheado, logs de parche libgcc/elf2nro/check_nro. El review vuelve a aplicar el parche en memoria y exige que el ELF final difiera solo en las cinco palabras previstas; registra entradas y miembros de archivos estaticos del mapa de enlace, diff ARM efectivo, simbolos nativos y controles estaticos positivo/negativos. Los miembros seleccionados preceden --gc-sections; no se afirma que todos sus bytes sobrevivan. Dependencias externas identificadas por sus bytes, sin atribuirlas a submodulos historicos f952.

El package genera cuatro archivos e instrucciones SWITCH-TRIAL.md/package-manifest.json, con rutas SD, tamanos y hashes. No contacta FTP. Tras revision, exigir lectura completa de vuelta para verificar transferencia, preservar colisiones e informes previos, y recuperar logs, output y closed.txt con mismo nonce/build. Los datos son SHAKE: no hay PNG que corresponda a esta prueba de buffers.


El primer enlace de este bloque fallo antes de invocar ld por DEVKITPRO ausente; se conservan link-attempt-01.txt, link-command-attempt-01.json y compile-results-attempt-01.json. La cuenta exacta es143 unidades compiladas, cero errores de compilacion. e4ab3d0 fija DEVKITPRO=/opt/devkitpro y DEVKITA64=/opt/devkitpro/devkitA64 dentro del builder y registra build-environment.json. El reintento reutiliza los objetos y recompila main por su nuevo ID; esta correccion del entorno no exige repetir GPU PC.


El segundo enlace llego a ld y detecto208 referencias Sirit y14 spdlog sin definir, todas de esas dos bibliotecas; archivos *-attempt-02 conservados. 0aa2315 completa las fuentes desde sus CMake reales; f0b19a2/33b89fa agregan el include privado de Sirit por unidad y la identidad de los CMake externos, con ruta normalizada. El primer diagnostico stream.h ausente se conserva en private-include-first-failure. La variante spdlog disponible requiere fuentes compiladas: SPDLOG_HEADER_ONLY es un macro legado sin uso en esta version y no se atribuye a el ninguna implementacion. FMT si se utiliza en modo header-only. Las fuentes extra no son video_core moderno y se registran por bytes; no se presentan como submodulos historicos f952.


Con la clausura completa, el enlace, parche libgcc, elf2nro y check_nro pasaron. El primer artefacto estatico queda conservado en before-worktree-report-fix; el cierre del informe fallo por la ruta Windows del gitdir interpretada por Git WSL. 042daf7 resuelve el gitdir antes de compilar y consulta Git con --git-dir/--work-tree; esa consulta y la generacion aislada pasan. El candidato final vuelve a compilar solo main por el ID cambiado, conservando los demas objetos y sin repetir GPU PC.


## Candidato estatico final, sin transferencia

Fuente del build: 042daf7; ID E3-F952-CACHE-ARM-v1-5062232f19a261f6. NRO14503992 B, SHA-256936f16098b32ef877985dee2b46da971e05e45e7e6b799fd94eda8894f8b51f1. El ID tambien se comprueba en los bytes del NRO; no queda CACHE-WIP-v1 en el ELF enlazado.

176 unidades y191 entradas de enlace verificadas por SHA; las bibliotecas y miembros seleccionados se registran desde el mapa, no desde una lista supuesta. LOAD linker stubs es una entrada sintetica de ld, registrada aparte sin presentarla como un archivo. 175 objetos se reutilizan en el ultimo cierre; solo main cambia por la identidad. ELF original y parcheado conservados, exactamente cinco palabras modificadas por el parche libgcc comprobado de nuevo en memoria. check_nro pasa NRO0/PIE/RELR/plataforma2/sysregs/NACP y ELF AArch64/cortex-a78c; kaiHEN queda SKIP al no usar JIT y la comprobacion CPU del NRO queda SKIP por estar stripped. No es un escaneo ISA integral ni una ejecucion Horizon.

Review positivo y tres negativos estaticos pasan: titulo incorrecto, maquina ELF62 y plataforma NRO1 rechazados con codigo1; no ejecutan ARM. Las diez inserciones se verifican otra vez en los archivos efectivos y los simbolos nativos de Liverpool/DispatchDirect/ObtainBuffer/PipelineCache/TranslateProgram/EmitSPIRV estan enlazados; Xbyak y consoleInit no aparecen entre las definiciones. El candidato conserva CACHE_PASS, hash, contadores, diagnosticos de capacidades y marcador de cierre; aun no hay salida ni marcador producido en Switch de esta ruta.

Paquete local y originales: out/e3-compute-cache-nro-v3. Cuatro archivos SD, rutas, tamanos y SHA exactos: package-manifest.json. Instrucciones: SWITCH-TRIAL.md. Fuentes/objetos/bibliotecas/adaptaciones y controles: review/provenance.json y review/effective-arm-overlay.patch. Copia versionada completa: docs/upstream-compute-cache-arm.json. No se incluyen binarios/dumps en Git. La guia exige matching build/run, CACHE_RESULT con writes3, salida completa por GuestMemory y launcher observado; el marcador solo acredita backend/logs.


Verificacion final posterior al empaquetado:588 hashes de fuentes, objetos, herramientas, adaptaciones, ELF/NRO, entradas de enlace y logs coinciden; el manifiesto del paquete referencia el SHA del review sin modificarlo. Resultado final-verification.json. Comando: wsl -d Ubuntu --cd /mnt/v/masseffect/me1-sw2/out/wt-e3-vcore python3 out/e3-compute-cache-nro-v3/verify-final.py. No ejecuta ARM ni GPU. El paquete permanece local, uploaded=false y switch_executed=false.
