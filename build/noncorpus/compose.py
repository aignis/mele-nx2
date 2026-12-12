"""Clean link recipe using integrated source build and frozen corpus."""
import hashlib,json,os,shlex,shutil,subprocess,time
from pathlib import Path
import argparse
import object_cache
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--repo',type=Path,required=True)
ap.add_argument('--worktree',type=Path,required=True)
ap.add_argument('--evidence',type=Path,required=True)
ap.add_argument('--outputs',type=Path,required=True)
ap.add_argument('--commit',required=True)
ap.add_argument('--task',required=True)
a=ap.parse_args();R=a.repo;W=a.worktree;O=a.evidence;B=a.outputs;C=a.commit

def load(p):return json.loads(Path(p).read_text())
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,name):
 with (O/name).open('w') as f:p=subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT)
 assert p.returncode==0,(name,p.returncode)
git=['git','--git-dir='+str(R/'.git')]
windows_git='/mnt/c/Program Files/Git/cmd/git.exe'
windows_worktree=str(W).replace('/mnt/v/','V:/')
C=subprocess.check_output(git+['rev-parse',C],text=True).strip()
assert subprocess.check_output([windows_git,'-C',windows_worktree,'rev-parse','HEAD'],text=True).strip()==C
# Windows owns this worktree's index and line-ending configuration.
assert not subprocess.check_output([windows_git,'-C',windows_worktree,'status','--porcelain'],text=True).strip()
assert shutil.disk_usage('/mnt/c').free>25*1024**3 and shutil.disk_usage('/mnt/v').free>40*1024**3
m=load(O/'configured-inputs.json');assert m['source_commit']==C
units={u['name']:u for u in m['units']};assert len(units)==271
checked=[];changes=[];baseline=load(R/'out/t3613/RESTORED/link-selection.json')
old={Path(p).name:(p,h) for p,h in baseline['selected']['switch'].items()}
for u in units.values():
 build_root=Path(u['object']).parents[1]
 rec=load(u['receipt']);assert object_cache.commands_equivalent(rec,u['command'],build_root) and rec['compile_returncode']==0,u['name']
 body={k:v for k,v in rec.items() if k!='receipt_digest_sha256'}
 assert hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==rec['receipt_digest_sha256']
 assert sha(u['object'])==rec['object']['sha256']
 for row in rec['sources']+rec['headers']:
  if row['origin']=='generated':
   gen=object_cache.resolve_receipt_path(row,build_root)
   assert row['sha256_before']==row['sha256_after'] and (not gen.exists() or sha(gen)==row['sha256_after'])
  else:
   assert row['sha256_before']==row['sha256_after']==sha(object_cache.resolve_receipt_path(row,build_root))
  if row['origin']=='git':assert row['git_blob_sha256']==row['sha256_after']
 checked.append(dict(name=u['name'],object=u['object'],sha256=sha(u['object']),receipt=u['receipt'],receipt_sha256=sha(u['receipt'])))
 if u['name'] in old:changes.append(dict(name=u['name'],reference_object=old[u['name']][0],reference_sha256=old[u['name']][1],new_sha256=sha(u['object']),identical=old[u['name']][1]==sha(u['object'])))
cfg=W/'build/noncorpus';link=load(cfg/'link.json');corpus=load(cfg/'corpus.json');providers=load(cfg/'providers.json');archive=load(O/'archive-receipt.json')
assert not providers['pending'] and len(archive['members'])==188
assert sha(archive['archive'])==archive['sha256']
for p,h in corpus['objects'].items():assert sha(p)==h
for row in providers['providers'].values():assert sha(row['path'])==row['sha256']
B.mkdir(parents=True,exist_ok=True);assert not (B/'switch.elf').exists(),'clean link requires absent ELF'
cmd=[]
for token in link['tokens']:
 if 'option' in token:cmd.append(token['option'])
 elif 'unit' in token:cmd.append(units[m.get('link_role_map',{}).get(token['unit'],token['unit'])]['object'])
 elif 'corpus' in token:cmd.append(token['corpus'])
 elif 'provider' in token:cmd.append(providers['providers'][token['provider']]['path'])
 elif 'archive' in token:cmd.append(archive['archive'])
 elif 'map' in token:cmd.append('-Wl,-Map,'+str(B/'switch.map'))
 elif 'elf' in token:cmd.append(str(B/'switch.elf'))
 else:raise AssertionError(token)
save('source-link-inputs.json',dict(commit=C,units=checked,corpus=corpus,providers=providers,archive=archive,command=cmd,comparison=changes))
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env'])
t=time.monotonic();run(['sh',O/'run-link.sh'],'link.log');print('PASS clean link',round(time.monotonic()-t,2),flush=True)
tc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
nm=subprocess.check_output([tc+'nm','-C','-S',str(B/'switch.elf')],text=True)
snap=[l for l in nm.splitlines() if l.endswith(' T8::Profile::snapshots')];assert len(snap)==1 and int(snap[0].split()[1],16)==0x480
assert len([l for l in nm.splitlines() if l.endswith(' T lift_vc_presentation_snapshot')])==1
run(['python3',W/'scripts/patch_replay_libgcc.py',B/'switch.elf',B/'switch-nx2.elf'],'patch.log')
shutil.copyfile(R/'out/t3613/RESTORED/F4.nacp',O/'F4.nacp')
nro=O/(a.task+'-'+m['variant']['name'].upper()+'-ME1.nro')
run(['/opt/devkitpro/tools/bin/elf2nro',B/'switch-nx2.elf',nro,'--nacp='+str(O/'F4.nacp')],'elf2nro.log')
run(['python3',W/'scripts/check_nro.py',nro,B/'switch-nx2.elf'],'check_nro.log')
for name in ['switch.elf','switch-nx2.elf','switch.map']:shutil.copyfile(B/name,O/name)
ref=load(R/'out/t3613/RESTORED/delivery.json');assert sha(ref['nro'])==link['reference_sha256']
save('delivery.json',dict(task=a.task,variant=m['variant'],status='PASS_LINK_CHECK_NRO_AND_ABI',source_commit=C,nro=str(nro),sha256=sha(nro),bytes=nro.stat().st_size,elf_sha256=sha(O/'switch.elf'),final_elf_sha256=sha(O/'switch-nx2.elf'),reference_sha256=ref['sha256'],reference_bytes=ref['bytes'],binary_identical=sha(nro)==ref['sha256'],byte_delta=nro.stat().st_size-ref['bytes'],compiled_units=271,frozen_corpus=466,reference_member_comparisons=len(changes),identical_reference_objects=sum(c['identical'] for c in changes),ISA='PENDING',review='PENDING',graphics='NOT_VALIDATED',FTP=False,provenance_limits='SDK boundaries retained; no global source provenance claim'))
print('PASS check_nro',sha(nro),nro.stat().st_size,flush=True)



