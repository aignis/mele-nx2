"""Read-only composition gates; no unit tests, compilation or NRO link."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3316';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
C=subprocess.check_output(G+['rev-parse','e2/t3316-joint-compose'],text=True).strip()
base=load(R/'out/t3280/link-selection.json');selected=dict(base['selected']['switch']);rows=[]
e4=load(R/'out/t3313/selection.json');incoming=[e4['reused_terminal']]+e4['objects']
for name in ['backend.cpp.o','t8_diag_switches.cpp.o']:
 p=R/'out/t3312'/name;incoming.append(dict(path=str(p),sha256=sha(p),receipt=str(p)+'.receipt.json'))
for obj in incoming:
 p=Path(obj['path']);rec=load(obj['receipt']);assert sha(p)==obj['sha256']==rec['object']['sha256'] and rec['compile_returncode']==0
 changed=[];checked=[]
 for dep in rec['sources']+rec['headers']:
  if dep.get('origin')!='git':continue
  path=dep['git_path']
  try:h=hashlib.sha256(subprocess.check_output(G+['show',C+':'+path],stderr=subprocess.DEVNULL)).hexdigest()
  except subprocess.CalledProcessError:h=None
  checked.append(path)
  if h!=dep['sha256_after']:changed.append(dict(path=path,compiled=dep['sha256_after'],integrated=h))
 old=[x for x in selected if Path(x).name==p.name];assert len(old)<=1,old
 if not changed:
  if old:del selected[old[0]]
  selected[str(p)]=obj['sha256']
 rows.append(dict(path=str(p),sha256=sha(p),receipt=obj['receipt'],receipt_sha256=sha(obj['receipt']),dependencies_checked=len(checked),dependency_differences=changed,eligible=not changed))
pending=[
 'T3304 final accepted commit and Switch receipts: current objects.json still pins 220eb893; final CP hooks not accepted or ported.',
 'Replace T3314 admission/completion/RV_FRAME CP doubles with final T3304 real producer; verify publication once, labels and C0..C3 through final drain.',
 'Runtime OFF/joint ledger and SDK main/CP/all-thread CPU endpoints with common tick origin/frequency and before/after query bounds; T3314 injects these.',
 'Adapt renderer observation, image receipt and context to phase/epoch/generation and cut identities in T3303/T3299; scene_ready remains unknown.',
 'Accredit actual runtime settings provider and effective clocks; T3312 missing provider yields runtime.valid=0, PREALLOC64 unknown.',
 'Wire combined reader verdict to runtime HUD and final auto-close; T3314 raster callback only exists in bank.'
]
contract=dict(task='T3316',source_commit=C,status='COMPOSED_NOT_RUNTIME_COMPLETE',selected=selected,objects=rows,pending_runtime=pending,bank_entry='scripts/t3314/bank.py',bank_mode='NOT_RUN: existing fixture contains explicit CP/SDK/ledger doubles',required_real_path='final coordinator -> real CP and main cut producers -> original phase files -> T3303/T3299/T3310 -> runtime HUD -> unique drained global close',clock_contract='T3305: pending work, bounded interval concurrency and consumed CPU remain separate; no scheduler overlap claim',global_pass=False,nro_linked=False,unit_tests_rerun=False)
(O/'composition.json').write_text(json.dumps(contract,indent=2)+'\n')
print('Composition receipt:',len(rows),'objects; dependency differences:',[len(x['dependency_differences']) for x in rows]);print('Runtime gates:',len(pending),'; no NRO link')

