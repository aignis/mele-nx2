El banco A/B histórico queda detenido por el reparto #384, antes de implementar,
compilar o ejecutar el harness. No se generaron entradas, PNG ni readbacks.
Worktree: out/wt-e3-video-plane-ab; base E3 6e87364.
La exploración identificó MovieConverter (3395), read_compute_uint_image (2547)
y copy_compute_plane (4035) en el replay histórico de 89272a7.
La propuesta y procedencia anteriores permanecen en out/e3-color-glitches.
No hay proceso de build o ejecución propio que detener ni archivos E1 modificados.
Reanudar solo mediante un relevo explícito. E3 vuelve exclusivamente a f952.
