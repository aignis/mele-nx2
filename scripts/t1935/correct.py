"""One provider correction, compared with actual T1931 and Switch OFF bridge ABI."""
from pathlib import Path
import json,sys,hashlib,subprocess,importlib.util,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');B=R/'out/t1931-thor133';D=R/'out/t1935-thor-sigill/diagnostic';O=D.parent/'corrected';T=Path('/tmp/me1-build/t1935');C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
O.mkdir(parents=True,exist_ok=True);assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
spec=importlib.util.spec_from_file_location('receipt',T/'compile_with_receipt.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
receipts=[]
for name in ['native_off.S','bridge_test.S','bridge_test.c','reference_bridge.S']:
 src=W/'scripts/t1935'/name;obj=T/(name.replace('.','_')+'.o');dep=obj.with_suffix('.d');cmd=['aarch64-linux-gnu-gcc','-O2','-g','-MMD','-MF',str(dep),'-c',str(src),'-o',str(obj)]
 rec,rc,out,err=w.compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'-receipt.json')),command=cmd,source_repo=str(R),source_commit=C,sources=[('scripts/t1935/'+name,str(src))],depfile=str(dep));assert rc==0,err
 for x in rec['sources']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
 shutil.copyfile(obj,O/obj.name);receipts.append({'path':str(O/obj.name),'sha256':sha(obj),'receipt':name+'-receipt.json'})
unit=[]
for label,bridge in [('negative1931',B/'objects/native_off.o'),('referenceSwitchOFF',O/'reference_bridge_S.o'),('corrected',O/'native_off_S.o')]:
 exe=O/('unit-'+label);cmd=['aarch64-linux-gnu-gcc','-static','-o',str(exe),str(O/'bridge_test_c.o'),str(O/'bridge_test_S.o'),str(bridge)];subprocess.run(cmd,check=True,capture_output=True)
 p=subprocess.run(['qemu-aarch64-static',str(exe)],cwd=T,capture_output=True,text=True,timeout=10);unit.append({'case':label,'command':cmd,'binary_sha256':sha(exe),'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
assert unit[0]['returncode'] in (-4,132),unit
assert all(x['returncode']==0 and 'PASS bridge OFF ABI' in x['stdout'] for x in unit[1:]),unit
(O/'unit-proof.json').write_text(json.dumps(unit,indent=2)+'\n');print('QEMU:',[(x['case'],x['returncode']) for x in unit],flush=True)
m=json.loads((D/'manifest.json').read_text());old=next(x for x in m['unchanged_objects'] if x['name']=='native_off.o');new=O/'native_off_S.o';replacements={old['retained_path']:str(new)}
for x in m['unchanged_objects']:assert sha(x['retained_path'])==x['sha256']
for x in m['corpus']+m['tables133']:assert sha(x['baseline133']['path'])==x['baseline133']['sha256']
binary=O/'lift-host-thor133-corrected';cmd=[replacements.get(x,x) for x in m['link_command']];cmd[cmd.index('-o')+1]=str(binary);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
m.update(variant='corrected',source_commit=C,diagnostic_manifest_sha256=sha(D/'manifest.json'),binary={'path':str(binary),'sha256':sha(binary),'bytes':binary.stat().st_size},link_command=cmd,provider_substitutions=[{'old_path':old['retained_path'],'old_sha256':old['sha256'],'new_path':str(new),'new_sha256':sha(new),'reason':'pf_bridge must advance LR by16 across inline event metadata even when profiling is OFF; actual Switch bridge OFF disassembly and QEMU differential fixture establish contract.'}],new_receipts=receipts,unit_proof_sha256=sha(O/'unit-proof.json'))
m['unchanged_objects']=[x for x in m['unchanged_objects'] if x['name']!='native_off.o'];m['deltas'].append('Replace only native_off.o: ADD x30,x30,#16 before RET at pf_bridge. fixed720 hook and every corpus object stay unchanged.')
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('CORRECTED_LINKED',m['binary'])
