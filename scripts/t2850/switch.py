"""Reconstruct Switch normal objects exactly before any platform-local LTO."""
from pathlib import Path
import hashlib,json,subprocess,shlex,importlib.util,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2850/switch';T=Path('/home/icasula/me1-build/t2850-switch');O.mkdir(parents=True,exist_ok=True);T.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rawsha(b):return hashlib.sha256(b).hexdigest()
def git(spec):return subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',spec])
comparator=O/'t1223_elf_compare.py';comparator.write_bytes(git('6dae7ba97f9144484bb92f9070078e0dc2371f0f:scripts/t1223_elf_compare.py'))
spec=importlib.util.spec_from_file_location('compare',comparator);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
base=R/'out/t2643';link=shlex.split((base/'run-link.sh').read_text().splitlines()[2]);identity=json.loads((base/'identity.json').read_text());selected=identity['selected']['switch'];r=dict(task='T2850',status='NORMAL_PENDING',platform='switch',base_link_sha256=sha(base/'run-link.sh'),comparator=dict(commit='6dae7ba97f9144484bb92f9070078e0dc2371f0f',sha256=sha(comparator)),rows=[])
receipts=[R/'out/t2309-f3'/(n+'.o.receipt.json') for n in ['lift_dispatch','lift_fast_libc']]+[base/(n+'.receipt.json') for n in ['sw_libc_shims','sw_libm_shims']]
try:
 assert all(shutil.disk_usage(p).free>40e9 for p in ['/mnt/c','/mnt/v','/home/icasula'])
 for rp in receipts:
  j=json.loads(rp.read_text());name=j['object']['name'];old=next(x for x in link if x.endswith('/'+name));assert sha(old)==j['object']['sha256']==selected[old]
  assert sha(j['toolchain']['compiler_realpath'])==j['toolchain']['compiler_sha256'];assert '15.2.0' in j['toolchain']['compiler_version']
  S=O/'source'/name;S.mkdir(parents=True,exist_ok=True);mapping={};inputs=[]
  for x in j['sources']+j['headers']:
   if x['origin']=='git':data=git(x['commit']+':'+x['git_path']);dest=S/x['git_path']
   else:data=Path(x['local_path']).read_bytes();dest=S/Path(x['local_path']).name
   assert rawsha(data)==x['sha256_before']==x['sha256_after'],x['local_path']
   dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);mapping[x['local_path']]=str(dest)
   if x['origin']=='git':mapping[x['local_path'][:-len(x['git_path'])]]=str(S)+'/'
   inputs.append(dict(original=x['local_path'],path=str(dest),sha256=rawsha(data),commit=x.get('commit'),git_path=x.get('git_path')))
  # Historical generated import header survives under out/, not in Git.
  recovered=R/'out/codex-imports/final/import_map.h'
  if any(x.endswith('/import_map.h') for x in j['depfile']['headers_discovered']):
   dest=S/'generated/import_map.h';dest.parent.mkdir(exist_ok=True);dest.write_bytes(recovered.read_bytes());inputs.append(dict(path=str(dest),sha256=sha(dest),origin='persistent historical header; original compile receipt has no header hash; equivalence required'))
   mapping['/tmp/me1-build/t1958/final-src/out/codex-imports/final']=str(dest.parent)
  cmd=[]
  for arg in j['command']:
   for oldpath,newpath in sorted(mapping.items(),key=lambda z:-len(z[0])):arg=arg.replace(oldpath,newpath)
   cmd.append(arg)
  obj=T/name;cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(T/(name+'.d'))
  row=dict(name=name,original=old,original_sha256=sha(old),receipt=str(rp),receipt_sha256=sha(rp),inputs=inputs,normal_command=cmd);r['rows'].append(row)
  p=subprocess.run(cmd,capture_output=True,cwd=T);(O/(name+'.normal.log')).write_bytes(p.stdout+p.stderr);row['returncode']=p.returncode;assert p.returncode==0,name+' normal compile failed'
  comparison=module.compare(module.elf(old),module.elf(obj));(O/(name+'.compare.json')).write_text(json.dumps(comparison,indent=2)+'\n');row.update(normal_sha256=sha(obj),comparison=comparison['status']);assert comparison['status']=='PASS_NORMALIZED',name+' normal reconstruction mismatch'
  print(name,'PASS_NORMALIZED',flush=True)
 r['status']='NORMAL_FOUR_EQUIVALENT'
except Exception as exc:r.update(status='BLOCKED_NORMAL',error=str(exc));print(r['status'],str(exc),flush=True)
finally:(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n')
