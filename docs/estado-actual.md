# Estado actual - 24-11-2026 10:30 CET (UTC+01:00)

Objetivo inmediato: completar inventario y preparar candidato diagnostico 08 sin GC para revision; E2 integra y entrega.

- **Validado en consola:** 06 (`1227c8e7`, SHA-256 `4ec94f9ccc3a1a210d64ddec35a98941a37a6589cfc98945fc02118f413354ef`) llega a la cinematica en 1080p y conserva Plus+Minus. No es estable: nave verde, audio distorsionado o ausente en partes, silueta negra, FPS bajos y OOM.
- **Revision aceptada:** 07 HUD/audio, `origin/e2/integration-07-hud-audio` `bbceac06162b74d53a2adcdde35a024abaef86ed`; no incluye #5047 ni GC.
- **Implementado, pendiente de construir:** 08 sin GC, rama local `e2/integration-08-force-general` `c4e3bc2c80dd90fa82fe462cac30b766a4153a52`. Sin NRO 08 en dist ni rama remota publicada en la ultima consulta; conserva riesgo OOM.
- **Pruebas superadas:** puerta QEMU cooperativa 08 llego a IME en 480,76 s, 3.186 submits/presents y 0 errores; detencion en IME, codigo 124 del arnes. Resultado y log: `/home/icasula/e2-08-formal-20261124/formal-run/gate/0/`. No valida GPU real. Audio host PASS.
- **Implementado, revision bloqueada:** GC de buffers `686e28b6`; R1-R3 pendientes y sin validacion final; no integrado en 08.
- **Biblioteca prevista:** #5047 `d8795db7`, SHA-256 `af3a2c331d0fc48ef313805d6e0aa95e44e5eda1063a82dd9dc743acd40c1c54`; copia privada con HUD 07, SHA-256 `8d418b9ac20c68afa22caec9e26a2946556a2756e23da93a68ed3a8212ce1a2b`.
- **Receta prevista:** 07 con GFX=1, GFX_BACKEND=videocore, ME1_AUDIO=1, HEAP=1, NORING=1, ME1_FAST_HLE=1 y pila 4 MiB; usar biblioteca privada indicada. Pendientes construccion 08, check_nro, ISA/TLS, doble revision, despliegue y prueba en consola.
- **Responsables:** E2 coordina integracion y limpieza; E4 se dedica exclusivamente a FTP con Switch y verificacion de transferencias (#547). No se promueve `integration/me1`: referencia local Windows `81575e60`, remoto `1227c8e7`.
- **Limpieza:** dos ramas locales retiradas con autorizacion; bundle conservado. Resto conservado; ver [inventario](limpieza-20261124/inventario-antes-despues.md).

| Recurso | Propietario / prueba | Inicio, limite y PID/log | Siguiente |
|---|---|---|---|
| QEMU | E2: puerta 08 terminada | PID 53418 terminado; log y resultado arriba; sin QEMU al control | Sin reserva confirmada |
| GPU | Sin reserva confirmada | Inicio, limite y PID no comunicados | Por coordinar |
| FTP | Sin reserva confirmada | Inicio, limite y PID no comunicados | Por coordinar |
