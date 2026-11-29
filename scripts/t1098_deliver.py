from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[1];O=R/'out/t1098';N='90-gpu-breadcrumbs-ME1';D=R/'runtime/switch'/('build-'+N);P=Path('/mnt/v/masseffect/me1-sw2/out/t1098')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
a=json.loads((O/'isa.json').read_text());b=json.loads(Path('/home/icasula/e2-t1062-nro89/out/t1062/isa.json').read_text());obs=lambda x:[(fn,line.split(':',1)[1].strip()) for fn,line in x['observed_sme_sve']]
assert not a['prohibited'] and obs(a)==obs(b)
q=json.loads((O/'qemu-first-flips/summary.json').read_text());assert q['status']=='PASS'
assert 'FindDevice' in (O/'stat-disassembly.log').read_text() and 'br\tx16' in (O/'stat-disassembly.log').read_text()
P.mkdir(exist_ok=False)
for src,name in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(D/(N+'-nx2.elf'),N+'.elf'),(next(D.glob('*.map')),N+'.map')]:shutil.copyfile(src,P/name)
for name in ['check_nro.log','isa.json','objects.json','link-command.json','run-link.log','input-receipt.json','input-host-tests.log','verification.json','qemu-command.json','qemu-run.log','stat-disassembly.log','ring-storage.log']:
 shutil.copyfile(O/name,P/name)
shutil.copyfile(O/'qemu-first-flips/summary.json',P/'qemu-summary.json');shutil.copyfile(R/'tests/t1076/procedure.txt',P/'upstream-procedure.txt')
(P/'guia.txt').write_text("""T1098 (diagnostico GPU persistente): 90-gpu-breadcrumbs-ME1 corregido con 236bec68, base funcional 89. Sustituye candidato bloqueado c11a78dd; out/t1088 conservado. Payload atomico con seqlock y ring en .bss. Sin cambios de overlay ni ampliacion de captura grafica. Sin FTP; revision unica pendiente.
Control desarmado: cerrar por completo el NRO previo y dejar ausente /switch/me1-breadcrumbs.enable antes de iniciar 90. Conservar save, opciones 89 e instrumentacion; defaults Ligera y global wait Off. Permanecer primero diez minutos en la primera escena guardando telemetria; despues llegar hasta segunda carga de nave GLO_Relay_LOAD y conservar el run completo.
Armado: cerrar, crear fichero vacio /switch/me1-breadcrumbs.enable antes de lanzar 90, repetir la misma ruta hasta segunda nave. No cambiar fichero u opciones durante la ejecucion. El marker se consulta en la primera operacion marcada; queda fijado para el proceso. Retirarlo despues de cerrar para la siguiente prueba desarmada.
Revisar T1076_ATTACH ok en overlay.log y T1076_STATE, CONFIRMED, ROW role=confirmed/window en t8-fatal.log si hay DeviceLost. Preservar /me1/runs/<build>/<run>/ completo, logs y telemetria; no mezclar ejecuciones. Si armado evita el fallo, tambien registrar resultado y repetir control desarmado.
Armado agrega dos barreras completas y fill de 4 bytes por operacion marcada: altera sincronizacion y timing; no es una mejora de rendimiento. Ventana sospechosa no identifica por si sola una operacion culpable; exigir marker_valid=1, confirmed_out_of_range=0 y no usar filas incompletas/sobrescritas.
stat real: libc stat -> libsysbase _stat_r -> FindDevice y callback devoptab; comprobado en ELF, no stub. Pruebas especificas E3 reutilizadas: ring 12 casos y TSAN segun recibo E3, sanitizadores anteriores y Vulkan lavapipe armado/desarmado. Sin prueba GPU Horizon.
check_nro PASS; ISA sin nuevas instrucciones prohibidas y mismas observaciones heredadas que 89 (cinco cntd del unwinder sin guardia acreditada).
Banco QEMU vigente: control CPU/HLE heredado 83 con VC mock, seed 101 hasta primeros flips y SIGKILL controlado. No ejecuta este NRO ni valida breadcrumbs, Vulkan, Horizon o diez minutos de juego. No demuestra ausencia de DeviceLost.
El paquete compute 89 queda intacto y ligado al 89: no copiarlo ni reetiquetarlo para 90. Entrega solo diagnostico GPU.
""")
files={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in P.iterdir() if f.is_file()}
receipt=dict(task='T1098 (diagnostico GPU persistente)',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),integration_base='c11a78dd3bcd29a89bc864d6b7547aa7ca5049af',functional_base='b1aba42c29664212d72d11104eee72ca50011daa',input='236bec68eb1e1d2fe4d035448da210a0bdc95f7e',identity=json.loads((P/(N+'.build.json')).read_text())['build_id'],files=files,check_nro='PASS',ISA='same inherited observations as89',QEMU=q['status'],QEMU_scope='inherited CPU/HLE VC-mock first-flips control; not NRO/GPU validation',GPU_Horizon=False,FTP=False,review='pending single review',C_free=shutil.disk_usage('/mnt/c').free)
(P/'delivery.json').write_text(json.dumps(receipt,indent=2)+'\n');(P/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()));subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True);print(receipt['identity'],files[N+'.nro'])
