# E3: primer comando real y condicion hardware (2026-11-22)

Raiz Git comprobada ANTES de editar: V:/masseffect/me1-sw2/out/wt-e3-vcore, rama e3/upstream-switch-experiment, base local a4231f2. Scripts resueltos dentro de esa raiz y outputs propios out/e3-submit-diagnostic, out/e3-map-final, out/e3-memory-bridge-final. Entradas historicas V:/masseffect/me1-sw2/out/upstream-submit-first y C:/src/shadPS4 se usan como lectura; compilador invocado con cwd C:/src/shadPS4/build pero objetos, rsp, MAP y ejecutables apuntan por ruta absoluta a outputs propios. Los archivos compartidos preexistentes son PROGRESS.md, dist/probe.nro, runtime/host/host_libc_patch.sed, runtime/switch/source/lift_threads.c, .sentry-native/installation_id, runtime/host/test_heap.c, runtime/switch/source/lift_heap.c, lift_heap_core.c y lift_heap_core.h (los dos ultimos bajo runtime/switch/source). Inventario por SHA-256 antes/despues: out/e3-submit-diagnostic/workspace-before.json y workspace-after.json, nueve de nueve sin cambios al cerrar la comprobacion. No se atribuyen a E3.

## Excepcion anterior al primer mapeo

Reproduccion del ejecutable historico con LLDB en out/e3-submit-diagnostic/lldb-crash.txt: la pila atraviesa LoadCapture, MapMemory, CreateArea y copia de arbol PhysicalMemoryArea. El manejador SignalHandler intenta shutdown y hay un segundo fallo en ResetLightbarColors; el nombre hwinfo mostrado por el debugger sin PDB no identifica correctamente esa funcion. Se relinkaron los mismos objetos con MAP para resolver los RVA. LLDB fallo internamente al cargar PDB/breakpoints; esos intentos quedan registrados y no se consideran pruebas funcionales.

La sonda aislada upstream_map_diagnostic.cpp instala observador de primera excepcion y termina con 238, antes de shutdown. Todos sus submits estan deshabilitados. Resultado reproducible en out/e3-map-final/results.json: primer rango real guest=0, 884801536 bytes -> primera falta RVA 0x903bb (copia del arbol en memory.cpp.obj); reduccion a guest=0, 16384 bytes -> mismo RVA; control guest=0x400000, 16384 bytes -> MapMemory devuelve 0 y host=0x400000. La direccion leida invalida varia por comportamiento indefinido, no es un resultado esperado fijo.

La captura declara ese rango inicial cero. AddressSpace empieza sus regiones gestionadas en 0x400000. FindVMA usa prev(vma_map.upper_bound(target)), y CreateArea copia FindVMA(virtual_addr)->second sin validar que exista predecesor. El adaptador historico entrega Fixed con direccion cero: viola esa precondicion antes de mapear. La pila y el par minimo sustentan este diagnostico, separado de la incompatibilidad general de identidad con el runtime Switch. No se parchea el checkout externo ni se propone saltar el rango cero para dar por valida una captura.

    python scripts/diagnose_upstream_map.py --historical V:/masseffect/me1-sw2/out/upstream-submit-first --capture V:/masseffect/me1-sw2/out/jobdump/run-20261121-menu2/flip_2268.me1cap --upstream C:/src/shadPS4 --out out/e3-map-final

## Conexion inicial Core::Memory y comando

build_upstream_memory_bridge.py genera copias de core/memory.h, core/memory.cpp y amdgpu/liverpool.cpp; diff separado out/e3-memory-bridge-final/upstream-bridge.patch. No altera el layout binario de MemoryManager/Liverpool. Anade contrato explicito GuestMemoryAccess a Core, instalado antes de arrancar workers y retirado despues de destruir Liverpool. El banco reutiliza GuestMemory validado en a4231f2; backing compartido permanece vivo durante la ejecucion.

Accesos adaptados, enumeracion completa de este corte:

1. MemoryManager::CopySparseMemory: con adaptador activo lee bytes por callback estricto; un hueco lanza error en vez de producir datos cero. Ruta nativa queda igual si no hay adaptador.
2. MemoryManager::TryWriteBacking: con adaptador activo escribe por callback acotado; mantiene la direccion en dominio guest y devuelve false ante rango incompleto.
3. ProcessGraphics/WRITE_DATA: conserva parser, packet definition y worker upstream; tras OnFence si existe Rasterizer envia el payload y su longitud a TryWriteBacking. Sin adaptador conserva memcpy original.

