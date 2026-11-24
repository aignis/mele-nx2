# Estado actual ? 24-11-2026 10:25 CET (UTC+01:00)

Objetivo inmediato: completar inventario y preparar el candidato diagn?stico 08 sin GC para revisi?n; E2 integra y entrega. La fuente de este estado es este documento.

- **Validado en consola:** 06 (`1227c8e7`, SHA-256 `4ec94f9ccc3a1a210d64ddec35a98941a37a6589cfc98945fc02118f413354ef`) alcanza la cinem?tica a 1080p y mantiene Plus+Minus. No es estable: se observan nave verde, audio distorsionado o ausente en partes, silueta negra, FPS bajos y OOM.
- **Revisi?n aceptada:** HUD y audio 07 en `origin/e2/integration-07-hud-audio` `bbceac06162b74d53a2adcdde35a024abaef86ed`; 07 no incluye #5047 ni GC.
- **Implementado; pendiente de integrar y construir:** 08 sin GC en la rama local `e2/integration-08-force-general` `c4e3bc2c80dd90fa82fe462cac30b766a4153a52`; no hay NRO 08 en `dist` ni rama remota 08 publicada en la ?ltima consulta. Es diagn?stico y conserva riesgo OOM; el GC no est? validado.
- **Pruebas del componente superadas:** puerta QEMU cooperativa para el ?rbol de 08 lleg? a IME en 480,76 s, 3.186 submits/presents, cero errores registrados; el proceso termin? tras IME (c?digo 124 del arn?s). Evidencia `/home/icasula/e2-08-formal-20261124/formal-run/gate/0/{result.json,qemu.log}`; no valida GPU real. Audio host PASS.
- **Implementado, revisi?n bloqueada:** GC de buffers `686e28b6`; pendientes de resolver R1?R3 y de validaci?n final. No est? aceptado ni integrado en el candidato 08 diagn?stico.
- **Biblioteca prevista:** #5047 aceptada `d8795db7`, SHA-256 `af3a2c331d0fc48ef313805d6e0aa95e44e5eda1063a82dd9dc743acd40c1c54`; copia privada con `backend.cpp.o` del HUD 07, SHA-256 `8d418b9ac20c68afa22caec9e26a2946556a2756e23da93a68ed3a8212ce1a2b`.
- **Receta prevista:** receta 07: GFX=1, GFX_BACKEND=videocore, ME1_AUDIO=1, HEAP=1, NORING=1, ME1_FAST_HLE=1, pila 4 MiB; usar biblioteca privada indicada. Pendientes: construcci?n 08, check_nro, ISA/TLS, dos revisiones, despliegue y prueba en consola.
- **Bloqueo / siguiente acci?n:** inventario y confirmaci?n de dependencias y propiedad por E1/E3/E4; E2 consolida antes de retirar nada. No se promueve `integration/me1`. La rama local Windows `integration/me1` es `81575e60`, `origin/integration/me1` es `1227c8e7`.

| Recurso | Propietario / prueba | Inicio, l?mite y PID/log | Siguiente |
|---|---|---|---|
| QEMU | E2: puerta 08 terminada | PID 53418 ya terminado; resultado y log arriba; `pgrep` sin QEMU al control | Sin reserva confirmada |
| GPU | Sin reserva confirmada | Inicio, l?mite y PID no comunicados | Por coordinar |
| FTP | Sin reserva confirmada | Inicio, l?mite y PID no comunicados | Por coordinar |
