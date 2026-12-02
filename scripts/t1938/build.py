"""Incremental T1938 link. Run only after the externally reported WSL block is cleared."""
from pathlib import Path
import sys,json,hashlib,subprocess,shutil,importlib.util,collections
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose')
O=R/'out/t1938-thor-savedata';T=Path('/tmp/me1-build/t1938');C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
O.mkdir(exist_ok=True);T.mkdir(parents=True,exist_ok=True)
baseline=R/'out/t1937-thor-segv/casefold/manifest.json';m=json.loads(baseline.read_text())
recipe=R/'out/t1936-thor-savedata/recipe.json';r=json.loads(recipe.read_text());lib=R/r['library'];assert sha(lib)==r['sha256']
# Validate the actual baseline selection, including its substituted providers.
expected={}
for x in m['unchanged_objects']:expected[x['retained_path']]=x['sha256']
for x in m['corpus']+m['tables133']:expected[x['baseline133']['path']]=x['baseline133']['sha256']
for x in m['provider_substitutions']:expected[x['new_path']]=x['new_sha256']
for x in m['t1937_replacements']:expected[x['new']]=x['sha256']
# The diagnostic provider is an additional retained input; pin it to its original receipt.
diagnostic=R/'out/t1935-thor-sigill/diagnostic/diagnostic-receipt.json'
old_cmd=m['link_command']; retained=[]
for p in old_cmd:
 if p.endswith('.o'):
  if p not in expected:
   assert Path(p).name=='diagnostic.o',p
   dm=json.loads((R/'out/t1935-thor-sigill/diagnostic/manifest.json').read_text())
   x=dm['new_object'];assert x['path']==p
   expected[p]=x['sha256']
  assert sha(p)==expected[p],p
  retained.append(dict(path=p,sha256=expected[p]))
assert len(m['corpus'])==466 and len(m['tables133'])==8
wrapper=T/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1917/compile_with_receipt.py']))
spec=importlib.util.spec_from_file_location('receipt',wrapper);rw=importlib.util.module_from_spec(spec);spec.loader.exec_module(rw)
receipts=[]; replacements={}
for name,source in [('main','main.c'),('sw_libc_shims','sw_libc_shims.c'),('platform','platform.c')]:
 src=W/'scripts/t1938'/source;obj=T/(name+'.o');dep=obj.with_suffix('.d');headers=[]
 if name!='platform':
  plan=json.loads((R/('out/t1931-thor133/'+name+'-plan.json')).read_text());cmd=plan['command'][:]
  cmd[cmd.index(plan['source'])]=str(src);cmd[cmd.index('-o')+1]=str(obj)
  for x in plan['inputs']:
   if x['local_path']!=plan['source']:
    assert sha(x['local_path'])==x['sha256'];headers.append((x['git_path'],str(W/x['git_path'])))
 else:cmd=['aarch64-linux-gnu-gcc','-pthread','-O2','-g','-c',str(src),'-o',str(obj)]
 cmd+=['-MMD','-MF',str(dep)]
 if '--reuse-receipts' in sys.argv:
  rec=json.loads((O/(name+'-receipt.json')).read_text());assert rec['compile_returncode']==0
  assert sha(O/obj.name)==rec['object']['sha256']
  for x in rec['sources']+rec['headers']:
   assert sha(x['local_path'])==x['sha256_after']==x['git_blob_sha256']
   blob=subprocess.check_output(['git','-C',str(R),'show',C+':'+x['git_path']]);assert hashlib.sha256(blob).hexdigest()==x['git_blob_sha256']
  obj=O/obj.name
 else:
  rec,rc,out,err=rw.compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'-receipt.json')),command=cmd,source_repo=str(R),source_commit=C,sources=[('scripts/t1938/'+source,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
  (O/(name+'-build.log')).write_text(out+err);assert rc==0,err
 for x in rec['sources']+rec['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
 dest=O/obj.name
 if obj!=dest:shutil.copyfile(obj,dest)
 old=next(p for p in old_cmd if Path(p).name==obj.name);replacements[old]=str(dest)
 receipts.append(dict(path=str(dest),sha256=sha(dest),receipt=name+'-receipt.json'))
cmd=[replacements.get(x,x) for x in old_cmd];cmd[0]='aarch64-linux-gnu-gcc';cmd[1:1]=['-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/lib/','-B/usr/aarch64-linux-gnu/bin/','-L/home/icasula/e2-t238-toolchain/usr/lib/gcc-cross/aarch64-linux-gnu/13'];binary=O/'lift-host-thor133-t1938';cmd[cmd.index('-o')+1]=str(binary)
cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
# GCC keeps explicit libc/libm before the corpus. G++ specs relocate these libraries
# after corpus and exceed CALL26 range for libc IFUNC calls. Supply libstdc++ explicitly.
i=cmd.index('-Wl,--start-group');cmd[i:i]=['-Wl,--whole-archive',str(lib),'-Wl,--no-whole-archive']
cmd.insert(cmd.index('-lgcc'),'-lstdc++')
# Four public provider definitions must come only from the T1936 archive.
public=['lift_savedata_hle','lift_savedata_set_root','lift_savedata_set_app_root','lift_savedata_dialog_respond']
def definitions(path):
 txt=subprocess.check_output(['aarch64-linux-gnu-nm','--defined-only',str(path)],text=True)
 return [line.split()[-1] for line in txt.splitlines() if len(line.split())>=3 and line.split()[-2].isupper()]
for p in [x for x in cmd if x.endswith('.o')]:assert not set(public)&set(definitions(p)),p
assert all(definitions(lib).count(n)==1 for n in public)
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
assert all(definitions(binary).count(n)==1 for n in public)
m=dict(task='T1938',status='LINKED_NOT_RUN',source_commit=C,baseline_manifest_sha256=sha(baseline),savedata_recipe_sha256=sha(recipe),savedata_archive=dict(path=str(lib),sha256=sha(lib)),binary=dict(path=str(binary),sha256=sha(binary),bytes=binary.stat().st_size),link_command=cmd,new_objects=receipts,baseline_selected_objects=retained,corpus=m['corpus'],tables133=m['tables133'],provider_substitutions=m['provider_substitutions'],provider_symbols=public,scope='CPU/HLE only; no navigation, sampling, renderer or real saves',historical_provenance='PARTIAL_RETAINED_BY_HASH',claims=dict(menu=False,save_load=False,Normandy=False))
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('LINKED',m['binary']['sha256'])
