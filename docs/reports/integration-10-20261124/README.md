# NRO 10: composicion congelada y entrega

Listo para E4: `V:\masseffect\me1-sw2\dist\10-ME1-videocore-gc-profile-oom.nro`.
179.671.096 bytes; SHA-256 `d6dc29d7a3e3b19ea7275a200644eeec67045aa1fadc2c8a58ada8e591de48bc`;
build_id real `c5f56c8fa91d45a0a34838936f61c4d3`.
La copia compartida se verifico por lectura completa; 07, 08 y 09 conservan sus hashes.
[Manifiesto de entrega](delivery-manifest.json), [manifiesto real NRO/ELF](nro-build.json).
FTP y validacion en Switch quedan a cargo de E4/usuario; este informe no los declara completados.

## Fuentes y alcance

Composicion [97e78b9c](https://github.com/aignis/mele-nx2/commit/97e78b9cfb32748e8a566d252922d182f3eb3031); ultimo commit de fuentes [cd35717c](https://github.com/aignis/mele-nx2/commit/cd35717cbb3a397bb0d969a4fc92f9651598f55f), sobre la integracion oficial.
Plan exacto y hashes de entradas: [composition-plan.json](composition-plan.json),
[source-hashes.json](source-hashes.json). Se integran [bc421788](https://github.com/aignis/mele-nx2/commit/bc4217888348602681bc43aab39470e832bee4e3), [f50dad55](https://github.com/aignis/mele-nx2/commit/f50dad5545336608e761b49140c3c434e4ef58d8),
parada VMA/BDA [02cb8240](https://github.com/aignis/mele-nx2/commit/02cb824069019e112eeb34f2a28d73f02d9c7fda), drenaje normal/prioritario [428560b4](https://github.com/aignis/mele-nx2/commit/428560b4c4d6bd44fcafa643a4f8e3f655c74c85), VMA JSON [7abf0315](https://github.com/aignis/mele-nx2/commit/7abf03150b261f44a904a849484671b4f103e924) y contrato [9c37e40b](https://github.com/aignis/mele-nx2/commit/9c37e40ba0c25125a03a9c69e6f5272d45dee599).
La aceptacion interna #622 habilita el alcance congelado #621 sin auditor externo adicional.
Los contadores opcionales y el resto de COVERAGE.md quedan diferidos; no hay ampliaciones de E3 posteriores al corte aceptado.
Se conservan audio `ME1_AUDIO=1`, HUD, #5047, 1080p/GetExtent, Plus+Minus, runtime cooperativo y `-O2`.
Las ramas nativas experimentales y B1/B2/B3/B4/B6 experimentales quedan fuera.

Los overlays se aplican juntos: base oficial y G1/G2/G3/G4 preventivo/trace;
drenaje aceptado; fatal del punto 2; JSON VMA; `t8_gc_trace_fatal_overlay.apply`;
interruptor SD antes de seleccionar victimas, despues del muestreo seco y del ScopeExit del tick.
El corte de GC expulsa exclusivamente buffers completamente limpios, sin referencias vivas,
sin escrituras GPU pendientes ni exposicion DMA que los invalide. No incorpora recuperacion/reintento G4.

## Interruptor SD

`sdmc:/me1/gc-preventive.txt`: `1` activa y `0` desactiva el GC preventivo de buffers.
Archivo ausente, invalido o demasiado largo mantiene el valor predeterminado **activo**.
La lectura es acotada, una vez antes de activar el guest. `GC_MODE` registra valor efectivo,
fuente y errno con build/run/tick al inicio y en las muestras de perfilado.
Desactivar GC mantiene muestreo seco, avance del tick, GC de texturas y drenaje de callbacks.
Primera prueba de consola con GC activo; segunda ejecucion comparable GC OFF solo si resuelve una duda concreta.
Crecimiento sostenido y pico de fusion pueden coexistir; pasar la cartela acredita ese recorrido.

## Construccion y cierre ABI exactos

[Comando ejecutado](build-command.sh), [log](build.log), [biblioteca](library-manifest.json).
Archivo privado: 155.225.310 bytes, SHA-256 `c921ea108af4c0a83617c505d4f27acf4ec130892b418833ef020300d550b2c5`, 185 miembros.
Se recompilaron 123 miembros con sus cabeceras reales, incluidos todos los consumidores de layouts shader/Sirit,
y 53 objetos runtime: 176 proveedores frescos. Los 3.149 proveedores externos heredados se identifican
individualmente por ruta/miembro y hash exacto del 09 aceptado (corpus, SDK y 62 miembros terceros privados).
No se acepta un miembro desconocido por pertenecer a una carpeta.

La herramienta [24a374e4](https://github.com/aignis/mele-nx2/commit/24a374e4f3a0f5e69b02f3cd5ca8b2c49ab9d12c), adaptada al SDK y al ensamblador real, verifica los recibos de compilacion/enlace,
mapa, TLS, cierre de layouts y transformacion post-link contra el ELF y NRO exactos:
[resultado final](abi-final.json), [catalogo](abi-link-catalog.json), [registro](abi-registry.json),
[procedencia externa nombrada](abi-named-external-provenance.json), [layouts](abi-layouts.json),
[transformacion ejecutada](abi-postlink-transform.json), [receta de enlace](abi-link-recipe.json).
Los recibos se conservan en [private-compile-receipts](private-compile-receipts/) y
[runtime-compile-receipts](runtime-compile-receipts/).
Los 18 controles negativos rechazan miembros ambiguos, objetos desconocidos, cabeceras obsoletas,
TUs generadas omitidas y cambios de mapa/ELF/manifiesto: [resultados](abi-negative-controls.json).
Las excepciones externas heredadas estan ligadas a bytes previamente aceptados del 09 (#584);
no implican una nueva aprobacion externa posterior al congelado #621/#622.

Se repitio capture() con argv exacto de make para lift_dispatch_support.S:
[prueba](abi-assembly-proof.json). El segundo sondeo coloca `-x assembler` inmediatamente
antes de input.s y une dependencias del primer `-M`; conserva includes CPP/assembler/incbin.
El recibo de nro_filelist.o contiene el .S original y el filelist.txt real, sin temporal:
[prueba](abi-filelist-proof.json).
Las dos copias de la cabecera C ABI difieren solo en comentarios; se inventarian sus rutas fisicas
y se verifica igualdad de declaraciones: [prueba](abi-c-header-equivalence.json).

Ajustes minimos del SDK: alias temporal nx_u128 y extern C en el include SVC de t8_gc_request.h;
escritura posicionada por lseek+write en descriptores JSON independientes serializados en Switch,
porque libounce no expone pwrite. Host mantiene pwrite; [control ASan/UBSan de seek/write](seek-write-evidence/).
No cambian layouts ni politica de seleccion.

## Verificacion

- [check_nro](check-nro.log): PASS sobre NRO y ELF transformado exactos.
- [ISA](isa-audit.json), [comparacion heredada](isa-comparison.json): PASS, cero instrucciones prohibidas y 0 MRS TPIDR_EL0.
  Se conservan las mismas 25 observaciones SME/SVE de 08/09. `__aarch64_have_sme` vale cero en segmento de solo lectura.
  Cinco CNTD del unwinder conservan alcance heredado con alcanzabilidad no demostrada; no se afirma que esa guarda los cubra.
- [Simbolos/enlace](symbol-audit.json): proveedores unicos; lift_2c0.o, lift_session.o y lift_profile_integration.o una vez cada uno.
- [Perfilado/persistencia](profile-regressions.log): PASS; incluye cuotas, fallos y cierre unico, y objetos devkitA64 O2/ISA.
- [Modo GC](gc-mode-tests.log), [controles](gc-mode-evidence/): PASS con prefijo generado real, avance del tick y muestreo seco conservados; control negativo detecta omision del interruptor.
- [QEMU](qemu-result.json): PASS hasta IME en 491,681815 s, 3.155 flips; UNMAPPED/BAD_FREE/STACK_CHK=0.
  PID 929277 ya terminado. Comando/build/log en [qemu-build.json](qemu-build.json), [qemu-run.log](qemu-run.log)
  y `/home/icasula/e2-10-qemu-gate-20261124/formal-run/gate/0/qemu.log` (SHA-256 en resultado).
  El controlador detiene al ver IME; rc=124 del wrapper no es fallo guest.
  Puerta formal del corpus CPU/runtime 466 con VC mock: no ejecuta renderer Switch, NVK ni SVC Horizon,
  y no mide mejora de FPS del juego.

ELF final: 362.521.952 bytes, SHA-256 `4012a277601d802b4b45ecd91aed170e0a36b2f0b5bcb65dd838271f665f404c`.
Biblioteca, ELF y mapa permanecen en las rutas ext4 que figuran en los manifiestos;
el NRO y sus manifiestos se copiaron a dist compartido. [Hashes de evidencia](artifacts.sha256).
Coste NVK/SD, afinidad efectiva, contenido grafico y limite/binding del descriptor de destino requieren consola.
Las series VMA describen bloques/subasignaciones, no presupuesto real del driver cuando falta memory_budget.
