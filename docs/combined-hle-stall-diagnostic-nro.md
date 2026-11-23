# Candidato diagnostico STALL + HLE, solo revision

Entrega `out/combined-hle-stall-review-v1`, rama `e1/combined-hle-stall-nro-20261123`. Base revisada STALL faa29a2/89272a7 e incorporacion HLE 9ad92c7. `build-id.txt`, `build-manifest.json`, `diagnostic-delivery.json` y `review-manifest.json` fijan la identidad y hashes. No transferido ni ejecutado en Horizon. Requiere revision del orquestador/Investigador antes de transferencia.

Ambos defines LIFT_STALL_OBSERVER y LIFT_HLE_OBSERVER activos. Runtime HLE identico a 9ad92c7 por fuentes; no integra pausa/contexto. Conserva corpus466, renderer historico13, libgcn_unique.a, recursos, quota1000, SPIN_YIELD=0, NORING=1, timer y esperas del candidato revisado. El renderer sigue siendo replay local, no upstream f952 aplicado al juego. Auditoria contra el conjunto combinado y el STALL sellados; link_guard exige cpu_abi explicito sobre los468 objetos, mismos LOAD/miembros antes/despues del enlace. El ensamblado final y los formatos del ELF prueban inclusion del observador; no prueban comportamiento Horizon.

## Reproduccion

Desde WSL en el worktree, cargar `/opt/devkitpro/devkita64.sh`. Usar destinos nuevos. Comandos de esta entrega en `preparation-commands.json`; el constructor conserva cada comando real, cwd y log en build-manifest.json. Secuencia:

```sh
python3 scripts/build_combined_game_nro.py --stall-observer --hle-observer --out ../NEW-stage
python3 scripts/audit_combined_provenance.py --stage ../NEW-stage
python3 scripts/check_combined_timer.py --stage ../NEW-stage
python3 scripts/check_combined_game_candidate.py --stage ../NEW-stage
python3 runtime/switch/test/test_stall_observer.py --hle-observer --out ../NEW-preflight/observer-controls
python3 scripts/test_stall_pair.py --out ../NEW-preflight/pair-controls
python3 scripts/test_hle_stall_pair.py --out ../NEW-preflight/hle-pair-controls
python3 scripts/seal_hle_stall_candidate.py --stage ../NEW-stage --preflight ../NEW-preflight
```

## Captura posterior a revision

Seguir docs/combined-stall-diagnostic-nro.md: title takeover, recursos existentes, identidad nueva, un arranque, etiqueta externa, dos lecturas binarias append-only separadas al menos15s entre grupos y progreso anterior/posterior. Registrar video externo y tiempos. Conservar lecturas incompletas y recuperar otra con nombre nuevo. No reiniciar entre lecturas ni alterar diagnosticos. Archivar solo tras autorizacion; esta entrega no toca FTP/SD ni candidatos existentes.

Cada grupo debe tener STALL_SAMPLE, sus STALL_SLOT, exactamente49 HLE_STATE (slots -1..47), STALL_END io_ok=1 y progreso adyacente. Ejecutar el comparador nuevo del paquete:

```sh
python3 scripts/check_hle_stall_pair.py first.partial second.partial --build-id ID --run-label ETIQUETA > hle-pair.json
```

Salida0 COMPLETE_HLE_STALL_PAIR significa ventana estructural completa con HLE disponible, sin PASS del juego. Salida1 HLE_STALL_PAIR_UNKNOWN incluye busy/unknown o datos incompletos/incoherentes. Snapshot invalid0/busy0 es unknown; invalid0/busy1 es busy; ambos exigen payload completamente cero. valid1/depth0 es observacion coherente sin HLE activa. No usar un snapshot antiguo para rellenar huecos. Secuencia de grupo, generacion par y lifetime se verifican por slot; pueden saltarse eventos entre muestras. Un mismo numero de generacion debe conservar todos sus datos. Un lifetime mayor invalida la interpretacion del estado anterior; RESET/RETIRE no acreditan runnable.

`hle-import-map.json` y `hle-imports/` fijan mapa guest completo y simbolos shim del ELF real. Resolver site como direccion guest; identity como puntero shim nativo. Los valores ELF requieren base de carga runtime para compararlos con punteros reubicados. Si esa base no consta, conservar identity cruda y marcar resolucion desconocida; no adivinar por un nombre parecido. El mapa no prueba que se haya llamado cada import.

## Correlacion sin atribucion causal

Comparar primero ticks CPU, bloques, switches y worker entre las dos ventanas. Situar cada HLE_STATE entre STALL tick_end y el tick del trailer: se lee despues del snapshot STALL y durante el volcado secuencial, no en el instante tick_begin. No asignar el mismo instante a los49 slots. La escritura SD puede perturbar los tiempos.

El slot ejecutante actual NO esta publicado por9ad92c7: el comparador devuelve executing_slot=null. Las crumbs historicas con slot delimitan el ultimo cruce observado, no el slot actual, y last_indirect no es PC. Correlacionar esas crumbs solo por orden y limites temporales existentes; si no hay marcador ejecutante coincidente, esa correlacion queda desconocida. No leer g_current_idx desde UI ni convertir HLE activa en marcador de ejecucion. Una fibra suspendida conserva su HLE mientras otra corre; varias HLE activas a la vez son validas. El positivo suspended-active-hles comprueba expresamente esta interpretacion.

Identidad/site/depth estables pueden orientar el siguiente corte de instrumentacion interna, pero no demuestran bloqueo de esa llamada, ausencia de avance ni causa terminal. Los ticks CPU no distinguen guest/host/bucle; worker no acredita GPU idle. Sin PC o marcador ejecutante no se localiza la instruccion actual. No hay frame, menu, selector ni fase1 acreditados. COMBINED permanece CPU_PROGRESS_ONLY y la ventana historica8/13 permanece UNKNOWN.

## Controles y limites

Sampler real5/5; STALL pair24 controles; HLE pair26 controles (incluyen HLE suspendidas, lifetime reutilizado, busy/unknown cero, rechazos de datos obsoletos, slot ausente/duplicado, secuencia/build equivocados, generacion impar/cero/regresiva, lifetime regresivo, datos cambiados sin publicacion, flags, evento/route y trailer ausente). Son sinteticos, no prueba de fsdev, preempcion, escritor multiple ni ejecucion Horizon. Banco ARM/QEMU23 checks y cinco mutantes del corte9ad92c7 ya sellado se preserva, sin repetirlo: no hay cambio runtime nuevo que lo justifique. Primer intento HLE pair conservado: fixture busy retenia event1; el rechazo fue correcto, se corrigio fixture, no runtime.
