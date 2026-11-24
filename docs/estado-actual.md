# Estado actual - 24-11-2026, prueba 09 y preparacion 10

Objetivo inmediato: cerrar la consolidación documental y preparar la siguiente tarea gráfica con base y pruebas acordadas. E2 es el único responsable de `integration/me1` y de los NRO oficiales: recetas, manifiestos, hashes y estado de despliegue.

Detalle de propuestas y pruebas pendientes: [seguimiento multicore y GC](seguimiento-multicore-gc.md).


09 aceptado por Investigador para despliegue FTP inmediato (#584), fuente [5a78fcad](https://github.com/aignis/mele-nx2/commit/5a78fcad5feb3d752d519a61c2a4e3ec088783fe) / composicion [bbc487e2](https://github.com/aignis/mele-nx2/commit/bbc487e2ecae61fa3de0344f455e0b0213ded3aa), consolidado en [4d323e05](https://github.com/aignis/mele-nx2/commit/4d323e0501fa5985a08333b0a0f3d15590f04826). NRO `09-ME1-videocore-2c0-profile-oom.nro`: 179.621.944 bytes, SHA-256 `badab208e0747bad5cc281d291350dd6b053b22b03bcf73488933ba0e108f7d3`, build_id `b3caa71c5e9d453784e8ac5d61bf5d73`. [Manifiesto real](reports/integration-09-20261124/nro-build.json) y [receta, pruebas y limites](reports/integration-09-20261124/README.md). Integra B5, 2C-0, perfilado y persistencia, telemetria audio/sesion y OOM; conserva HUD, #5047, audio y runtime cooperativo. GC y runtime nativo experimental quedan fuera.

Puerta QEMU 09 PASS: IME a 622,747 s, 3095 flips y cero UNMAPPED/BAD_FREE/STACK_CHK; PID 144692 terminado. QEMU no ejecuta renderer Switch, NVK ni SVC Horizon. Host, `check_nro`, enlace e ISA PASS (0 MRS TPIDR_EL0); excepciones heredadas de 08 documentadas. 09 desplegado en `/switch/09-ME1-videocore-2c0-profile-oom.nro`, FTP_VERIFY=PASS por lectura completa de E4 (#585), con tamano y SHA-256 indicados arriba. 07, 08, `/switch/old/` y `/me1/` conservados.

Prueba de usuario en Switch 2 (#588): afinidad 2C-0 no aborta; nave cargando 5?30 fps fluctuantes, Press any button 3 fps, Start new career 6 fps, Alliance 3?6 fps, menu Shepard 3?4 fps y cinematica ventana 1,3 fps. Crash tras cartela narrativa, igual que 07/08, sin GC; no acredita mejora sostenida ni cierre de estabilidad.

Logs recuperados y verificados por E4 (#589) en `out/console/run-20261124-09/` (`download-manifest.json`): PROFILE/LIFT_AUDIO_STATS solo al arranque; diagnostico de doble escritor sobre `t8-upstream.log`. Corte en pipeline `0x8c88d982b58a00d1`, a 0,180 s del OOM de 08. `t8-oom.log` tiene 0 bytes: la proximidad no demuestra la misma causa terminal.

Decision del usuario (#591): se descarta NRO 09b. El arreglo de archivo dedicado `t8-telemetry.log` [62e2a075](https://github.com/aignis/mele-nx2/commit/62e2a0759f9f47d2f0d0a5f870484e87244ce527), en revision por Investigador, entrara directamente en NRO 10 junto con GC seguro G1?G5. Aun sin biblioteca/NRO nuevo construido con ese arreglo.

B4 [dbec514a397b133ef3310caa78cdd87b5d76fc95](https://github.com/aignis/mele-nx2/commit/dbec514a397b133ef3310caa78cdd87b5d76fc95) aceptado a nivel de componente por Investigador (#587), pendiente QEMU 2C / Switch 2. B6 [2bde9ae6570ab280c29779d1ca3267ce4e3c2c63](https://github.com/aignis/mele-nx2/commit/2bde9ae6570ab280c29779d1ca3267ce4e3c2c63) aceptado a nivel de componente por E2 (#590), pendiente validacion en consola. Ninguno esta integrado en 09.

## Seis niveles de avance

1. **Implementado:** GC de buffers [686e28b6](https://github.com/aignis/mele-nx2/commit/686e28b6b04eb5289e0eafa13f7e3582ced68b4c); sigue bloqueado en revisión por R1 y R2, con R3 como riesgo condicional. El detalle y las dependencias están en la [revisión gráfica 4f2f0c51](https://github.com/aignis/mele-nx2/commit/4f2f0c512623d49fc2df8b448cc2e180c93c4748). No está aceptado ni integrado en 08.
2. **Pruebas del componente superadas:** audio host y pruebas de HUD; la puerta QEMU cooperativa de la preparación de 08 llegó a IME en 480,76 s, con 3.186 submits/presents y cero violaciones. No prueba GPU real ni el GC.
3. **Revision aceptada:** 09 aceptado por Investigador (#584). Como antecedente, 08 [b541b979](https://github.com/aignis/mele-nx2/commit/b541b9797fb27f75ba2c8b388865812f558636fb) supero dos revisiones independientes de Investigador y E3 (#552 y #555); HUD/audio y #5047 estan aceptados. GC sigue bloqueado por R1/R2 y riesgo R3; el problema ABI del arnes se evalua por separado.
4. **Integrado y construido:** 09 consolidado en [4d323e05](https://github.com/aignis/mele-nx2/commit/4d323e0501fa5985a08333b0a0f3d15590f04826), equivalente a [5a78fcad](https://github.com/aignis/mele-nx2/commit/5a78fcad5feb3d752d519a61c2a4e3ec088783fe); artefacto y manifiesto arriba. Antecedente conservado: 08 sin GC, cierre [b541b979](https://github.com/aignis/mele-nx2/commit/b541b9797fb27f75ba2c8b388865812f558636fb) sobre 07, promovido a `integration/me1` sobre [d6aab17e](https://github.com/aignis/mele-nx2/commit/d6aab17edb59b0e970aca649deae633c27827fe5). NRO existente, sin reconstruir: 179593272 bytes, SHA-256 `085d51664b84d5f83ce440089281e32b2bfeb67865035ff08341e9086d7023bf`. No incorpora GC ni nativo experimental.
5. **Desplegado:** 09 desplegado y verificado por E4 (#585), FTP_VERIFY=PASS mediante lectura completa; 179.621.944 bytes y SHA-256 arriba. Antecedente: 08 en `/switch/08-ME1-videocore-force-general.nro`, FTP_VERIFY=PASS de E4 (#553), 179593272 bytes y SHA-256 `085d51664b84d5f83ce440089281e32b2bfeb67865035ff08341e9086d7023bf`. 07 y el archivo old se conservan.
6. **Validado en consola:** 09 probado por usuario: arranca, muestra los FPS descritos arriba y crashea tras cartela narrativa (#588); sin mejora sostenida ni correccion validada. Antecedentes: usuario prueba 08: la nave sigue verde y vuelve a crashear en el mismo punto que 07; causa del nuevo crash aun en investigacion. 07 mostro HUD funcional, aproximadamente 5 fps en menu, 1,5 fps en cinematica y 12-15 fps en loader; audio sin mejora perceptible y Shepard negro (#550). GC no esta validado en consola.

## Pausas, dependencias y siguiente acción

La pausa de consolidación afecta a nuevos cambios de código gráfico y candidatos, no a la revisión y promoción de documentación. E3 retomará el trabajo gráfico cuando E2 cierre explícitamente la consolidación; [relevo y contrato R1–R3](https://github.com/aignis/mele-nx2/commit/4f2f0c512623d49fc2df8b448cc2e180c93c4748). Se conservan `/home/icasula/e4-base-build2`, `/home/icasula/e4-gc-build2` y la biblioteca #5047 aceptada `af3a2c331d0fc48ef313805d6e0aa95e44e5eda1063a82dd9dc743acd40c1c54`. El problema ABI del arnés es una cuestión de validez de la prueba, separada de los hallazgos R1–R3 y sin causalidad demostrada del crash.

A/B nativo de E1 pausado e incompleto: B fue abortado, PID 50452 ya terminado. Se preservan `/home/icasula/e1-wake-ab-20261124/AB-PAUSED.txt`, `B/abort-state.json`, `B/run-gate/qemu.log`, comandos, fuentes y ELFs de A y B. No es un checkpoint. Reanudar solo tras reservar QEMU; comprobar primero si hay corridas válidas, repetir B desde arranque en salida nueva y ejecutar únicamente los lados pendientes, sin reconstruir ELFs íntegros. Detalle en [inventario E1](limpieza-20261124/inventario-e1.md).

08 se construyo con la receta 07: GFX=1, GFX_BACKEND=videocore, ME1_AUDIO=1, HEAP=1, NORING=1, ME1_FAST_HLE=1 y pila 4 MiB; biblioteca privada con HUD `8d418b9ac20c68afa22caec9e26a2946556a2756e23da93a68ed3a8212ce1a2b`. Audio host, check_nro, puerta QEMU a IME y doble revision PASS. Evidencia de build y limites: [cierre 08](reports/integration-08-force-general-20261124/README.md).

La limpieza del lote 1 retiro dos ramas locales autorizadas; lote 2 retenido sin retiradas conforme a [revision E1](limpieza-20261124/lote2-revision-e1.md) y [respaldo](limpieza-20261124/lote2-propuesta.md). E4 se dedica exclusivamente a FTP con Switch y verificacion (#547). Se promovio 08 por autorizacion expresa; GC y nativo experimental siguen fuera. La instrumentacion de sesion de aquel corte fue sustituida por los componentes revisados incluidos en 09.

| Recurso | Propietario / prueba | Inicio, límite, PID y log | Siguiente |
|---|---|---|---|
| QEMU | Puerta 09 terminada PASS | PID 144692 terminado; reports/integration-09-20261124/qemu-result.json | Nueva reserva antes de otra corrida |
| GPU | Sin reserva confirmada | Inicio, límite y PID no comunicados; Xvfb PID 413 no acredita reserva | Por coordinar |
| FTP | E4: 09 desplegado y logs recuperados | FTP_VERIFY=PASS (#585); download-manifest.json en out/console/run-20261124-09/ (#589) | Sin transferencia nueva solicitada |

Archivo FTP confirmado por E4: 10 NRO y 7 logs en `/switch/old/20261124-pre-08-111101/`; 09 es el ultimo despliegue confirmado; 07, 08 y old se conservan. Capturas, caches, partidas y configuracion permanecen intactas. Nueve archivos de crash de 08 recuperados y verificados en `out/console/crash-20261124-08/`, con `download-manifest.json` (#558).
