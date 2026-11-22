# Traspaso E1 -> E3: experimento GPU upstream

Rama e1/upstream-switch-experiment. Worktree V:/masseffect/me1-sw2/out/wt-upstream-experiment.
Base limpia 773007b; checkpoint incluye esta nota. E1 vuelve a out/wt-job-memory;
no modificar sus archivos desde este experimento. Coordinar cambios genericos por
commits concretos y cherry-pick; no compartir outputs ni candidatos.

Comandos desde el worktree experimental:

    wsl bash /mnt/v/masseffect/me1-sw2/out/wt-upstream-experiment/scripts/build_upstream_caps.sh /mnt/v/masseffect/me1-sw2/out/upstream-switch-experiment/caps
    python scripts/build_f32_offscreen.py --upstream C:/src/shadPS4 --out ../upstream-submit-first --submit-capture ../../out/jobdump/run-20261121-menu2/flip_2268.me1cap
    wsl python3 /mnt/v/masseffect/me1-sw2/out/wt-upstream-experiment/scripts/preflight_upstream_switch.py --upstream /mnt/c/src/shadPS4 --out /mnt/v/masseffect/me1-sw2/out/upstream-switch-experiment/preflight

El segundo comando enlaza el conjunto PC y actualmente falla de forma explicita:
falta el adaptador de memoria sin identidad (#300). La ejecucion historica del
prototipo identidad llego a UPSTREAM_BACKEND_LINKED y termino 0xc0000005 al
cargar: NO proceso un submit. Binario/log originales en out/upstream-submit-first
permiten investigar ese fallo; no reinterpretarlo como validacion GPU.

Artefactos propios: out/upstream-switch-experiment/caps/ME1-UPSTREAM-CAPS.nro,
ELF parcheado, MAP, NACP, static.txt y hashes.txt. Manifiesto versionado:
docs/upstream-experiment-caps-manifest.json. check_nro NRO+ELF PASS.
Sonda PC ejecutada, solo driver PC; hardware Switch NO consultado todavia.
Este NRO es SOLO sonda de capacidades; NO es entrega del backend mixto.
No se realizo FTP ni se modifico F22. Requiere revision antes de transferir.
En consola escribe /ME1-UPSTREAM-CAPS.txt y /ME1-UPSTREAM-CAPS-driver.txt.

Preflight de siete cpp iniciado por E1; salida en out/upstream-switch-experiment/
preflight y preflight.txt. Proceso de E1 session_id 79610 (timeout 90 s por unidad).
Comprobar resultados.json antes de repetir. No son objetos enlazados ni prueba GPU.

Reutilizacion/deuda por componente:
- Instance: bootstrap previo completa constructor headless mediante el cuerpo
  upstream de inicializacion del dispositivo; conserva clases y algoritmos.
  Falta plataforma VI/OunceVK, consulta real y cumplimiento de extensiones.
- Liverpool: original enlazado PC, pendiente adaptar lecturas/escrituras guest,
  indirectos, IRQ/labels/waits; sustituye PM4 parcial y reconstruccion por job.
- Rasterizer y pipeline cache: originales enlazados/construidos PC; copia generada
  deshabilita ExecuteShaderHLE y reconocimientos image-copy/meta-clear/image-clear.
  Sustituyen reconocimientos de ME1, geometria reemplazada y politica propia.
  Instrumentacion de draws requiere completar (upstream no usa IncDraw exacto).
- Scheduler/Runtime: ya ejecutados en regresiones F3.2; callback del Rasterizer
  incluye FlushBarriers y SubmitPendingArenaBinds, no reducirlo al callback viejo.
  Sustituyen barreras y sincronizacion especial por job. Falta submit mixto real.
- BufferCache/TextureCache: originales enlazados/construidos PC; sparse arenas,
  BDA, VMA, memoria backing y PageManager requieren capacidades y plataforma.
  Sustituyen caches incompletas propias. NO escribir una cache paralela.
- Guest: GuestMemory acotado y no identidad de F3.2 ya existe, pero video_core aun
  usa punteros host directos. Adaptar GetParams/SRT/PM4/MemoryManager, coherencia
  de backing y PageManager. No reubicar comandos ni parchear waits como runner viejo.
- Plataforma: reutilizar libounce/libnx y OunceVK; SDK tiene Vulkan C, sin Hpp.
  Hpp disponible en VulkanSDK y upstream; preflight enumera dependencias restantes.

Criterio pendiente: consultas reales OunceVK y carencias/fallbacks declarados;
memoria sin identidad antes de submits; submit representativo con draws+compute
originales y salida presentada o comparada. Registrar recursos irresueltos,
sustituciones, errores, memoria y tiempos. F3.2/replay son referencias acotadas;
una diferencia requiere diagnostico, no implica defecto upstream. Mantener A/B.
