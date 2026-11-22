# Candidato local CPU/M1/FP, 22-nov

NRO nuevo: `out/cpu-link-fp-integrated/candidate/switch/ME1-CPU-M1-FP.nro`.
Manifiesto versionado: `cpu-m1-fp-release-manifest.json`. SHA-256 del NRO:
`8b8f812e3d4afc50c4df8190b5d6068041b3f11884a36ba956b225666e11b9c6`.
133.472.312 bytes. Incluye paquete f5 propio de 995 solicitudes y modo normal;
el respaldo de traduccion vivo conserva CompileSnapshot. No hubo FTP.

El enlace completo incorpora M1, contratos de shaders, helpers de fallo CPU,
shim_ret conservado a traves de yield y snapshots de spans por llamada. La
correccion FP se reconstruye en directorio nuevo junto a todos sus dependientes.
No acredita arranque del juego, graficos o estabilidad de esta combinacion.
F22 archivado conserva sus tres hashes originales y su codigo anterior.
ME1-CPU-M1 prearreglo FP queda como evidencia historica, no candidato vigente.

Se reutilizan el verificador de E2 y check_nro/patch_replay_libgcc canonicos.
Adaptaciones: INPUT de bibliotecas OunceVK, ET_REL con sufijo .a, comprobacion
individual de cada LOAD frente al RSP y fijacion de herramientas/ld real.
GNU ar conserva orden y payload de 100 miembros GCN, renombrando uno ambiguo
en copia aislada. Las fuentes externas y el archivo original quedan intactos.

La guarda captura 535 archivos y 575 miembros seleccionados antes y despues del
enlace, driver/ld y cinco herramientas por hash. Politica y cabecera de 128 bytes
proceden de un plan nuevo, revisado localmente por E1; no de F22. Nuevas entradas
o sustituciones exigen hash exacto. Postlink compara tres segmentos con el ELF,
cinco parches libgcc declarados y atributos CPU/cabecera. Dos NRO alterados
(cabecera y texto) se rechazan. Banco integrado del verificador conserva negativos
de entradas/miembros, maquina, LOAD faltante+duplicado y archivo de nombres repetidos.
No detecta una sustitucion transitoria restaurada dentro del intervalo de enlace.

El corpus enlazado tiene 466 objetos: 465 chunks y module. Se conserva el corpus
historico salvo code_012.o, sustituido por la emision preparada SSE/MMX documentada
en mmx-integration-20261122.md. La procedencia nueva acredita el enlace de esos
bytes; no afirma reconstruccion desde fuentes ni equivalencia de todos los chunks.

Funcion original 0xb9c30 completa: 32 casos reproducibles coinciden x86/AArch64,
25 con cuerpo vectorial y los dos VPMULHUW. Usa el chunk integro y los objetos
reales sw_trampoline/bare_guest_call del build nuevo. Pasan Linux/QEMU y hosrun,
incluyendo FS/base, una extraccion de retorno de pila e integer/float del shim.
Los dependientes no ejecutados terminan explicitamente. El objeto antiguo alcanza
unsupported 0xb9deb esperado: es un negativo, no equivalencia semantica anterior.
Otros 45 cuerpos, rama memcpy corta, todos los efectos laterales, TLS/join,
atomicidad/concurrencia y MMX/x87 generales siguen pendientes.

FP: banco del Investigador reutilizado y versionado; objeto nuevo 36/36,
objeto antiguo y tres omisiones parciales son negativos. ctx_switch coincide en
61 instrucciones con el ELF y su SHA esta en ambos snapshots del enlace.
Ver fp-fiber-integration.md: pendientes Horizon, cruces guest/HLE completos,
politica FP inicial y equivalencia MXCSR completa.

Comandos y artefactos conservados en out/cpu-link-fp-integrated:

    wsl bash /mnt/v/masseffect/me1-sw2/out/cpu-link-fp-integrated/build-plan.sh
    wsl python3 /mnt/v/masseffect/me1-sw2/out/cpu-link-fp-integrated/prepare-guard.py
    wsl bash /mnt/v/masseffect/me1-sw2/out/cpu-link-fp-integrated/build-guarded-v2.sh
    wsl python3 /mnt/v/masseffect/me1-sw2/out/cpu-link-fp-integrated/postlink-negatives-v2.py

Para repetir el enlace guardado hay que apartar el ELF/NRO de salida del target
propio para forzar enlace, preservando plan y politica, y escribir manifiestos
en un directorio nuevo. Nunca borrar candidatos previos. El primer plan completo
emitio aviso de clock skew; se uso directorio nuevo y todas las compilaciones
quedan en plan-build.txt. El enlace guardado posterior termina con POSTLINK_PASS.
Los comandos funcionales usan scripts/check_cpu_chunk.py y
check_cpu_chunk_hosrun.sh (cuarto argumento opcional ME1-CPU-M1-FP).
Hashes de fuentes de checkout, normalizados LF y blobs Git se distinguen.

Pendientes revision independiente del corte, hardware y fallo real flip896 con
sonda. El pico de listas flip2268 y M1 no diagnostican ese incidente. E3 mantiene
su experimento GPU en otro worktree; este NRO usa el renderer de referencia.
