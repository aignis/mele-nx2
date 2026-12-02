"""Incremental single diagnostic object; preserve T1931 corpus and providers."""
from pathlib import Path
import json,sys,hashlib,subprocess,importlib.util,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');B=R/'out/t1931-thor133';O=R/'out/t1935-thor-sigill/diagnostic';T=Path('/tmp/me1-build/t1935');C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
T.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
m=json.loads((B/'manifest.json').read_text());replacements={}
for x in m['new_objects']:
 assert sha(x['retained_path'])==x['sha256'];replacements[x['path']]=x['retained_path']
for x in m['corpus']+m['tables133']: assert sha(x['baseline133']['path'])==x['baseline133']['sha256']
wrapper=T/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1917/compile_with_receipt.py']));spec=importlib.util.spec_from_file_location('receipt',wrapper);w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
src=W/'scripts/t1935/diagnostic.c';obj=T/'diagnostic.o';dep=T/'diagnostic.d'
rec,rc,out,err=w.compile_with_receipt(object_path=str(obj),receipt_path=str(O/'diagnostic-receipt.json'),command=['aarch64-linux-gnu-gcc','-O2','-g','-fno-omit-frame-pointer','-MMD','-MF',str(dep),'-c',str(src),'-o',str(obj)],source_repo=str(R),source_commit=C,sources=[('scripts/t1935/diagnostic.c',str(src))],depfile=str(dep));assert rc==0,err
for x in rec['sources']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
shutil.copyfile(obj,O/'diagnostic.o')
binary=O/'lift-host-thor133-diagnostic';cmd=[replacements.get(x,x) for x in m['link_command']];cmd[cmd.index('-o')+1]=str(binary);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd];cmd.insert(cmd.index('-Wl,--start-group'),str(O/'diagnostic.o'))
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
manifest={'task':'T1935','variant':'diagnostic','source_commit':C,'baseline_manifest_sha256':sha(B/'manifest.json'),'baseline_binary_sha256':m['binary']['sha256'],'binary':{'path':str(binary),'sha256':sha(binary),'bytes':binary.stat().st_size},'link_command':cmd,'new_object':{'path':str(O/'diagnostic.o'),'sha256':sha(O/'diagnostic.o'),'receipt':'diagnostic-receipt.json'},'deltas':['One constructor registers SIGILL handler and records kernel HWCAP/HWCAP2; fatal PC/register/instruction capture only, no PC advancement or recovery.'],'unchanged_objects':m['new_objects'],'corpus':m['corpus'],'tables133':m['tables133'],'historical_provenance':'PARTIAL_RETAINED_BY_HASH','scope':'CPU/HLE diagnostic; no renderer, sampling, clocks or PSF changes'}
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('DIAGNOSTIC_LINKED',manifest['binary'])
