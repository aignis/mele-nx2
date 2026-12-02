from pathlib import Path
import subprocess,json,shutil,hashlib,time,sys
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/renderer-diagnostics');W=Path('/tmp/me1-build/t1743-renderer');W.mkdir(parents=True,exist_ok=True)
repo=sys.argv[1];commit=sys.argv[2];wrapper=O/'scripts/compile_with_receipt.py';A=Path('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a');assert sha(base)=='1bd38d9098b9bd60d4c29809362b3e9509833eef2ef61ae57510741241a5f671'
receipts=O/'compile-receipts';receipts.mkdir(exist_ok=True);start=time.time();rows=[]
for row in json.loads((O/'inputs.json').read_text()):
 
 if (O/'stop-compile').exists():print('STOP superseded by T1745',flush=True);sys.exit(2)
 m=row['member'];d=O/'frozen'/m;obj=W/m;dep=W/(m+'.d');cmd=row['command'].copy();cmd[cmd.index('-o')+1]=str(obj);
 for i,arg in enumerate(cmd):
  if i and cmd[i-1]=='-include' and (d/Path(arg).name).exists():cmd[i]=str(d/Path(arg).name)
 cmd[cmd.index('-MF')+1]=str(dep)
 inherited=subprocess.check_output([str(A),'p',str(base),m]);assert hashlib.sha256(inherited).hexdigest()==row['reference_object_sha256'],m
 args=['python3',str(wrapper),'--object',str(obj),'--object-name',m,'--output-receipt',str(receipts/(m+'.json')),'--source-repo',repo,'--source-commit',commit,'--depfile',str(dep),'--depfile-repo-root',str(O/'frozen')]
 for p in d.iterdir():
  gp='scripts/t1743/'+str(p.relative_to(O))
  args+=['--source' if p.suffix=='.cpp' else '--header',gp+'='+str(p)]
 olddeps=Path(row['command'][row['command'].index('-MF')+1]); inherited_headers=[]
 for raw in olddeps.read_text().replace('\\\n',' ').split(':',1)[1].split():
  p=Path(raw)
  if p.is_file() and p.suffix!='.cpp' and not (d/p.name).exists():
   args+=['--local-header',str(p)];inherited_headers.append(str(p))
 args+=['--']+cmd
 with (W/(m+'.log')).open('w') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
 if r.returncode:print('FAILED',m,(W/(m+'.log')).read_text()[-3500:],flush=True);sys.exit(1)
 rows.append(dict(member=m,sha256=sha(obj)));print('compiled',m,flush=True)
archive=O/'libshadps4_videocore_sw2.a';shutil.copy2(base,archive);subprocess.run([str(A),'r',str(archive)]+[str(W/r['member']) for r in rows],check=True)
old=subprocess.check_output([str(A),'t',str(base)]).decode().splitlines();new=subprocess.check_output([str(A),'t',str(archive)]).decode().splitlines();assert old==new
changed={r['member']:r for r in rows};kept=[]
for m in old:
 h=hashlib.sha256(subprocess.check_output([str(A),'p',str(archive),m])).hexdigest()
 if m in changed:assert h==changed[m]['sha256']
 else:
  assert h==hashlib.sha256(subprocess.check_output([str(A),'p',str(base),m])).hexdigest();kept.append(dict(member=m,sha256=h,provenance='conserved_by_hash_not_source_object_accredited'))
(O/'build-result.json').write_text(json.dumps(dict(commit=commit,repo=repo,seconds=time.time()-start,changed=rows,unchanged=kept,archive_sha256=sha(archive),all_non_target_members_identical=True),indent=2));print('PASS archive',sha(archive),flush=True)
