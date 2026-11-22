# Lecturas exactas para fuentes congeladas

Se reutilizan los readers, el compilador GCN/shadPS4 y CompileSnapshot existentes.
La adaptacion consiste en una opcion explicita de lectura, no un nuevo frontend:
GCN_COMPILE_FROZEN_GUEST (bit 3) usa read_guest/read_ctx originales en el scope de
traduccion. El propietario garantiza memoria inmutable durante gcn_compile.
Sin ese bit, replay vivo conserva la copia por bloques de 256 bytes.

CapturedShaderRequest posee su transcript y activa la opcion; desc(..., false)
permite probar la politica viva. El refresco usa Capture::contains por cada
lectura y la captura de fichero congelada. Ausencia sigue siendo error, nunca
cero, recurso nulo ni lectura guest fallida sintetica. Ninguna opcion cambia
bindings, especializacion, seleccion exacta o la identidad primaria del paquete.
El ID derivado de fuentes cambia naturalmente; formato permanece f5.

Comandos desde el worktree principal:

    bash scripts/produce_shader_package_hosrun.sh /ruta/recheck-8df/requests /ruta/hosrun /ruta/salida
    python scripts/check_shader_contracts_pc.py --source ../e2-shader-corpus --out ../shader-frozen-f5/pc/contracts

AArch64: 995 solicitudes originales sin deduplicar, 995 compiladas y resueltas,
cero traducciones de verificacion; check original al generar y firmas funcionales
al reutilizar. PC: SPIR-V identico en fuente completa, politica snapshot retenida,
lecturas exactas realmente ausentes rechazadas y seleccion exacta en ambos ordenes.
0498 del lote953 pasa desde transcript autoritativo; captura022 conserva fallo.

Manifest de fuentes, entradas y artefactos en shader-frozen-f5-manifest.json.
No acredita GPU/hardware ni convierte la captura fallida en valida. F22 y FTP
conservan binarios anteriores. Requiere validacion independiente de la integracion.
