"""Incremental native platform link: no recompilation of already receipted units."""
from pathlib import Path
import subprocess,json,sys,hashlib,importlib.util,shutil,re,collections
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=R/'out/t1931-thor133';T=Path('/tmp/me1-build/t1931');C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c):return subprocess.check_output(c,text=True,stderr=subprocess.STDOUT)
spec=importlib.util.spec_from_file_location('receipt',T/'compile_with_receipt.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
m=json.loads((O/'manifest.json').read_text())
for x in m['new_objects']:assert sha(x['path'])==x['sha256']
for x in m['corpus']+m['tables133']:assert sha(x['baseline133']['path'])==x['baseline133']['sha256']
src=W/'scripts/t1931/platform.c';obj=T/'platform.o'
rec,rc,out,err=w.compile_with_receipt(object_path=str(obj),receipt_path=str(O/'platform-receipt.json'),command=['aarch64-linux-gnu-gcc','-O2','-g','-c',str(src),'-o',str(obj)],source_repo=str(R),source_commit=C,sources=[('scripts/t1931/platform.c',str(src))]);assert rc==0,err
for x in m['new_objects']:
 if x['name']=='platform.o':x['sha256']=sha(obj)
src=W/'scripts/t1931/native_off.S';obj=T/'native_off.o'
rec,rc,out,err=w.compile_with_receipt(object_path=str(obj),receipt_path=str(O/'native_off-receipt.json'),command=['aarch64-linux-gnu-gcc','-g','-c',str(src),'-o',str(obj)],source_repo=str(R),source_commit=C,sources=[('scripts/t1931/native_off.S',str(src))]);assert rc==0,err
for h in rec['sources']:assert h['sha256_before']==h['sha256_after']==h['git_blob_sha256']
cmd=m['link_command'];cmd.insert(cmd.index('-Wl,--start-group'),str(obj))
# Keep glibc IFUNC implementations near its startup/IPLT. Placing the 133
# corpus ahead of libc exceeded CALL26 range inside glibc itself.
corpus_paths=[x['baseline133']['path'] for x in m['corpus']]
cmd=[x for x in cmd if x not in set(corpus_paths)]+corpus_paths
shutil.copyfile(O/'link.log',O/'link-attempt1.log');shutil.copyfile(O/'manifest.json',O/'manifest-attempt1.json')
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2500:]
m['new_objects'].append({'name':obj.name,'path':str(obj),'sha256':sha(obj),'receipt':'native_off-receipt.json'});m['link_command']=cmd;m['link_returncode']=0;m['status']='LINKED';m['platform_commit']=C;m['limitations'].append('pf_bridge and fixed720 telemetry hooks use state-preserving RET in this CPU/HLE runner; corpus instrumentation call sites retained, no sampling or telemetry equivalence claimed.')
exe=O/'lift-host-thor133';m['binary']={'path':str(exe),'sha256':sha(exe),'bytes':exe.stat().st_size}
for args,name in [(['aarch64-linux-gnu-nm',str(exe)],'symbols.txt'),(['aarch64-linux-gnu-readelf','-h','-l',str(exe)],'elf.txt')]: (O/name).write_text(run(args))
m['selected_link_inputs']=[]
for line in p.stdout.splitlines():
 f=Path(line.strip())
 if f.is_file():m['selected_link_inputs'].append({'path':str(f),'sha256':sha(f),'bytes':f.stat().st_size})
assert len([x for x in m['selected_link_inputs'] if Path(x['path']).name.startswith('code_')])==465
relocs=collections.Counter();tls=[]
for x in m['corpus']:
 t=run(['aarch64-linux-gnu-readelf','-rW',x['baseline133']['path']]);relocs.update(re.findall(r'R_AARCH64_\w+',t))
 if 'TLS' in t or 'TPREL' in t:tls.append(x['name'])
m['corpus_relocation_audit']={'types':dict(relocs),'TLS_objects':tls};assert not tls
symbols=(O/'symbols.txt').read_text();assert ' T me1_pad_get_buttons' in symbols and ' T me1_io_hle' in symbols
m['input_provider']={'T1926_source':True,'mailbox':'strong sw_libc_shims guest mailbox, initially neutral','g_sampler':'static NULL by default; no sampler installed','script':'ME1_PAD_SCRIPT; first-read clock','physical_controller':False}
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('LINKED',m['binary'],'corpus TLS',tls)
