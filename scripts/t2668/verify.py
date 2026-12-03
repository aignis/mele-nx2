from pathlib import Path
import hashlib,json,subprocess
W=Path(__file__).resolve().parents[2]
R=Path('/mnt/v/masseffect/me1-sw2')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
v=R/'out/t2610-v1'; i=read(v/'identity.json'); b=read(R/'out/t2438-f4-switch/identity.json')
s=i['selected']['switch']; original=b['selected']['switch'].copy()
old=R/'out/121-memory-recovery-prepared/driver/lib/libouncevk.a'
original[str(old)]=sha(old)
normalized={next((k for k,val in i['relocated'].items() if val==p),p):h for p,h in s.items()}
removed={p:h for p,h in original.items() if normalized.get(p)!=h}
added={p:h for p,h in normalized.items() if original.get(p)!=h}
assert removed==i['replaced'],removed
assert added==i['replacement'],added
for p,h in s.items():assert sha(p)==h,p
artifacts=read(v/'verification.json')['artifacts']
for n,h in artifacts.items():assert sha(v/n)==h['sha256'],n
assert artifacts['F4-V1-ME1.nro']['sha256']=='ca6a338dd6681788d6b585af0e4794e531880e8b60aefb8f187dd87a296f6094'
assert sha(v/'identity.json')==read(W/'metadata/tasks/T2610/verification.json')['identity_sha256']
windows_w='V:'+str(W).removeprefix('/mnt/v')
subprocess.run(['/mnt/c/Program Files/Git/cmd/git.exe','-C',windows_w,'diff','--quiet','50623881','--','runtime','renderer'],check=True)
receipt=dict(task='T2668',status='IDENTITY_AND_MINIMAL_DELTA_PASS',selected_inputs_verified=len(s),removed=removed,added=added,artifacts=artifacts,source_baseline='506238816c9fae32768354fa0b1a5591f562cff0',runtime_renderer_tree_equal=True,provenance='Inherited inputs conserved by hash; no global source-to-object PASS',no_build_no_gates_no_ftp=True)
(W/'metadata/tasks/T2668/verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(status=receipt['status'],inputs=len(s),removed=len(removed),added=len(added))))
