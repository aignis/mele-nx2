import hashlib,json,shutil,subprocess,time,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]
B=Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/v/masseffect/me1-sw2/out/t973')
B.mkdir(parents=True,exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def git(*a):return subprocess.check_output(['git','-C',str(R),*a],text=True)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
assert shutil.disk_usage(B).free>10_000_000_000
# Standalone bundle includes local refs and their alternate-backed ancestors.
bundle=B/'active-refs.bundle'
assert not bundle.exists(),'Use a fresh destination; never overwrite verified snapshot'
subprocess.run(['git','-C',str(R),'bundle','create',str(bundle),'--all'],check=True)
verify=B/'verify.git'
subprocess.run(['git','init','--bare',str(verify)],check=True,stdout=subprocess.DEVNULL)
with (B/'bundle-verify.log').open('w') as log:
 subprocess.run(['git','-C',str(verify),'bundle','verify',str(bundle)],check=True,stdout=log,stderr=log)
 subprocess.run(['git','-C',str(verify),'fetch',str(bundle),'refs/heads/*:refs/heads/*'],check=True,stdout=log,stderr=log)
 subprocess.run(['git','-C',str(verify),'fsck','--full','--no-reflogs'],check=True,stdout=log,stderr=log)
(B/'refs.txt').write_text(git('show-ref'))
paths=[]
for name in ['e2-t965-nro83','e2-t941-nro82','e2-t73-offline-reader']:
 base=Path('/home/icasula')/name
 paths += list((base/'dist').glob('*.nro'))
for name,task in [('e2-t965-nro83','t965'),('e2-t941-nro82','t941'),('e3-t964-graphics72-import','t964'),('e3-t961-import-progress','t961'),('e1-t948-audio3d-abi','t948'),('e2-t940-memory-reconcile','t940'),('e2-t897-equivalence','t937'),('e2-t897-equivalence','t945'),('e1-t969-thor-elf','t969')]:
 base=Path('/home/icasula')/name/'out'/task
 paths += [p for p in base.rglob('*') if p.is_file() and not p.is_symlink()]
# Preserve mutable source state separately; never alter another agent's worktree.
worktrees=[Path('/home/icasula')/n for n in ['e2-t965-nro83','e1-t969-thor-elf','e1-t970-thor-cycle','e1-t945-thor-paths','e3-t964-graphics72-import','e3-t961-import-progress','e1-t948-audio3d-abi']]
states=[]
for w in worktrees:
 if not w.exists():continue
 head=subprocess.check_output(['git','-C',str(w),'rev-parse','HEAD'],text=True).strip()
 state=B/'source-state'/w.name;state.mkdir(parents=True,exist_ok=True)
 for args,out in [(['diff','--binary','HEAD'],'working.patch'),(['status','--porcelain=v1'],'status.txt')]:
  (state/out).write_bytes(subprocess.check_output(['git','-C',str(w),*args]))
 extra=subprocess.check_output(['git','-C',str(w),'ls-files','--others','--exclude-standard','-z']).decode().split(chr(0))
 for n in filter(None,extra):
  p=w/n
  if p.is_file():paths.append(p)
 states.append(dict(worktree=str(w),head=head,status=(state/'status.txt').read_text()))
rows=[]
for p in sorted(set(paths)):
 dest=B/'files'/p.relative_to('/')
 dest.parent.mkdir(parents=True,exist_ok=True)
 before=sha(p);shutil.copy2(p,dest);after=sha(p)
 assert before==after==sha(dest),'Changed during backup: '+str(p)
 rows.append(dict(source=str(p),backup=str(dest),bytes=p.stat().st_size,sha256=before))
(B/'backup-manifest.json').write_text(json.dumps(dict(created=time.time(),files=rows,bundle_sha256=sha(bundle),source_states=states,verified=True,requires_paused_final_refresh=True),indent=2)+'\n')
print(json.dumps(dict(files=len(rows),bytes=sum(x['bytes'] for x in rows),bundle_bytes=bundle.stat().st_size,bundle_sha256=sha(bundle),c_free=shutil.disk_usage('/mnt/c').free)))