El banco usa PM4Type3Header upstream para un WRITE_DATA de seis dwords a guest 0x13ffc. SubmitGfx/SubmitDone/WaitGpuIdle y destructor son originales; retiene dcb y memoria hasta finalizacion. Escribe dos valores diferentes (ocho bytes) cruzando rangos guest 0x10000/0x14000 con dos allocations host, y recupera igualdad fuente-destino del mismo run mediante Core::Memory. Sentinels inicial/final permanecen iguales. Negativos: escritura y lectura de ocho bytes en 0x17ffc, cuyo segundo fragmento esta ausente, rechazan sin cambiar destinos. No se usa MapMemory identidad para los datos.

Comando y resultado final:

    python scripts/build_upstream_memory_bridge.py --upstream C:/src/shadPS4 --historical V:/masseffect/me1-sw2/out/upstream-submit-first --out out/e3-memory-bridge-final

Exit 0, UPSTREAM_COMMAND_PASS; gpu_draws=0, gpu_dispatches=0. Esto acredita un comando PM4 CPU procesado por Liverpool y frontera Core::Memory, NO una operacion GPU ni el backend integrado. Rasterizer/Instance/Scheduler/Runtime/caches estan enlazados mediante los objetos historicos pero NO se construyen en este banco. Hay fuentes upstream con cambios locales anteriores: el manifiesto registra estado y hashes concretos; no atribuir todo al commit 9ac8b23. No se reconstruyo de cero cada objeto historico.

Coste/adaptacion: dos TUs upstream recompiladas y un main de banco; tres puntos de acceso, una interfaz de callbacks. El coste por lectura/escritura sigue siendo el del helper de a4231f2 (spans temporales, busqueda lineal y memcpy); sin medida de rendimiento representativa. La lectura por callback es estricta y difiere de sparse zero-fill, deliberadamente solo para el banco. Configuracion global inmutable durante ejecucion: no acredita varios dispositivos ni cambios concurrentes del adaptador.

Intentos no acreditados: primer enlace omitio tres objetos offscreen que el archivo historico excluye y fallo por simbolos; se corrigio incorporandolos, sin stubs. Un ensayo adicional ASC sin registrar su cola fallo porque read_addr no estaba configurado; se retiro del banco y del parche final. No acredita ASC ni compute WRITE_DATA. Resultados intermedios permanecen en out/e3-memory-bridge; solo el sufijo -final identifica la entrega. Excepciones del worker, comandos invalidos enviados y recuperacion general siguen sin contrato cerrado.

## Cambio de plan por Switch real

Fuente leida: V:/masseffect/me1-sw2/out/console/caps-e2-read-20261122-205806-940581/REPORT.md. SparseBinding=1 y cola sparse NO sustituyen sparseResidencyBuffer=0. BufferCache constructor pregunta requisitos con eSparseBinding|eSparseResidency (buffer_cache.cpp:80) y crea arenas MemoryType::Sparse (344/360); Buffer.cpp:116 repite esas flags. No instanciar ese camino en Switch ni habilitar la feature ignorando el resultado. Esperar alternativa existente investigada por E2 y validarla antes de adaptar arenas. No basta quitar las flags: quedan binds, BDA/page table, alias y presupuestos por resolver.

El formato 122 anuncia sampled/storage/color attachment, y cinco consultas storage devuelven exito; NO hubo operacion con imagen ni shader en la sonda. No inferir recursos libres de heap declarado ni capacidades ejecutadas de un PASS de consulta. CAPS E1 no se reutiliza como artefacto propio: cualquier nueva sonda E3 debe reconstruirse con su procedencia; el informe E2 se usa solo como evidencia leida.

Siguiente corte: resolver memoria/coherencia por acceso (shaders/SRT, indirectos, fences/WAIT, cargas de buffer/imagen y PageManager) conservando claves guest, y decidir arenas compatibles existentes antes de construir caches en consola. Despues implementar y medir cadena draw->compute->draw con oraculos por operacion, negativos, ownership y readbacks. Sigue pendiente tanto esa cadena PC como NRO GPU/Switch. El renderer y candidato actuales se conservan; ninguna integracion a la linea principal hasta validacion por Investigador y E1.
