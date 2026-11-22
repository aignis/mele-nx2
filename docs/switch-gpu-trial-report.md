# Ensayo Switch v4: informe reconciliado

Worktree V:/masseffect/me1-sw2/out/wt-e3-vcore; revision inicial comprobada 416f8df48b4cf70a4b9df5dc2b6b2878e62657ad, limpio; plan docs/upstream-draw-compute-draw-plan.md y evidencia docs/switch-gpu-results.json versionados en esa revision. Cinco originales conservados en V:/masseffect/me1-sw2/out/console/e3-gpu-read-20261122-225452; hashes/tamanos y procedencia en switch-gpu-results.json. Ejecucion comunicada por usuario/equipo, informes recuperados a las 22:54 del 22-nov-2026; no hay hora exacta de lanzamiento registrada.

Hardware reportado: Switch 2 GPU (NVK model 0x808), cola0 flags0xf; sparseBinding1/sparseResidencyBuffer0, no sparse solicitado. Firmware desconocido; version/build exacto OunceVK desconocido; no inferir de los textos Mesa. Modalidad exacta de launcher y codigo de retorno no capturados. IDs E3-F952-BDA-v4/E3-F952-GCN-v4, binarios del corte c6e557f, transferencia y hashes en switch-gpu-transfer.json.

BDA nueve casos PASS. GCN 8355840 bytes comparados/copiados y readback SHA-256 06884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253 igual a fixture SHAKE. VMA BDA allocations4489584/block67141632 B; GCN allocations41781504/block50267264 B; estadistica instantanea, sin acreditar pico o consumo total.

VALIDATION aparece despues de salir del bloque de recursos y acredita destruccion de buffers/pipelines/fences sin fallo observado, segun inspeccion de fuente y revision independiente #337. No acredita cierre completo de instancia/driver/SD ni estabilidad. enabled=0: errors=0 no acredita validacion Vulkan/sync. Un run por banco; stderr avisa NVK no conforme. Sin Rasterizer/BufferCache completo, draw o imagen, GC ni presion. Originales inalterados; no nuevos runs.

Siguiente corte autorizado: misma seq96/fixture por Liverpool -> Rasterizer::DispatchDirect -> BindBuffers/ObtainBuffer y caches upstream coherentes; la propuesta draw->compute->draw se conserva como etapa posterior, sin ampliar a draw82 ahora.
