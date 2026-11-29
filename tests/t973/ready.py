import json,hashlib,subprocess,os
from pathlib import Path
B=Path('/mnt/v/masseffect/me1-sw2/out/t973')
g=json.loads((B/'authorization.json').read_text(encoding='utf-8-sig'))
mfile=Path(g['FinalManifest'])
assert str(mfile.resolve()).startswith(str(B.resolve())+'/')
assert hashlib.sha256(mfile.read_bytes()).hexdigest()==g['FinalManifestSHA256']
m=json.loads(mfile.read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
for row in m['files']:
 p=Path(row['backup']);assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],str(p)
assert sha(mfile.parent/'active-refs.bundle')==m['bundle_sha256']
for row in m['source_states']:
 w=row['worktree']
 assert subprocess.check_output(['git','-C',w,'rev-parse','HEAD'],text=True).strip()==row['head'],'HEAD changed: '+w
 assert subprocess.check_output(['git','-C',w,'status','--porcelain=v1'],text=True)==row['status'],'Working state changed: '+w
 # Also verify the live files copied from this worktree match their protected bytes.
for row in m['files']:
 p=Path(row['source'])
 assert p.is_file() and sha(p)==row['sha256'],'Live delivery changed: '+str(p)
blocked=[]
for p in Path('/proc').glob('[0-9]*/comm'):
 try:
  name=p.read_text().strip()
  if any(s in name.lower() for s in ['qemu','lift-host','adb','clang','cc1','ninja','cmake','make','rustc','cargo','rsync','fstrim','backup.py']):blocked.append((p.parent.name,name))
 except (OSError,ProcessLookupError):pass
assert not blocked,'Workloads remain; coordinator must arrange voluntary stop: '+str(blocked)
print('BACKUP_AND_SOURCE_STATE_PASS; coordinator acknowledgements still required')
