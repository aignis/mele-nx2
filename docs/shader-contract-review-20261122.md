# Seleccion exacta y solicitudes reproducibles, 22-nov

Responsable E1. Implementacion local comprobada en el alcance descrito; bloque
todavia parcial y revision del Investigador pendiente. No hay otro candidato de
consola ni transferencia FTP. Presupuesto de texturas y tiempos por fase esperan
el cierre de este bloque. La entrega F22 de ce384342 se conserva intacta.

## Seleccion

StageSpecialization exige bitset identico, listas de recursos del mismo tamano,
bindings de inicio y la comparacion semantica completa que ya realizaba upstream.
Los slots nulos dejan de actuar como comodines. La comprobacion se aplica tambien
al camino de lista/flatbuf/draw-spec de la API; el hash sigue siendo un prefiltro,
nunca el veredicto. El paquete y las caches graficas/compute del replay usan esta
misma comprobacion. Los recursos se consultan otra vez con user_data actual.

El contrato del traductor pasa a f5; cambian los IDs PC/AArch64 reproducibles y los
paquetes se deben regenerar. El formato binario interno mantiene su layout; el
contenedor es ME1SPK03. La identidad primaria sigue siendo etapa/GCN/perfil, sin
direccion ni runtime bruto. Una deserializacion usa la direccion actual.

Comprobaciones PC y AArch64/hosrun: ambas ordenaciones del paquete y de la lista
de cache, con ocho selecciones por arquitectura. Cubren dos variantes runtime del
CS real y las dos solicitudes VS 0005/0688 del corpus de 995. Se conserva la
comparacion de consultas de recursos y flatbuf; no se sustituye por igualdad SPIR-V.
El control que pone a cero descriptores de una tabla SRT real rechaza la reutilizacion
por diferencia de bitset. Esto prueba seleccion, no la ejecucion GPU de recursos
nulos. Esa semantica no se considera validada ni se habilitan comodines.

## Lecturas y primer miss

Una lectura del probe ausente de la evidencia lanza probe_uncaptured_read con
direccion/tamano. Una lectura fallida registrada devuelve false. Una lectura
registrada con bytes cero devuelve esos bytes y true. No se fabrica un fallo guest
para compensar un archivo incompleto. El productor comprueba tambien el estado
del probe despues de llamadas cuya API puede capturar excepciones.

Los primeros misses conservan registros Liverpool, user_data, direccion y flip,
runtime y perfil efectivos (incluidas sus modificaciones por paquete), motivo,
detalle, contrato y lecturas observadas durante traduccion y reconstruccion de
recursos. Los registros se contrastan con direccion/user_data antes de acreditar
completitud. RAM: hasta 2 MiB por transcript, 4.096 lecturas, 1 MiB por lectura,
65.536 registros y 8 MiB de evidencia retenida total. Son limites de la evidencia,
no una medicion del heap total ni de su pico transitorio. Un recorte no se presenta
como solicitud reproducible. Un registro incompleto puede ser sustituido por el
primero completo de su motivo; uno completo queda retenido.

Las categorias en RAM son code_absent, variant_incompatible, contract, blob,
compile_failure e identity_read. Los fallos de compilacion tienen contador propio;
el registro conserva tambien la causa primaria del miss y el error de traduccion.
Una variante invalida del blob no se etiqueta como especializacion incompatible.
El modo normal conserva respaldo y admision RAM; los negativos se invalidan por
contrato/paquete y se vuelven a contrastar con sus lecturas. Los controles de
reubicacion, runtime incompatible, restauracion y mutacion tras negativo pasan en PC.

Al cerrar ordenadamente se exportan los registros RAM, despues de unir al worker,
a `sdmc:/me1/shader-miss-<tick_ns>-<motivo>.me1req`. El camino del miss no escribe
en SD. Los nombres efectivos y los errores de guardado se vuelcan mediante los
contadores RAM, aun con DIAG OFF. El cierre abrupto puede impedir exportarlos.
Los contadores AArch64 comprobados admiten valores superiores a 4 GiB. La escritura
real en una SD de consola sigue pendiente; hosrun acredita el recorrido de archivo
del formato/productor y el banco Linux/QEMU el volcado de contadores DIAG OFF.

ME1REQ03 empieza por magic de ocho bytes y SHA-256 hexadecimal de 64 bytes del
resto. El cuerpo contiene, en este orden, cadenas destino/contrato; siete u32 de
motivo/completo/intento/recorte/etapas/flags; u64 direccion/flip; cadenas clave/detalle;
tamano y bytes del runtime; tamano y bytes del perfil; 16 u32 user_data; cantidad y
registros; referencias de recursos/flatbuf; cantidad y lecturas (u64 direccion,
u32 tamano/ok y datos si ok). Los enteros son little endian. Runtime/perfil tienen
ABI nativa explicita: destino, contrato y tamanos deben coincidir con el productor.
La ruta principal es Switch -> productor AArch64 hosrun. No se exige consumir un
miss Switch con un productor PC. El lector limita el archivo a 4 MiB. Una captura
strict sin traducir puede ser parcial y el productor la rechaza; una traduccion
fallida queda como diagnostico, no se presenta como variante compilable.

