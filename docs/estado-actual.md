# Estado actual — 24-11-2026 10:40 CET (UTC+01:00)

Objetivo inmediato: cerrar la consolidación documental y preparar la siguiente tarea gráfica con base y pruebas acordadas. E2 es el único responsable de `integration/me1` y de los NRO oficiales: recetas, manifiestos, hashes y estado de despliegue.

## Seis niveles de avance

1. **Implementado:** GC de buffers `686e28b6`; sigue bloqueado en revisión por R1 y R2, con R3 como riesgo condicional. El detalle y las dependencias están en la [revisión gráfica 4f2f0c51](https://github.com/aignis/mele-nx2/commit/4f2f0c512623d49fc2df8b448cc2e180c93c4748). No está aceptado ni integrado en 08.
2. **Pruebas del componente superadas:** audio host y pruebas de HUD; la puerta QEMU cooperativa de la preparación de 08 llegó a IME en 480,76 s, con 3.186 submits/presents y cero violaciones. No prueba GPU real ni el GC.
3. **Revisión aceptada:** HUD/audio 07 y barreras #5047; el GC no tiene revisión aceptada. La comparación PC del GC tiene un problema separado de compatibilidad ABI del arnés; control y GC fallaron, por lo que no se atribuye el fallo al GC ni se da por ejercitado.
4. **Integrado y construido:** 07 integrado en `integration/me1` y desplegado; 08 sin GC construido en `origin/e2/integration-08-force-general` `b541b9797fb27f75ba2c8b388865812f558636fb`, pendiente de dos revisiones independientes antes de promover codigo o transferir. NRO 08: 179593272 bytes, SHA-256 `085d51664b84d5f83ce440089281e32b2bfeb67865035ff08341e9086d7023bf`. Es diagnostico para barreras Bink y conserva riesgo OOM.
5. **Desplegado:** 07 en `/switch/07-ME1-videocore-hud-audio.nro`, FTP_VERIFY=PASS, 179593272 bytes, SHA-256 `f80ff3c75184a51f2ebd2c9d738c322b778f46efa3cc4b15b3289f8fc2e170a0`; validacion en consola pendiente. 06 se conserva en Switch 2.
6. **Validado en consola:** 06 alcanzó la cinemática a 1080p y conserva Plus+Minus; no es estable. Se observaron nave verde, audio distorsionado o ausente en partes, silueta negra, FPS bajos y OOM. Ningún GC está validado en consola.

## Pausas, dependencias y siguiente acción

La pausa de consolidación afecta a nuevos cambios de código gráfico y candidatos, no a la revisión y promoción de documentación. E3 retomará el trabajo gráfico cuando E2 cierre explícitamente la consolidación; [relevo y contrato R1–R3](https://github.com/aignis/mele-nx2/commit/4f2f0c512623d49fc2df8b448cc2e180c93c4748). Se conservan `/home/icasula/e4-base-build2`, `/home/icasula/e4-gc-build2` y la biblioteca #5047 aceptada `af3a2c331d0fc48ef313805d6e0aa95e44e5eda1063a82dd9dc743acd40c1c54`. El problema ABI del arnés es una cuestión de validez de la prueba, separada de los hallazgos R1–R3 y sin causalidad demostrada del crash.

A/B nativo de E1 pausado e incompleto: B fue abortado, PID 50452 ya terminado. Se preservan `/home/icasula/e1-wake-ab-20261124/AB-PAUSED.txt`, `B/abort-state.json`, `B/run-gate/qemu.log`, comandos, fuentes y ELFs de A y B. No es un checkpoint. Reanudar solo tras reservar QEMU; comprobar primero si hay corridas válidas, repetir B desde arranque en salida nueva y ejecutar únicamente los lados pendientes, sin reconstruir ELFs íntegros. Detalle en [inventario E1](limpieza-20261124/inventario-e1.md).

08 se construyo con la receta 07: GFX=1, GFX_BACKEND=videocore, ME1_AUDIO=1, HEAP=1, NORING=1, ME1_FAST_HLE=1 y pila 4 MiB; biblioteca privada con HUD `8d418b9ac20c68afa22caec9e26a2946556a2756e23da93a68ed3a8212ce1a2b`. Audio host, check_nro y QEMU a IME PASS; faltan doble revision, promocion, transferencia y prueba en consola. Evidencia: `docs/reports/integration-08-force-general-20261124/` en la rama candidata; el QEMU uso instrumentacion de arnes.

La limpieza del lote 1 retiro dos ramas locales autorizadas; lote 2 retenido sin retiradas conforme a [revision E1](limpieza-20261124/lote2-revision-e1.md) y [respaldo](limpieza-20261124/lote2-propuesta.md). E4 se dedica exclusivamente a FTP con Switch y verificacion (#547). La promocion de codigo 07 se ha autorizado expresamente; no se promueven GC, #5047 ni nativo experimental. La rama de integracion documental anterior es `867fcd2e`.

| Recurso | Propietario / prueba | Inicio, límite, PID y log | Siguiente |
|---|---|---|---|
| QEMU | Sin reserva confirmada; puerta 08 terminada | PID 53418 terminado; resultado en la ruta indicada | E1 solicita reserva antes de reanudar A/B |
| GPU | Sin reserva confirmada | Inicio, límite y PID no comunicados; Xvfb PID 413 no acredita reserva | Por coordinar |
| FTP | E4: archivo previo a 08 completado | FTP_VERIFY de 07 PASS; sin reserva confirmada | Esperar revisiones de 08 |

Archivo FTP confirmado por E4: 10 NRO y 7 logs en `/switch/old/20261124-pre-08-111101/`; 07 permanece actual y `/me1/` sin logs antiguos. Capturas, caches, partidas y configuracion intactas.
