"""Compile committed host snapshots with receipts; retain exact133 corpus bytes."""
from pathlib import Path
import subprocess,json,hashlib,sys,importlib.util,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=R/'out/t1931-thor133';T=Path('/tmp/me1-build/t1931');C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,**kw): return subprocess.check_output(c,text=True,stderr=subprocess.STDOUT,**kw)
wrapper=T/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1917/compile_with_receipt.py']));spec=importlib.util.spec_from_file_location('receipt',wrapper);w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
S=Path('/home/icasula/e2-t1178-hle-thor');objects=[];receipts=[]
for plan in sorted(O.glob('*-plan.json')):
 p=json.loads(plan.read_text()); cmd=p['command'];src=p['source'];obj=Path(cmd[cmd.index('-o')+1]);dep=obj.with_suffix('.d');cmd+=['-MMD','-MF',str(dep)]
 inputs=p['inputs']; sources=[(x['git_path'],x['local_path']) for x in inputs if x['local_path']==src];headers=[(x['git_path'],x['local_path']) for x in inputs if x['local_path']!=src]
 for x in inputs: assert sha(x['local_path'])==x['sha256']
 # Match the actual preprocessor dependencies to the pinned snapshot, including headers.
 rec,rc,out,err=w.compile_with_receipt(object_path=str(obj),receipt_path=str(O/(obj.stem+'-receipt.json')),command=cmd,source_repo=str(R),source_commit=C,sources=sources,headers=headers,depfile=str(dep),depfile_repo_root=str(R),object_name=obj.name)
 (O/(obj.stem+'-build.log')).write_text(out+err);assert rc==0,(obj.name,err[-2500:])
 for h in rec['sources']+rec['headers']: assert h['sha256_before']==h['sha256_after']==h['git_blob_sha256'],h
 objects.append(str(obj));receipts.append({'name':obj.name,'path':str(obj),'sha256':sha(obj),'receipt':obj.stem+'-receipt.json'})
src=W/'scripts/t1931/platform.c';obj=T/'platform.o';cmd=['aarch64-linux-gnu-gcc','-O2','-g','-c',str(src),'-o',str(obj)]
rec,rc,out,err=w.compile_with_receipt(object_path=str(obj),receipt_path=str(O/'platform-receipt.json'),command=cmd,source_repo=str(R),source_commit=C,sources=[('scripts/t1931/platform.c',str(src))]);assert rc==0,err
objects.append(str(obj));receipts.append({'name':obj.name,'path':str(obj),'sha256':sha(obj),'receipt':'platform-receipt.json'})
rows=json.loads((R/'out/night-20261201/T1921-Thor133/inputs133.json').read_text());corpus=json.loads((O/'corpus.json').read_text());tables=[x for x in rows if x['name'] in 'shims_gen.o dispatch_gen.o imports_gen.o import_names.o import_ids.o objects_gen.o import_map.o nro_filelist.o'.split()]
assert len(tables)==8
for x in corpus+tables: assert sha(x['baseline133']['path'])==x['baseline133']['sha256']
binary=O/'lift-host-thor133';cmd=['aarch64-linux-gnu-gcc','-static','-pthread','-no-pie','-Wl,--no-gc-sections','-Wl,-t','-Wl,-Map='+str(O/'link.map'),'-o',str(binary),*objects,*[x['baseline133']['path'] for x in tables+corpus],'-Wl,--start-group','-lgcc','-lgcc_eh','-lc','-lm','-Wl,--end-group']
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr)
m={'task':'T1931','status':'LINKED' if p.returncode==0 else 'LINK_BLOCKED','harness_commit':C,'new_objects':receipts,'corpus':corpus,'tables133':tables,'link_command':cmd,'link_returncode':p.returncode,'scope':{'corpus133_exact':True,'Switch_runtime_equivalent':False,'renderer':False,'save_load':False,'boot':False},'roots':{'game':'/data/local/tmp/me1-bank/game/','savedata':'/data/local/tmp/me1-t1931-savedata/','save_backend':'FAIL_CLOSED_LINUX_PSF_PROVIDER_ABSENT'},'limitations':['Retained133 corpus and table objects have hashes, not historical source-to-object compilation receipts.','Linux POSIX/pthreads, static glibc CRT, Linux TLS and host arena replace Horizon/libnx.','CPU/HLE runner uses legacy PM4 interpreter with no GPU renderer and silent audio; not an NRO or physical equivalence.','SaveData operations explicitly refused: Linux PSF C++ provider unavailable; no installation attempted.'],'preparation':json.loads((O/'prepare.json').read_text())}
if p.returncode==0:
 m['binary']={'path':str(binary),'sha256':sha(binary),'bytes':binary.stat().st_size};(O/'symbols.txt').write_text(run(['aarch64-linux-gnu-nm',str(binary)]));(O/'elf.txt').write_text(run(['aarch64-linux-gnu-readelf','-h','-l',str(binary)]))
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['status'],len(receipts),'new objects',len(corpus),'corpus');sys.exit(p.returncode)
