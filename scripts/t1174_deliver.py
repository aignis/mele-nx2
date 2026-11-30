from pathlib import Path
import subprocess,json,hashlib,shutil,re
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1008-nro84');S=Path('/mnt/v/masseffect/me1-sw2/out/t1174/34ed75a7');O=R/'out/t1174-compose';P=S.parent.parent/'t1174-compose';N='102-cpp-batch2-ME1';D=R/'runtime/switch'/('build-'+N)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
isa=json.loads((O/'isa.json').read_text());assert not isa['prohibited'];assert 'RESULT: PASS' in (O/'check_nro.log').read_text();q=json.loads((O/'qemu/receipt.json').read_text());assert q['status']=='PASS'
j=json.loads((S/'receipt.json').read_text());cmd=json.loads((O/'link-command.json').read_text());mp=next(D.glob('*.map'));txt=mp.read_text()
archives=lambda t:sorted(set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',t)))
libs=archives(txt);oldlibs=archives(next((B/'runtime/switch/build-84-object-wakes-ME1').glob('*.map')).read_text());new=str(S/'switch/libt1122_cpp.a');assert set(libs)==set(oldlibs)|{new}
corpus=json.loads((O/'corpus-payload.json').read_text());assert len(corpus)==466 and sum(x['sha256']==x['original_sha256'] for x in corpus)==465
for x in corpus:assert sha(x['effective'])==x['sha256']
# Confirm symbols are supplied by the accredited library and no HLE100/101 inputs enter.
for n in ['lift_cpp_core_boot','lift_cpp_prefix_604f7c','lift_cpp_core_605120']:assert n in txt,n
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(D/(N+'-nx2.elf'))],text=True)
assert 'hle_dispatch_indexed' not in nm and 'T1172::' not in nm
payload=dict(archives={p:dict(sha256=sha(p),bytes=Path(p).stat().st_size) for p in libs},base84_archives=oldlibs,added_archive=new,corpus=corpus,runtime=json.loads((O/'objects.json').read_text()),effective_sources={n:sha(R/n) for n in json.loads((S/'overlay.json').read_text())['files']},map_sha256=sha(mp))
(O/'payload-receipt.json').write_text(json.dumps(payload,indent=2))
P.mkdir(exist_ok=False)
for src,name in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(D/(N+'-nx2.elf'),N+'.elf'),(mp,N+'.map')]:shutil.copyfile(src,P/name)
for f in O.iterdir():
 if f.is_file():shutil.copyfile(f,P/f.name)
shutil.copytree(O/'qemu',P/'qemu',copy_function=shutil.copyfile)
shutil.copytree(S,P/'producer-evidence',copy_function=shutil.copyfile)
control=Path(j['reference']['nro']);shutil.copyfile(control,P/control.name);assert sha(P/control.name)==j['reference']['sha256']
for mode in ['arm64','cpp','prefix','cpp-prefix']:
 c=P/'config'/mode;c.mkdir(parents=True);(c/'cpu-core.txt').write_bytes((mode+'\n').encode());(c/'cpu-access.txt').write_bytes(b'dmb\n')
for mode in ['dmb','acquire','rcpc']:
 c=P/'config/access'/mode;c.mkdir(parents=True);(c/'cpu-access.txt').write_bytes((mode+'\n').encode())
(P/'procedure.txt').write_text("102: referencia efectiva84 f3d2e32a, paquete34ed75a7. Copiar config/<arm64|cpp|prefix|cpp-prefix>/cpu-core.txt y cpu-access.txt a sdmc:/me1/. Bytes ASCII con LF; predeterminados arm64 y dmb. Acceso independiente: dmb, acquire o rcpc; rcpc solicitado aplica acquire en Horizon (capacidad0). Seleccion congelada antes del guest, cambiar exige reinicio. Guardar CPU_REGIONS y CPU_ACCESS con cada run. cpp activa186 instrucciones, prefix activa11, cpp-prefix ambas. Mantener instrumentacion independiente y combinacion fija. Comparar selectores apagados contra el84 binario exacto incluido; sobrecoste pendiente, sin promocion. QEMU acredita corpus sintetico y nucleo aislado, no concurrencia o rendimiento fisicos. Sin HLE100, captura101, FTP o prueba fisica. Revision unica pendiente.\n")
for n in ['t1174_compose.py','t1174_qemu.py','t1174_deliver.py','t1174_binary_evidence.py','e2_t39_probe.py']:shutil.copyfile(R/'scripts'/n,P/n)
def files():return {str(f.relative_to(P)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in P.rglob('*') if f.is_file() and f.name not in ['manifest.json','SHA256SUMS']}
m=dict(task='T1174 (C++ segundo lote)',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),branch='e2/t1174-nro102',producer='/home/icasula/e1-spin-fastpath/src',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',effective_reference=j['reference'],package=j['commit'],build_id=json.loads((P/(N+'.build.json')).read_text())['build_id'],verification=dict(clean_link='PASS',QEMU=q,check_nro='PASS',ISA='PASS',payload='PASS:465 corpus unchanged;runtime_lift.o only runtime change',unit_tests='Producer approved; not rerun',performance='NOT_MEASURED',review='PENDING',physical='PENDING',FTP=False),files=files())
(P/'manifest.json').write_text(json.dumps(m,indent=2));subprocess.run(['python3',R/'scripts/t1174_binary_evidence.py',P,P/'binary-evidence'],check=True)
m['verification']['binary_binding']='PASS entire conversion and3 segments';m['files']=files();(P/'manifest.json').write_text(json.dumps(m,indent=2));(P/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in m['files'].items()));subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True)
print('DELIVERY PASS',m['files'][N+'.nro'])
