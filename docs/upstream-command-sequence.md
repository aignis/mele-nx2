# Liverpool: indirecto, WAIT_REG_MEM y escritura (E3, 2026-11-22)

Corte sobre 798c8cc, rama e3/upstream-switch-experiment, raiz comprobada V:/masseffect/me1-sw2/out/wt-e3-vcore. Solo se editan el builder propio, scripts/upstream_command_overlay.py y renderer/offscreen/upstream_command_sequence.cpp. El overlay genera copias locales; ni C:/src/shadPS4 ni los candidatos se modifican. Se conservan los nueve archivos compartidos inventariados en el corte anterior.

## Reutilizacion y accesos adaptados

Se conserva Liverpool::ProcessGraphics, sus coroutines, scheduler CPU, SubmitGfx/SubmitDone/WaitGpuIdle, la decodificacion PM4 y la semantica de chain/retorno. No hay Rasterizer ni operaciones Vulkan en el banco. Se reutiliza el puente Core::Memory y GuestMemory existentes en 798c8cc; no se crea parser ni cache paralelos.

Nuevos accesos del overlay:

- GFX INDIRECT_BUFFER, rama normal: leer ib_size dwords por Core::Memory::CopySparseMemory a vector propio y pasar su span a la recursion upstream.
- GFX INDIRECT_BUFFER, rama chain: leer el siguiente buffer a un vector temporal y trasladar su propiedad a la coroutine antes de reemplazar dcb. No se reescriben sus paquetes.
- GFX WAIT_REG_MEM, memoria: leer un u32 mediante Core::Memory::CopySparseMemory y entregar el valor a PM4CmdWaitRegMem::TestValue. El switch de funcion, ref y mask es el texto upstream conservado; Test original delega en ese mismo switch.
- GFX WAIT_REG_MEM, registro: acceso a regs original, con comprobacion de limite en modo externo. Esa rama no se ejercita en este banco.
- Plataforma sin VideoOut: no invocar vo_port cuando es nulo. En memoria externa no se aplica la optimizacion de labels de VideoOut, que compara punteros host; se conserva el bucle YIELD_GFX y su comparacion. No se sustituye la espera por exito ni se implementa timeout que permita continuar.

WRITE_DATA sigue usando la adaptacion de 798c8cc y su longitud original. Datos invalidos fallan mediante el callback de la plataforma del banco, que escribe ACCESS_REJECTED y termina explicitamente con 41. Se comprueba previamente que los destinos y el final del respaldo siguen intactos y writes=0; de lo contrario devuelve 42. Este fallo terminal es politica del ejecutable standalone, NO recuperacion de errores por submit en el runtime. El puente generico sigue devolviendo false/lanzando excepcion; la recuperacion en la coroutine y propagacion al guest permanecen pendientes.

## Prueba y resultados

    python scripts/build_upstream_memory_bridge.py --sequence --upstream C:/src/shadPS4 --historical V:/masseffect/me1-sw2/out/upstream-submit-first --out out/e3-command-sequence-fixed

El comando compila dos TUs upstream adaptadas y el main; enlaza objetos offscreen y archive historicos, sin reconstruir el backend completo. out/e3-command-sequence-fixed/results.json conserva comandos, hashes y resultados; upstream-bridge.patch conserva el diff completo contra los archivos upstream efectivos, incluido el puente del corte anterior.

Cinco casos pasan sus veredictos:

- normal: IB guest 0x23ff0 contiene WAIT y WRITE_DATA; cruza dos respaldos host separados. DCB padre contiene IB y otra escritura. Se recuperan ambos payloads y orden Inner,Outer tras esperar. Exit 0.
- chain: mismo IB, bit chain activo. Solo cambia Inner; el destino Outer del buffer padre permanece sentinel. Exit 0.
- invalid-ib: IB empieza en 0x27ffc y pide 52 bytes, excediendo el respaldo. ACCESS_REJECTED read, destinos intactos, cero escrituras, exit 41.
- invalid-wait: WAIT lee 0x28000, fuera de los mapas. ACCESS_REJECTED read de cuatro bytes, destinos intactos, cero escrituras, exit 41.
- invalid-write: WAIT ya satisfecho y WRITE_DATA pide ocho bytes desde 0x27ffc. ACCESS_REJECTED write, comprobado incluido el fragmento final potencialmente escribible, cero escrituras, exit 41.

