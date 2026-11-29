from pathlib import Path
import json,hashlib,shutil,subprocess
R=Path(__file__).resolve().parents[1];O=R/'out/t1100';N='91-overlay-ME1';D=R/'runtime/switch'/('build-'+N);P=Path('/mnt/v/masseffect/me1-sw2/out/t1100')
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=json.loads((O/'isa.json').read_text());b=json.loads(Path('/home/icasula/e2-t1062-nro89/out/t1062/isa.json').read_text());obs=lambda x:[(fn,line.split(':',1)[1].strip()) for fn,line in x['observed_sme_sve']]
assert not a['prohibited'] and obs(a)==obs(b)
q=json.loads((O/'qemu-first-flips/summary.json').read_text());assert q['status']=='PASS'
P.mkdir(exist_ok=False)
for src,name in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(D/(N+'-nx2.elf'),N+'.elf'),(next(D.glob('*.map')),N+'.map')]:shutil.copyfile(src,P/name)
for name in ['check_nro.log','isa.json','objects.json','link-command.json','run-link.log','verification.json','qemu-command.json','qemu-run.log']:shutil.copyfile(O/name,P/name)
shutil.copyfile(O/'qemu-first-flips/summary.json',P/'qemu-summary.json')
shutil.copytree(O/'views-output',P/'views')
for h in [720,1080]:shutil.copyfile(Path('/mnt/v/masseffect/me1-sw2/out/png')/f't1100-{h}-advanced.png',P/f't1100-{h}-advanced.png')
(P/'guia.txt').write_text("""T1100 (overlay sellado 89): NRO 91. Composicion desde integration/me1, payload 89 b1aba42c mas b8ce922a y correcciones exclusivamente de presentacion. Sin breadcrumbs ni cambios de politicas. Candidatos anteriores conservados; sin FTP. Revision unica pendiente antes de prueba fisica.
Cambios: Eventos EOS identifica la accion real; espera global muestra su nombre real; progreso y perfil informativo reciben sus valores; pie explica izquierda/derecha. Grupos Opciones y Avanzado comparten orden con navegacion; fila informativa no seleccionable.
Vistas regeneradas del lift_overlay_get_hud_lines y RasterizeBanner actuales, con valores diagnosticos sinteticos y avisos finales activados. 68 vistas, ambas resoluciones, instrumentacion Ligera/Completa, cada fila seleccionable; ocho despachos de acciones verificados. No son capturas de Horizon. PNG representativos tambien en out/png. Archivos txt junto a cada PPM.
Prueba fisica: conservar save y overlay.cfg; cerrar completamente NRO previo. Abrir con ZL+ZR+menos sostenidos un segundo. Revisar 720p y 1080p: recorrer todas las filas arriba/abajo, retorno circular y B para volver; perfil informativo no seleccionable. Cambiar con izquierda/derecha; A para marcar, restaurar, informes y progreso. Comprobar Eventos EOS, espera global y valores visibles frente a overlay.log. Las acciones conservan sus efectos del 89.
Resolucion pendiente exige reinicio. No cambiarla durante la comparacion visual del mismo arranque. Revisar avisos al pie, incluidos config no guardada y perfil rechazado si se producen; no forzar errores en la SD. Conservar run completo con identidad nueva.
check_nro PASS; ISA sin nuevas prohibidas, mismas observaciones heredadas del 89. Banco vigente QEMU CPU/HLE heredado con VC mock PASS: no ejecuta este NRO ni valida GPU, Horizon o ausencia de DeviceLost. Falta prueba fisica.
Paquetes de shaders anteriores conservan identidad 89; no reetiquetar ni reutilizar como si fueran de 91.
""")
files={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in P.iterdir() if f.is_file()}
(P/'delivery.json').write_text(json.dumps(dict(task='T1100 (overlay sellado 89)',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),build_id=json.loads((P/(N+'.build.json')).read_text())['build_id'],files=files,FTP=False,physical_test=False),indent=2))
(P/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()))
subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True)
print(files[N+'.nro'])
