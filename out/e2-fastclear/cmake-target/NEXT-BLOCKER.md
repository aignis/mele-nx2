# Bloqueo verificable previo a P0

La segunda compilaci?n del target termin? con c?digo 0. La ejecuci?n del marcador devuelve 1 tras comprobar instalaci?n, rango y reset; no inicia GPU. No es un test visual.

`bridge/guest_memory.h` guarda guest en vectores host independientes. `memory_bridge.cpp` conecta callbacks en CopySparseMemory/TryWriteBacking. No obstante, f952 `src/video_core/buffer_cache/buffer_cache.cpp` FillBuffer escribe directamente a la direcci?n guest; `src/video_core/texture_cache/texture_cache.cpp` calcula hashes mediante punteros guest; `src/video_core/page_manager.cpp` Protect llama al AddressSpace real con la direcci?n guest. La mera instalaci?n de callbacks no crea esas p?ginas ni sincroniza sus datos con los vectores. Activar el caso as? puede fallar en acceso o incoherencia y no probar?a Protect.

Falta implementar y probar un contrato ?nico que cubra estos caminos y las protecciones reales, con rangos y operaciones autorizadas, inicializaci?n ElfInfo y recursos antes de hilos. No usar el PageManager provisional que descarta permisos, hooks inertes, acceso con this nulo ni stub de renderer. Despu?s preparar X por una ruta upstream demostrada, ejecutar PM4 capturado y copiar la imagen GPU a buffer lineal tras fence. Ning?n PNG o caso P0 fue producido.
