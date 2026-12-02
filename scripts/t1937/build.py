"""Incremental host-only variants against immutable T1935 corrected link."""
from pathlib import Path
import json,sys,hashlib,subprocess,importlib.util,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=R/'out/t1937-thor-segv'/sys.argv[2];T=Path('/tmp/me1-build/t1937');C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
O.mkdir(parents=True,exist_ok=True);T.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
m=json.loads((R/'out/t1935-thor-sigill/corrected/manifest.json').read_text());replacements={};receipts=[]
wrapper=T/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1917/compile_with_receipt.py']));spec=importlib.util.spec_from_file_location('receipt',wrapper);w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
for name,source in [('main','main.c')]+([('lift_hle_platform','platform.c')] if sys.argv[2]=='casefold' else []):
 p=json.loads((R/('out/t1931-thor133/'+name+'-plan.json')).read_text());cmd=p['command'];src=W/'scripts/t1937'/source;obj=T/(sys.argv[2]+'-'+name+'.o');dep=obj.with_suffix('.d');cmd[cmd.index(p['source'])]=str(src);cmd[cmd.index('-o')+1]=str(obj);cmd+=['-MMD','-MF',str(dep)]
 headers=[(x['git_path'],str(W/x['git_path'])) for x in p['inputs'] if x['local_path']!=p['source']]
 for x in p['inputs']:
  if x['local_path']!=p['source']:assert sha(x['local_path'])==x['sha256']
 rec,rc,out,err=w.compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'-receipt.json')),command=cmd,source_repo=str(R),source_commit=C,sources=[('scripts/t1937/'+source,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R));assert rc==0,err
 for x in rec['sources']+rec['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
 dest=O/(name+'.o');shutil.copyfile(obj,dest);old=next(x for x in m['unchanged_objects'] if x['name']==name+'.o');replacements[old['retained_path']]=str(dest);receipts.append({'old':old,'new':str(dest),'sha256':sha(dest),'receipt':name+'-receipt.json'})
for x in m['unchanged_objects']:assert sha(x['retained_path'])==x['sha256']
for x in m['corpus']+m['tables133']:assert sha(x['baseline133']['path'])==x['baseline133']['sha256']
for x in m['provider_substitutions']:assert sha(x['new_path'])==x['new_sha256']
cmd=[replacements.get(x,x) for x in m['link_command']];binary=O/'lift-host-thor133-t1937';cmd[cmd.index('-o')+1]=str(binary);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
m.update(task='T1937',variant=sys.argv[2],source_commit=C,binary={'path':str(binary),'sha256':sha(binary),'bytes':binary.stat().st_size},link_command=cmd,t1937_replacements=receipts,baseline_manifest_sha256=sha(R/'out/t1935-thor-sigill/corrected/manifest.json'))
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('LINKED',sys.argv[2],m['binary']['sha256'])