Hosrun crea dos misses nativos, recompila ambos desde sus archivos con recursos
coincidentes y crea/verifica su paquete con cero traducciones de verificacion.
Doce controles negativos conservan digest correcto cuando corresponde: contrato,
destino, evidencia incompleta, layout runtime, limites de registros/lecturas,
user_data incongruente, lectura ausente, referencias de recursos/flatbuf alteradas,
truncamiento e integridad. El productor no deja paquetes parciales. NRO/ELF de
los bancos pasan check_nro.py; no son el candidato del juego.

## Corpus y dependencia aun abierta

La entrega de E2 en `out/e2-shader-corpus/recheck-8df/results.json` fija
8df7d14746629bad0431b7ea95af658d5c3ed388. El productor nuevo genero 995 solicitudes,
resolvio 179 y fallo en 0179; 816 quedaron sin verificar. El productor antiguo paso
995 con su identidad anterior. Ese PASS no valida la seleccion actual ni f5.

Los IDs 0463/0498 aqui se refieren a `final/sdmc/requests` y su indice de 953, no
a esos mismos ordinales del indice de 995. Su GCN es c5f56009..., CS 56e34800.
Provienen de las capturas 018/022 (ambos replays terminaron con error). El probe
antiguo 0463 no registra la lectura de compilacion de 256 B en 4b900000, solo
lecturas de 4 B. El nuevo lector lo rechaza. El banco reutiliza ahora el parser y
reader Capture del replay, extraidos sin cambiar sus cuerpos, para recapturar
las lecturas reales de compilacion. 0463 y los dos VS se recapturan y conservan
sus referencias de consultas/flatbuf. La recaptura independiente de 0498 falla
esa comparacion; su referencia antigua NO se acepta ni se reemplaza para dar PASS.

E2 identifica ademas 0175/0179 como otro par con direccion diferente. Sus dumps
de Info solo difieren en los bytes 8..11 (gcn_shader_info.pgm_hash); runtime,
perfil, bitset, recursos y flatbuf volcados coinciden. Las tres palabras SPIR-V
diferentes pertenecen exclusivamente a OpString, opcode 7, que contiene ese hash.
La firma actual de consultas incluye pgm_hash y por eso no equivale a una firma
puramente funcional de bindings. Evidencia en legacy-reference-analysis.json.
No se ha relajado esa comparacion ni cambiado pgm_hash para hacer pasar el banco.

Se solicita al Investigador contrastar 0498 con su captura 022 y sus referencias,
y resolver el contrato de pgm_hash/reubicacion antes de otro intento de ese par.
La seleccion exacta no implica conservar un hash de metadatos ni acredita por si
misma correccion visual. Tampoco se acredita cobertura total de 995 ni la causa
de los dos misses antiguos de consola, que no tienen solicitud completa.

## Reproduccion y cierre

Desde el worktree, con bibliotecas locales del contrato f5 reconstruidas:

```powershell
python scripts/check_shader_contracts_pc.py --source V:/masseffect/me1-sw2/out/e2-shader-corpus --out V:/masseffect/me1-sw2/out/shared-contract-check/pc-checked
```

```bash
bash scripts/check_shader_request_hosrun.sh <pc-checked>/cs-0463.me1req /tmp/me1-hos-build/src/hosrun <salida-native> <pc-checked>/vs-0005.me1req <pc-checked>/vs-0688.me1req
bash scripts/check_shader_runtime_objects.sh <salida-objetos>
```

Los bancos no usan Vulkan/GPU. Los objetos de produccion Switch compilan por
separado, sin enlazar otro NRO del juego. Procedencia y hashes resumidos en
`shader-contract-results.json`; logs en `out/shared-contract-check`.

Cierre pendiente: validar 0463/0498 con evidencia completa, repetir las 995 sin
deduplicacion con el contrato final, revision independiente y consola. Solo
despues continuar M1/texturas y WorkScope. L1, M2, ComputeImageCache general,
submits sin draws, tours y corpus/preconstruccion de pipelines siguen abiertos.

## Resolucion recibida del orquestador, 22-nov 19:46

El Investigador confirma que 0498 procede de la captura 022 fallida, con SRT a
ceros. Queda conservada como regresion negativa; no se le exige validacion visual
ni se sustituye su referencia para dar un positivo. Para 0175/0179, direccion tras
Rebind, especializacion y recursos efectivos coinciden; pgm_hash y OpString son
metadatos diagnosticos. Fuente: out/e2-shader-corpus/recheck-8df/ps-diagnostics/result.json.
Esa distincion se mantiene sin relajar la comparacion semantica.

Esta entrega de codigo queda cerrada a revision, sin mas cambios de shaders en
el bloque de integracion MMX/documentacion. Solicito al Investigador revisar
86e8e00/2a65043: seleccion exacta compartida, reconstruccion de recursos y
ME1REQ03, motivos, limites, invalidacion de negativos y modos. La cobertura de
995, la normalizacion diagnostica del verificador y la validacion grafica no se
consideran acreditadas por el cierre de esta entrega. F22 permanece intacto.

## Integracion posterior a revision favorable
Parches funcionales aplicados sobre caaefc3, sin cambiar f5 ni seleccion exacta.
Banco PC PASS. Repeticion nativa de 995 bloqueada antes de generar por lectura
ampliada de 256 bytes ausente en el transcript. contains se verifica por lectura;
0498 tampoco refresca desde el transcript anterior bajo esta frontera ampliada.
No se adopta el PASS f4 como f5. Evidencia y hashes en
functional-runtime-integration-results.json. Se solicita revision integrada y
resolucion de esta discrepancia de cobertura antes de acreditar 995.
