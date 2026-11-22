# Correcciones locales de runtime

Base caaefc3; parches del Investigador en out/inv-runtime-contracts/fix.

El retorno global shim_ret se preserva alrededor del yield de usleep corto.
El job copia los spans a un array local de 4096 bytes antes del sink y limpia la
cola del productor antes de ceder. Submits durante el sink pasan al siguiente
flip; un flip anidado no puede modificar la lista del job exterior.

Banco integrado (WSL):

    bash scripts/check_runtime_contracts.sh /ruta/a/salida

Compila los fuentes de esta rama y el cambio de contexto real con GCC AArch64,
y ejecuta con qemu-aarch64-static. Tres positivos: retorno 0 tras otra fibra que
escribe 0xdead, estabilidad de spans ante flip anidado y submit conservado para
siguiente flip. Los mismos escenarios reproducen los tres defectos con fuentes
extraidos de caaefc3. Compila ademas lift_dispatch.c y lift_render_job.c con
DevkitA64 para Switch. Logs en out/runtime-contract-integration; hashes medidos
en functional-runtime-integration-results.json. No hubo enlace NRO del runtime
ni ejecucion grafica/hardware; el productor de shaders tiene su NRO independiente.

El snapshot protege la lista de direcciones durante el sink sincrono. No copia
DCB/CCB ni recursos, no permite retener el job tras el callback y no establece
seguridad multihilo. F1/F4, TLS/join, generaciones, materializacion/orden compute,
WAIT y alineacion atomica siguen abiertos. La preservacion local de shim_ret no
es un contrato general de todo el estado HLE a traves de yields.

Solicitada revision independiente de las correcciones y sus limites. Los parches
documentales F3.2 y README ya estaban integrados en caaefc3; no se duplicaron.
