# Cierre de inventario/enlace #426/#574 en banco host

Rama e1/gc-bank-link-closure sobre el cierre terminal independiente
[02cb8240](https://github.com/aignis/mele-nx2/commit/02cb824069019e112eeb34f2a28d73f02d9c7fda), cuya base es
[a51363f2](https://github.com/aignis/mele-nx2/commit/a51363f2dc448332c2fc634b8ffa757907d45b7c).
No modifica el GC preventivo de E3, la integración ni un NRO. El banco es G3 real
VMA/SlotVector, enlazado con el conjunto renderer del control; no certifica por
inferencia otro ELF de un banco anterior ni el resultado funcional de R1/G1/G2.

## Resultado medido

- 2.009 objetos CDB escaneados; 1.990 fuentes efectivas congeladas antes de compilar.
- 31 cabeceras generadas con SHA; 203 consumidores de esas cabeceras reconstruidos.
- 18 objetos adicionales se reconstruyen porque su payload histórico tiene más de
  un origen posible. Total: 221 objetos de clausura, incluidos los 19 de Sirit.
- Inventario efectivo del mapa: 395 .o directos (incluidos 5 CRT del driver) y 1.646
  miembros de archivos. Contribuyen 84 archivos: 82 explícitos y 2 implícitos del sistema.
  Los 121 archivos explícitos de la orden contienen 2.092 miembros potenciales; esa
  cifra no se confunde con los que contribuyen al ELF final.
- 29.562 registros de secciones de entrada contrastados; 26.757 rangos asignables
  dentro de las secciones asignables del ELF. Los no asignables se inventarían sin
  tratarlos como memoria cargada. La asignación se decide por SHF_ALLOC de LLVM JSON,
  no por prefijos de nombre. No se afirma igualdad byte a byte de rangos relajados
  o reubicados por el enlazador ni de FDEs transformadas.
- 298 registros de símbolos/aliases críticos cotejados entre mapa y nm del ELF
  (296 tuplas símbolo/dirección/proveedor distintas): RefreshFlatBuf, Sirit::Module,
  UniqueBuffer::Create y los hooks de diagnóstico. Sus proveedores son reconstruidos
  y sus dependencias incluyen las cabeceras de layout actuales. Ningún consumidor
  de layout queda sin reconstruir; cero bypasses de Info/Buffer/Sirit hacia solo
  la cabecera original. Los 2 cuerpos .cpp de diagnóstico embebidos coinciden con 02cb8240.
- Prueba GPU PASS con VMA real, RAII/movimientos, BDA y SlotVector >2048 entradas;
  cero VUID nuevos. Se conserva únicamente VUID-VkDeviceCreateInfo-pNext-pNext del control.

ELF SHA256: f95e90ffbe07147a04d38e1ec4fc01a4ffddba85759325837a031614c2f3a013.
Mapa SHA256: 56946180d4503d198fd0d715352263519c38426da827c8b818b888c97b84ba02.
Banco final: /home/icasula/e1-gc-link-closed-final-20261124.
El módulo de parada VMA/BDA y sus inyecciones son la entrega 02cb8240; esta entrega
no convierte el PASS de asignaciones normales del banco GPU en una inyección GPU.

## Procedencia y controles negativos

La receta nueva deriva de t8_gc_g3_test.py en a51363f2. Usa las aristas de Ninja y
la CDB, compara bytes reales de cada miembro con sus posibles objetos origen y
nunca selecciona por basename sin ese contraste. Las copias de los archivos llevan
nombres únicos por ordinal; se conserva orden y bytes antes de reemplazar únicamente
los objetos reconstruidos. El mapa final puede así nombrar cada miembro sin ambigüedad.

Si varios objetos históricos producen el mismo payload, no se certifica aquel origen:
se exige reconstrucción fresca desde las entradas ordenadas de la receta de Ninja,
solo cuando la lista completa de miembros coincide. La clausura añade esos objetos
por obligación y el finalizador rechaza un miembro marcado ambiguo sin reconstruir.
Un objeto explícito desconocido no desaparece de la selección: bloquea antes del enlace.

Cuatro pruebas unitarias PASS incluyen el rechazo de un .o real desconocido y de un
archivo real con nombres/payloads duplicados y dos orígenes; también bloquean la
finalización si se omite reconstruir el ambiguo. Cubren alias de dependencias y nombres
de sección >256 caracteres con sus flags. El ELF/mapa real se comprueban después.

Las seis bibliotecas FFmpeg son precompiladas: su procedencia es binaria, no CDB de
cada TU. Coinciden byte a byte con el ZIP local de release y con el gitlink ffmpeg-core
fijado por f952. Se conservan SHA y ordinales; no aportan proveedores de los layouts
modificados del proyecto. No se presenta una lista blanca genérica como procedencia.

Los dos archivos implícitos son libc++experimental y libc_nonshared: se acreditan con
la expansión -### de Clang, la biblioteca solicitada o el linker script real de libc,
miembro único, SHA del archivo/payload y propiedad del paquete instalado. Los cinco CRT
se comprueban contra las entradas que realmente añade el driver. No se admite cualquier
archivo bajo /lib o /usr/lib por el mero hecho de estar en esa ruta.

## Evidencia publicada

- effective-inputs.json: todas las entradas que contribuyen secciones al mapa, con
  payload/archivo SHA, origen, comando, cabeceras y ordinal histórico cuando aplica.
- origin-recipes.json y executed-*-commands.json: comandos realmente ejecutados para
  reconstruidos/custom; para reusados se identifica la receta CDB del control y sus
  bytes, sin atribuirles una reconstrucción nueva.
- layout-consumers.json, layout-headers.json y source-hashes.json: clausura y huellas.
- layout-provider-verification.json: proveedor/dirección/cabeceras de los símbolos críticos.
- artifact-manifest.json: rutas reales, SIZE/SHA del mapa, ELF, manifiestos completos,
  dependencias y log de ejecución, conservados en ext4 fuera del repositorio.
- recipe-hashes.json refleja la instantánea inicial ejecutada. delivered-tool-hashes.json
  identifica los verificadores entregados, que incluyen las comprobaciones finales de
  rutas/entradas implícitas. Las órdenes concretas de compilación/enlace están guardadas.

Los tipos numéricos/offsets ABI de un probe aislado no se usan como criterio de cierre;
la prueba aquí es la consistencia de cabeceras/consumidores/proveedores del ELF citado.
No se mide coste guest ni se valida GC preventivo con esta prueba G3.

## Qué sigue pendiente para E2 en Switch

Este PASS es de host, no del enlazado Switch. E2 debe inventariar su .rsp/.o/.a reales,
resolver procedencias y cabeceras con sus propios comandos/defines SDK, reconstruir
cada consumidor de layout también dentro de archivos y contrastar mapa/ELF finales.
No debe trasladar offsets, CDB ni listas de objetos del banco host como prueba ARM.

La composición usará el overlay terminal separado de 02cb8240, sin aplicar además el
inyector legado basado en ASSERT de buffer.cpp ni compilar aparte el .cpp de diagnóstico
ya embebido. Debe comprobar proveedor único de init/report/fatal, IDs de sesión reales
antes del allocator, apertura y persistencia de los journals en SD, las dos inyecciones
de fallo, check_nro y auditoría ISA del binario final. Los dos TUs devkitA64 de 02cb8240
pasaron ISA, pero no sustituyen esa auditoría completa ni autorizan integración/despliegue.

## Reproducción

```
T8_BUILD_JOBS=2 python3 scripts/t8_gc_link_closed_test.py /home/icasula/gc-closed-NEW
python3 -m unittest tests.test_t8_link_inventory -v
```

El banco preservado se terminó por etapas sobre el mismo ELF ya enlazado: finalizador,
launcher GPU y verificador, sin repetir la compilación tras corregir el lector de
metadatos. Para revisar esos pasos se ofrecen t8_finish_link_bank.py,
t8_run_link_bank.py y t8_verify_link_bank.py. No se sobrescriben los inputs del control.
