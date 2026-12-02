"""Two incremental providers over T1938; exact corpus, PSF and LR+16 retained."""
from pathlib import Path
import sys,json,hashlib,subprocess,shutil,importlib.util,collections
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=R/'out/t1943-thor-console-load';T=Path('/tmp/me1-build/t1943');C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
T.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
base=R/'out/t1938-thor-savedata/manifest.json';m=json.loads(base.read_text());cmd=m['link_command'][:]
expected={x['path']:x['sha256'] for x in m['baseline_selected_objects']+m['new_objects']};expected[m['savedata_archive']['path']]=m['savedata_archive']['sha256'];retained=[]
for p in cmd:
 if p.endswith(('.o','.a')):
  assert sha(p)==expected[p],p
  retained.append(dict(path=p,sha256=sha(p)))
wrapper=T/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1917/compile_with_receipt.py']))
spec=importlib.util.spec_from_file_location('receipt',wrapper);rw=importlib.util.module_from_spec(spec);spec.loader.exec_module(rw)
objects=[]
for name in ['main','platform']:
 src=W/'scripts/t1943'/(name+'.c');obj=T/(name+'.o');dep=obj.with_suffix('.d');headers=[]
 if name=='main':
  plan=json.loads((R/'out/t1931-thor133/main-plan.json').read_text());cc=plan['command'][:];cc[cc.index(plan['source'])]=str(src);cc[cc.index('-o')+1]=str(obj)
  for x in plan['inputs']:
   if x['local_path']!=plan['source']:assert sha(x['local_path'])==x['sha256'];headers.append((x['git_path'],str(W/x['git_path'])))
 else:cc=['aarch64-linux-gnu-gcc','-pthread','-O2','-g','-c',str(src),'-o',str(obj)]
 cc+=['-MMD','-MF',str(dep)]
 rec,rc,out,err=rw.compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'-receipt.json')),command=cc,source_repo=str(R),source_commit=C,sources=[('scripts/t1943/'+name+'.c',str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R));(O/(name+'-build.log')).write_text(out+err);assert rc==0,err
 for x in rec['sources']+rec['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
 dest=O/obj.name;shutil.copyfile(obj,dest);old=next(p for p in cmd if Path(p).name==obj.name);cmd[cmd.index(old)]=str(dest)
 objects.append(dict(path=str(dest),sha256=sha(dest),receipt=name+'-receipt.json'))
binary=O/'lift-host-thor133-t1943';cmd[cmd.index('-o')+1]=str(binary);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2500:]
public=m['provider_symbols'];counts=collections.Counter();p=subprocess.Popen(['aarch64-linux-gnu-nm','--defined-only',str(binary)],stdout=subprocess.PIPE,text=True)
for line in p.stdout:
 a=line.split()
 if len(a)>=3 and a[-1] in public and a[-2]=='T':counts[a[-1]]+=1
assert p.wait()==0 and all(counts[n]==1 for n in public),counts
record=dict(task='T1943',status='LINKED_NOT_RUN',source_commit=C,baseline_manifest_sha256=sha(base),binary=dict(path=str(binary),sha256=sha(binary),bytes=binary.stat().st_size),link_command=cmd,retained_inputs=retained,new_objects=objects,corpus=m['corpus'],tables133=m['tables133'],provider_substitutions=m['provider_substitutions'],savedata_archive=m['savedata_archive'],provider_counts=dict(counts),scope='Console-save working copy and CROSS-only input; no renderer/sampling/NRO',historical_provenance='PARTIAL_RETAINED_BY_HASH',claims=dict(Normandy=False,restored=False))
(O/'manifest.json').write_text(json.dumps(record,indent=2)+'\n');print('LINKED',record['binary']['sha256'])
