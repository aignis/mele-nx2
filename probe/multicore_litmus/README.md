# Switch 2 multicore litmus (NRO independiente)

Construir y verificar en ext4, usando un destino nuevo:

```
python3 probe/multicore_litmus/verify.py /home/icasula/multicore-probe-NEW
```

Produce project/multicore-litmus.nro y .elf, manifiesto SHA-256/build_id, pruebas
host/QEMU, check_nro e ISA del ELF completo. No instala, no usa FTP y no escribe
en dist/, integration/me1 ni en el corpus del juego. Makefile deriva del probe
hello de libounce; C/asm O2, TLS soft y -fno-strict-aliasing para B3.
provenance.json fija copias y commits; el verificador exige hashes y extracción
exacta de los cuerpos de macros (solo el separador externo EOF se normaliza) antes de compilar. B1 viene de b6a66407, B2 de 3b940ae0,
label_access.h de 460b51e1. No usa GPU, guest loader ni el runtime de ME1.

La pantalla muestra siete fases y resumen; salida automática tras dos segundos
de resumen, o + para cancelar y unir los workers antes de salir. Duraciones de
ventana: B1 tres veces 3 s, B2 2 s, B3 1,5 s alineado + 1,5 s split, Horizon 1 s:
15 s de ensayo, más arranque, fsync y resumen (objetivo normal 15–20 s). La SD o
el SO pueden añadir latencia; se registran ticks reales/frecuencia. El log se
abre O_APPEND en sdmc:/me1/multicore-litmus.log: RUN_BEGIN, BEGIN/END de cada fase,
contadores de CADA worker, primer fallo (tipo/esperado/observado/aux) y RUN_END; fsync al inicio, por fase y antes de close.
Un fallo de escritura/fsync/close se muestra en pantalla y no se declara persistencia correcta.

## Los cuatro ensayos

- B1: dos cores distintos. Misma assembly RBP de la entrega B1 (data=[RBP-128],
  flag=[RBP]); control STR/LDR, STLR/LDAPR y fallback DMB real. Streaming monotónico
  sin rendezvous/reset por publicación: writer publica data=k; flag=k. Reader
  acepta data>=flag, pues un dato de publicación posterior es legal; data<flag
  es fallo MP. No hay wrap (límite 10^9). Reader se detiene al acabar writer y
  cuenta muestras con flag>0, además de avances distintos de flag, por separado.
  Meta: writer>=10^8 publicaciones y reader>=10^8 muestras dentro del presupuesto;
  de no alcanzarla el caso corregido dice SMOKE_BELOW_1e8, nunca PASS_1e8. Cero
  fallos en el control débil es inconcluso; un testigo se marca WEAK_WITNESS.
- B2: dos writers, dos readers; cada writer alterna dos claves del mismo cubo.
  Se ejecutan CACHE_STORE/CACHE_FAST reales, sin reimplementación en ARM. Targets
  válidos distintos devuelven 0x1111/0x2222, haciendo observable la pareja rota sin
  saltar a código arbitrario. Misses permitidos, hits/errores separados. Writers están en cores distintos; cada core tiene un writer y un reader.
  Cesión periódica permite progresar a los cuatro aun sin time-slicing, manteniendo
  competencia de CAS entre writers físicamente paralelos. La cuota global es solo un guard diagnóstico de
  los macros, arranca UINT32_MAX; no se usa para medir equidad del scheduler.
- B3: writer más dos readers (mitades baja y alta), con palabra k|(~k<<32).
  label_store64_release/label_load32_acquire son los helpers originales. Payload
  previo y dos acks garantizan que no se pisa una publicación hasta que ambos
  readers terminan: no se confunde una lectura de dos versiones con tearing.
  En addr&7==4 se usa alta relaxed y baja release; el reader alto espera también
  el commit BAJO antes de verificar MP. La mitad alta split no publica sola,
  según el contrato B3. Se cuentan torn y MP por separado.
- Horizon: dos workers prioridad 0x2c, mismo core, controlador fijado al OTRO
  core. Ambos están listos antes de la ventana. En ella no hay yields, bloqueos
  ni SVC de los workers (solo bucle y CNTPCT leaf); se guardan primer/último tick
  y progreso. SWITCHING_OBSERVED significa que ambos progresaron en esa ventana;
  NONE_OBSERVED no demuestra ausencia universal de preempción ni identifica si
  el cambio observado fue quantum periódico o replanificación por interrupción.

Se consultan CoreMask del proceso y core/máscara/prioridad SVC reales de cada
worker antes/después; discrepancias son ERROR. El controlador se fija explícitamente a 0x2c; los demás ensayos usan prioridad
0x3b para que la UI pueda cancelar sin depender de la prioridad inicial del loader. Cero muestras/hits no es PASS.
Workers no hacen I/O. Estado heap se libera solo tras joins; error kernel de
join/close retiene estado para no producir UAF y se sale de la sesión con ERROR.

## Qué prueban host y QEMU

Host verifica lógica con modelo C para B1/B2. QEMU ARM64 ejecuta la assembly real
B1 y los macros B2. Ambos usan plataforma simulada (cores/prioridades), y NO
prueban Horizon ni memoria débil ARM. Controles inyectados detectan parejas B2
rotas y MP defectuoso; errores de afinidad/arranque y cancelación comprueban cierre.
El log se prueba en un fichero real con fsync y append, escrituras cortas/EINTR
y fallos inyectados de write/fsync; UI stub solo en esa prueba host. ASan/UBSan
se ejecutan en el modelo host. Solo el NRO en Switch ofrece evidencia
hardware. Los resultados de ese futuro run deben leerse con sus iteraciones y
estado; un smoke corto no cierra automáticamente los litmus largos del auditor.
