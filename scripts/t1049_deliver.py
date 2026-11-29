from pathlib import Path
import json,subprocess,shutil,hashlib,re
R=Path(__file__).resolve().parents[1];O=R/'out/t1049';P=Path('/mnt/v/masseffect/me1-sw2/out/t1049/eceaa9db');N='88-expand-image-full-ME1';D=R/'runtime/switch'/('build-'+N)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((O/'isa.json').read_text());b=json.loads(Path('/home/icasula/e2-t992-nro-pair/out/t992/control-full-isa.json').read_text())
def obs(x):return [(fn,line.split(':',1)[1].strip()) for fn,line in x['observed_sme_sve']]
assert not a['prohibited'] and obs(a)==obs(b)
q=json.loads((O/'qemu-first-flips/summary.json').read_text());print(q)
for src,dst in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(D/(N+'-nx2.elf'),N+'.elf'),(D/(N+'-nx2.map'),N+'.map')]:
 if not src.exists() and src.suffix=='.map':src=D/(N+'.map')
 shutil.copyfile(src,P/dst)
for name in ['objects.json','link-command.json','run-link.log','check_nro.log','isa.json','isa.log','qemu-command.json','qemu-run.log']:shutil.copyfile(O/name,P/('88-'+name))
shutil.copyfile(O/'qemu-first-flips/summary.json',P/'88-qemu-summary.json')
(P/'guia-88.txt').write_text('85 frente a 88: misma configuraci?n, HASH_FULL y runtime del 85; solo correcci?n ExpandImage. Sin despertares84, selector87 ni sonda86.\nComparar el mismo guardado, recorrido y c?mara, con id?ntica configuraci?n y estado de cach?; alternar orden 85/88 y repetir. Registrar v?deo de parpadeos/imagen y FPS/ms en los mismos tramos, carga y memoria. Separar calentamiento de muestras comparables.\nLa regresi?n E1 extrae ExpandImage y simula endpoints: 3072 casos, control falla 2880 y candidato pasa todos en QEMU y Thor. No ejecuta Vulkan ni prueba causalidad de parpadeos. El banco QEMU heredado CPU/HLE usa VC mock, no ejecuta el NRO candidato. Sin mejora visual, f?sica o de coste acreditada.\nRevisi?n ?nica pendiente antes de FTP.\n')
files={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in P.iterdir() if p.is_file() and (p.name.startswith('88-') or p.name=='guia-88.txt')}
rec=dict(task='T1049',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),base85='75213b85cd2f0cec4d5dc0e68952e5836a417e74',input_commit='eceaa9db',input_package_sha256=sha(P/'package.json'),files=files,library_members=186,library_replaced=1,runtime_unchanged_objects=59,runtime_rebuilt=['lift_nro_io.o','runtime_lift.o'],identity=json.loads((P/(N+'.build.json')).read_text())['build_id'],check_nro='PASS',ISA='Zero prohibited; same 25 SME/SVE observations as85. Five inherited unwinder cntd have no proven guard.',QEMU=q,E1_regression='Reused test-results.json: 3072 cases QEMU/Thor, simulated endpoints',review='pending single review',FTP=False,physical_validation=False,performance_claim=False,flicker_causality=False,c_free_after=shutil.disk_usage('/mnt/c').free)
(P/'88-delivery.json').write_text(json.dumps(rec,indent=2));(P/'88-SHA256SUMS').write_text(''.join(v['sha256']+'  '+n+'\n' for n,v in files.items()))
print('DELIVERED',files[N+'.nro'])
