# Relevo fast clear a E3

Corte conservado en V:/masseffect/me1-sw2/out/e2-fastclear/cmake-target. Respaldo Git: worktree V:/masseffect/me1-sw2/out/wt-e2-fastclear-recovery, rama e2/fastclear-recovery-20261123, 7442ae3b36a8f806d9e7dab69f5cdb7db44efd81. Checkout original con metadatos rotos; no reconstruirlo. run-mapping.py figura modificado por normalización CRLF, contenido cotejado con el blob publicado.

Leer VMA-DIAGNOSTIC.md, evidence-mapping.json y V:/masseffect/me1-sw2/out/inv-fastclear-map/REPORT.md. main.cpp es el diagnóstico VMA; main-mapping-previous.cpp conserva el test anterior. inject.cmake configura target f952 con MemoryManager/AddressSpace, renderer y PageManager reales, shim FW_450 y vk_instance_headless.cpp. El antiguo puente de vectores no forma parte del target visual.

Compilación incremental existente: ejecutar cmake-target/build-vma-diagnostic.cmd; sobrescribe build-vma-diagnostic.log y build-vma-diagnostic-exit.txt, por lo que se deben conservar antes o redirigir a nombres nuevos. Equivalente tras VsDevCmd x64: V:/masseffect/me1-sw2/out/e3-fastclear-cmake/tools/cmake/data/bin/cmake.exe --build V:/masseffect/me1-sw2/out/e3-fastclear-cmake/build --target e2_fastclear_visual --parallel 4. Ejecutable en build/e2_fastclear_visual.exe; el diagnóstico anterior usa _Exit(0), no prueba el cierre. No ejecutar mapeos sobre el hueco mientras se espera el dictamen.

GetUsableRegions deja hueco [0x7ffe0000,0x7fff0000), dentro del RT; dos páginas comprometidas preexisten a MemoryManager y su propietario se desconoce. No liberar reservas ni cambiar direcciones de fixture. La ventana RT+CMASK tampoco tenía cobertura continua y no se mapeó. No se ha inspeccionado directamente el mapa privado completo de VMA. El cierre previo con excepción sigue sin diagnosticar.

Pendiente: dictamen del Investigador y tarea acotada; después acreditar mapeo, alias y Protect con backing real, y construir P0(X)→N1→P1 con una TextureCache, fence, readback GPU lineal y PNG. No se han acreditado esas pruebas. Conservar logs y artefactos locales; no publicar binarios, volcados ni recursos del juego.