Para los positivos, el productor espera al menos ocho lecturas del label inicial cero mediante condition_variable. Bajo el mismo mutex comprueba ambos destinos y writes=0; escribe despues 0x13, espera otras ocho lecturas y vuelve a comprobar ausencia de escrituras. Finalmente publica 0x114; con mask=0xff y ref=0x14 la comparacion upstream pasa. El callback de escritura exige que la publicacion ya ocurriera y el valor actual satisfaga la comparacion. No se usa sleep como evidencia de orden; los diez segundos son solo limite de fallo del banco. El numero exacto de polls varia con el scheduler host y no forma parte del veredicto determinista.

El mutex del adaptador serializa lectura del label y escritura del productor: el ensayo no introduce una carrera C++ usando memcpy concurrente. Las lecturas/escrituras de verificacion se hacen bajo ese mutex o despues de join. Primer intento fallo al construir headers PM4 sin constructor por defecto; se corrigieron inicializadores y Assign del bitfield, sin cambiar fuentes upstream. out/e3-command-sequence conserva ese error de compilacion; solo el directorio -fixed contiene la entrega ejecutada.

## Ownership y limites

El main conserva DCB, backing y contexto del adaptador hasta destruir Liverpool. El vector de un IB normal pertenece al frame de la coroutine padre y sobrevive sus suspensiones mientras el hijo ejecuta WAIT. En chain el frame conserva el vector de comandos sustituto; primero se copia el siguiente buffer y despues se libera el anterior. WaitGpuIdle espera el contador de tareas; el destructor request_stop/join termina el worker antes de retirar callbacks o liberar memoria. Los spans que recibe ProcessGraphics apuntan a esos buffers vivos.

El IB se copia cuando se encuentra, no al momento de SubmitGfx; este banco usa comandos inmutables durante el submit. No acredita coherencia de PM4 automodificable ni REWIND, snapshot transaccional de todos los recursos, ownership del runtime vivo o equivalencia ante mutacion concurrente de IB. Hay copia O(tamano IB) y vector por nivel de recursion; el limite de veinte bits del paquete limita cada IB a menos de 4 MiB, pero no hay presupuesto agregado ni control de ciclos/profundidad. No se acredita rendimiento representativo.

Accesos directos que siguen sin adaptar o sin validar: CE indirectos y DUMP_CONST_RAM, ASC indirectos/WAIT/WRITE_DATA y read_addr de sus colas, PM4CmdMemSemaphore, REWIND.Valid, RELEASE_MEM, descriptores y SRT/shader params, Buffer::Copy desde direccion reinterpretada, PageManager/protecciones y memoria de imagenes. EOP/EOS usan rutas mixtas que requieren inventario y validacion propios: no se acreditan aqui por interceptar TryWriteBacking. La extraccion TestValue no convierte automaticamente otros llamadores Test a memoria no identidad. El escaneo direct-access-candidates.json es un inventario textual de candidatos, no certifica exhaustividad ni que cada cast sea guest.

No se ha probado WAIT de registro, otras seis comparaciones distintas de Equal, CE/ASC, IRQ/VideoOut, ciclos, paquetes truncados ni cancelacion de una espera insoluble. No se inicia Rasterizer, BufferCache ni GPU; draws=dispatches=0. sparseResidencyBuffer=0 de Switch sigue bloqueando la ruta original de arenas, pendiente alternativa de E2. El resultado no acredita cadena draw->compute->draw ni ejecucion Switch. Renderer y candidatos conservados; integracion pendiente de validacion independiente y E1.
