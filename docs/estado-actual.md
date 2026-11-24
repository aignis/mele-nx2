# Estado actual - 24-11-2026 11:33 CET (UTC+01:00)

Objetivo inmediato: cerrar la consolidación documental y preparar la siguiente tarea gráfica con base y pruebas acordadas. E2 es el único responsable de `integration/me1` y de los NRO oficiales: recetas, manifiestos, hashes y estado de despliegue.

Detalle de propuestas y pruebas pendientes: [seguimiento multicore y GC](seguimiento-multicore-gc.md).

## Seis niveles de avance

1. **Implementado:** GC de buffers `686e28b6`; sigue bloqueado en revisión por R1 y R2, con R3 como riesgo condicional. El detalle y las dependencias están en la [revisión gráfica 4f2f0c51](https://github.com/aignis/mele-nx2/commit/4f2f0c512623d49fc2df8b448cc2e180c93c4748). No está aceptado ni integrado en 08.
2. **Pruebas del componente superadas:** audio host y pruebas de HUD; la puerta QEMU cooperativa de la preparación de 08 llegó a IME en 480,76 s, con 3.186 submits/presents y cero violaciones. No prueba GPU real ni el GC.
3. **Revision aceptada:** 08 `b541b979` supero dos revisiones independientes de Investigador y E3 (#552 y #555); HUD/audio y #5047 estan aceptados. GC sigue bloqueado por R1/R2 y riesgo R3; el problema ABI del arnes se evalua por separado.
4. **Integrado y construido:** 08 sin GC, cierre `b541b979` sobre 07, promovido a `integration/me1` sobre `d6aab17e`. NRO existente, sin reconstruir: 179593272 bytes, SHA-256 `085d51664b84d5f83ce440089281e32b2bfeb67865035ff08341e9086d7023bf`. No incorpora GC ni nativo experimental.
5. **Desplegado:** 08 en `/switch/08-ME1-videocore-force-general.nro`, FTP_VERIFY=PASS de E4 (#553), 179593272 bytes y SHA-256 `085d51664b84d5f83ce440089281e32b2bfeb67865035ff08341e9086d7023bf`. 07 y el archivo old se conservan.
6. **Validado en consola:** usuario prueba 08: la nave sigue verde y vuelve a crashear en el mismo punto que 07; causa del nuevo crash aun en investigacion. 07 mostro HUD funcional, aproximadamente 5 fps en menu, 1,5 fps en cinematica y 12-15 fps en loader; audio sin mejora perceptible y Shepard negro (#550). GC no esta validado en consola.

## Pausas, dependencias y siguiente acción

La pausa de consolidación afecta a nuevos cambios de código gráfico y candidatos, no a la revisión y promoción de documentación. E3 retomará el trabajo gráfico cuando E2 cierre explícitamente la consolidación; [relevo y contrato R1–R3](https://github.com/aignis/mele-nx2/commit/4f2f0c512623d49fc2df8b448cc2e180c93c4748). Se conservan `/home/icasula/e4-base-build2`, `/home/icasula/e4-gc-build2` y la biblioteca #5047 aceptada `af3a2c331d0fc48ef313805d6e0aa95e44e5eda1063a82dd9dc743acd40c1c54`. El problema ABI del arnés es una cuestión de validez de la prueba, separada de los hallazgos R1–R3 y sin causalidad demostrada del crash.

A/B nativo de E1 pausado e incompleto: B fue abortado, PID 50452 ya terminado. Se preservan `/home/icasula/e1-wake-ab-20261124/AB-PAUSED.txt`, `B/abort-state.json`, `B/run-gate/qemu.log`, comandos, fuentes y ELFs de A y B. No es un checkpoint. Reanudar solo tras reservar QEMU; comprobar primero si hay corridas válidas, repetir B desde arranque en salida nueva y ejecutar únicamente los lados pendientes, sin reconstruir ELFs íntegros. Detalle en [inventario E1](limpieza-20261124/inventario-e1.md).

08 se construyo con la receta 07: GFX=1, GFX_BACKEND=videocore, ME1_AUDIO=1, HEAP=1, NORING=1, ME1_FAST_HLE=1 y pila 4 MiB; biblioteca privada con HUD `8d418b9ac20c68afa22caec9e26a2946556a2756e23da93a68ed3a8212ce1a2b`. Audio host, check_nro, puerta QEMU a IME y doble revision PASS. Evidencia de build y limites: [cierre 08](reports/integration-08-force-general-20261124/README.md).

La limpieza del lote 1 retiro dos ramas locales autorizadas; lote 2 retenido sin retiradas conforme a [revision E1](limpieza-20261124/lote2-revision-e1.md) y [respaldo](limpieza-20261124/lote2-propuesta.md). E4 se dedica exclusivamente a FTP con Switch y verificacion (#547). Se promovio 08 por autorizacion expresa; GC y nativo experimental siguen fuera. La instrumentacion de sesion `7faf1392` queda fuera hasta su revision.

| Recurso | Propietario / prueba | Inicio, límite, PID y log | Siguiente |
|---|---|---|---|
| QEMU | Sin reserva confirmada; puerta 08 terminada | PID 53418 terminado; resultado en la ruta indicada | E1 solicita reserva antes de reanudar A/B |
| GPU | Sin reserva confirmada | Inicio, límite y PID no comunicados; Xvfb PID 413 no acredita reserva | Por coordinar |
| FTP | E4: 08 verificado y logs recuperados | FTP_VERIFY=PASS; captura `out/console/crash-20261124-08/download-manifest.json` | Sin reserva confirmada |

Archivo FTP confirmado por E4: 10 NRO y 7 logs en `/switch/old/20261124-pre-08-111101/`; 08 es el actual, 07 y old se conservan. Capturas, caches, partidas y configuracion permanecen intactas. Nueve archivos de crash de 08 recuperados y verificados en `out/console/crash-20261124-08/`, con `download-manifest.json` (#558).
