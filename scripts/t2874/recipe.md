# T2874 — receta aislada C++ (sin candidato ni composición)

Base: integration/me1 d756acd9ad3ba0cab0877cafb0dec3c987e0f774;
selección efectiva F4-V1+T2592: out/t2643/identity.json.
No usar T2698, R3, LTO experimental ni ascendencia de esas ramas.

1. Congelar el inventario antes de generar:
   `python scripts/t2874/pipeline.py inventory --repo V:/masseffect/me1-sw2 --out V:/masseffect/me1-sw2/out/t2874-inventory.json`.
   Revalida todos los objetos/archivos seleccionados y las 466 entradas del
   input-manifest de T2213 más guest_image.bin. En Linux usar /mnt/v/… .
   El resultado conserva comando de enlace, hashes, clasificación, generación
   anterior y entradas efectivas. No publica código del juego ni binarios.

2. Candidato de E1: fijar repositorio, commit completo, hash remoto, árbol limpio,
   blobs de todas las fuentes del generador, receta de construcción y SHA del
   ejecutable. Reutilizar el control fuente/blob de scripts/t2354/generate.py;
   NO ejecutar su relift ARM64. Sustituir su comando por el CLI C++ de E1.
   Conservar parámetros semánticos T2592/F4 (TSO=false, flags, atomics), imports,
   8300 sitios jump-table/inventory y los 466 inputs del manifest. No omitir
   guest_modules_synth: se necesita salida C++ explícita o rechazo de cobertura.
   El contrato exacto del CLI queda pendiente del candidato, sin inventarlo.

3. Crear plan JSON con base_identity_sha256, generator_commit,
   generator_sha256, input_manifest_sha256, generation_command (argv),
   object_root=/tmp/me1-build/t<numero>-cpp y jobs. Cada job declara replaces
   (ruta exacta del inventario), source (.cpp), object, command (argv g++),
   depfile, receipt, transform_spec. required_guest_symbols contiene TODOS los
   entrypoints del corpus control (nm --defined-only, filtrado según ABI del
   emisor); forbidden_symbols contiene los entrypoints del puente antiguo que
   E1 sustituye. No basta exigir solo el símbolo del piloto. Los ocho objetos
   puente enumerados en pipeline.py son sustituciones obligatorias mínimas;
   cualquier otro runtime usado como fallback debe incorporarse al plan y a la
   denylist al fijar ABI. Los 60 objetos runtime restantes no son corpus C++.
   `python scripts/t2874/pipeline.py validate --inventory INVENTARIO --plan PLAN`.
   El validador exige los 466+8 reemplazos, C++, outputs únicos y directorio
   inexistente. No autoriza ni inicia compilación.

4. Generar en directorio de fuentes nuevo y persistente out/<tarea>/generated;
   rechazar si existe. Guardar manifest SHA de entradas, todos los .cpp y headers,
   funciones emitidas y fallbacks/unsupported del emisor. Exigir cero fallback,
   equivalencia del conjunto de entrypoints y resolución completa de imports.
   Crear spec de transformación por objeto: script del generador/adapter con
   repo/commit/git_path, todos sus inputs (guest, metadatos, configuración),
   comando y output. Reutilizar scripts/t1987/compile_with_receipt.py mediante
   --source-repo/--source-commit --generated-source --transform-spec --depfile
   --depfile-repo-root --object --output-receipt -- COMMAND.
   Si se genera todo de una vez, el adapter por objeto verifica el recibo global
   y copia bytes a su fuente privada; no regenerar todo por cada job.
   Usar g++15.2, -mcpu=cortex-a78c+crypto -mtp=soft -fPIE, ABI/hle headers
   acordados con E1 y -MMD -MF; no reutilizar flags ARM64 asm ciegamente.
   Objetos solo en WSL. Recibos/logs y fuentes generadas en out/<tarea>.
   La generación y compilación completas requieren candidato coherente y la
   autorización de compilación completa de #761; esta receta no las ejecuta.

5. Preparar enlace por sustitución exacta sobre command del inventario;
   conservar driver V1, T2592 y runtime no sustituido con sus hashes. Expandir
   response files, prohibir búsqueda implícita de corpus y eliminar cada input
   replaces; incluir todos los objetos nuevos una sola vez. Mantener -Wl,-t y
   mapa completo. No usar Make incremental ni directorio general de corpus.
   NO ejecutar enlace/NRO ahora. Cuando exista candidato autorizado, auditar:
   `python scripts/t2874/audit.py --inventory INVENTARIO --plan PLAN --map MAP --elf ELF --nm /opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm --out RECIBO`.
   Exige selección .o/.a exacta, recibos digest/comando/hash, transformaciones,
   fuentes estables, hashes heredados y entrypoints únicos/puente ausente.
   Completar además auditoría miembros de archivos y referencias indefinidas:
   ningún corpus/puente antiguo puede ocultarse dentro de un archivo heredado.
   Esta auditoría de selección no demuestra por sí sola ausencia semántica de
   fallback dentro de funciones C++; exigir contadores/traps del emisor de E1
   en banco funcional (modo C++ puro, sin selector de retorno al backend viejo).

6. Reutilizar bancos runtime/HLE corregidos scripts/t2862, contratos ABI/callbacks,
   roots ensamblador y QEMU con control/candidata separados; después corpus,
   imports y flujo funcional. ISA, check_nro y prueba física son puertas de una
   composición posterior, no realizadas aquí. No afirmar procedencia global:
   runtime/driver heredados permanecen conservados por hash sin fuente→objeto.
