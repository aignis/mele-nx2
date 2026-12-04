"""Real CP producer to original files. No synthetic ledger/clock/identity adapters."""
import json,subprocess,hashlib,importlib.util,sys
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3319';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];C=subprocess.check_output(G+['rev-parse','e2/t3319-real-cp'],text=True).strip()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
# Run the integrated producer, not the T3314 CP fixture. SDK endpoints remain injected.
s=(W/'scripts/t3304/producer.py').read_text(encoding='utf-8-sig').replace("O=R/'out/t3304/producer'","O=R/'out/t3319/producer'").replace("B=Path('/tmp/me1-build/t3304/producer')","B=Path('/tmp/me1-build/t3319/producer')").replace("'e1/t3304-phase-coordinator'","'e2/t3319-real-cp'")
if '--reuse-producer' not in sys.argv:exec(compile(s,'integrated-real-producer','exec'),{})
sp=importlib.util.spec_from_file_location('frame',W/'scripts/t3191/read.py');frame=importlib.util.module_from_spec(sp);sp.loader.exec_module(frame)
cases=[]
for d in sorted((O/'producer').iterdir()):
 if not d.is_dir():continue
 inventory=load(d/'inventory.json');case=inventory['case'];counter=load(d/'counters.json')
 for artifact in inventory['artifacts']:assert sha(artifact['path'])==artifact['sha256']
 row=dict(case=case,path=str(d),counters=counter,artifact_hashes_verified=True)
 if case=='complete':
  tickets=load(next(d.glob('*.tickets.json')));assert tickets['completed']==3 and [t['ticket']for t in tickets['tickets']]==[101,102,103]
  assert all(t['bindings']==t['expected_bindings']==1 and t['done']for t in tickets['tickets'])
  joint=[json.loads(l)for l in (d/'joint-main.jsonl').read_text().splitlines()];assert [r['cut']for r in joint if r['kind']=='cut']==[0,1,2,3]
  assert joint[-1]['post_done_cut'] and joint[-1]['done3_cut_count']==3
  report=frame.read(d/'frame-cpu-waits.jsonl');(O/'frame-reader.json').write_text(json.dumps(report,indent=2));row.update(tickets=[101,102,103],cuts=[0,1,2,3],frame_reader_complete=report['complete'])
 cases.append(row)
selection=load(R/'out/t3316/composition.json');rows=[]
for obj in load(R/'out/t3304/objects.json')['objects']:
 rec=load(obj['receipt']);assert sha(obj['path'])==obj['sha256']==rec['object']['sha256'];diff=[]
 for dep in rec['sources']+rec['headers']:
  if dep.get('origin')!='git':continue
  h=hashlib.sha256(subprocess.check_output(G+['show',C+':'+dep['git_path']])).hexdigest()
  if h!=dep['sha256_after']:diff.append(dep['git_path'])
 obj=dict(obj,dependency_differences=diff,eligible=not diff)
 selected=selection['selected'];old=[p for p in selected if Path(p).name==Path(obj['path']).name]
 if not diff:
  for p in old:del selected[p]
  selected[obj['path']]=obj['sha256']
 rows.append(obj)
selection.update(task='T3319',source_commit=C,T3304=rows,global_pass=False,nro_linked=False)
(O/'selection.json').write_text(json.dumps(selection,indent=2))
result=dict(task='T3319',source_commit=C,status='REAL_CP_PATH_TESTED_CONTRACTS_INCOMPLETE',cases=cases,cp_doubles=False,sdk_injected=True,other_injections=['scene observer','presentation snapshot and trace','session identity','1x1 image input'],missing_contracts=['T3318 common clock endpoints and phase identities','NRO/session/overlay binding: no actual NRO in host bank','original phase ledger with epoch/generation and artifact hashes for T3303','CP thread whole-cut endpoints: SDK fixture currently returns main thread only','real presentation/scene per-cut mapping and effective runtime settings','runtime reader verdict/HUD integration'],global_pass=False,nro_linked=False,limits='No invented event trace, ledger, phase/clock attribution or measured overlap. Native frame reader output retained even when incomplete.')
(O/'bank.json').write_text(json.dumps(result,indent=2));print('PASS real CP transition/tickets/cuts/drain; joint coverage incomplete; no NRO')

