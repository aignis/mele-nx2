import json,hashlib,re,importlib.util,shutil,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t976');B=Path('/home/icasula/e2-t897-equivalence')
def mod(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
analysis=mod('aa_analysis',R/'tests/t976/analyze.py')
fin=mod('aa_finalize',B/'tests/t899/finalize.py');eq=mod('aa_equivalence',B/'tests/t886/equivalence.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
p=json.loads((W/'preregistration.json').read_text());rows=[];evidence=[]
for name,digest in p['pins'].items():assert sha(Path(name))==digest,name
parent=json.loads(Path('/home/icasula/e1-t969-thor-elf/out/t969/manifest.json').read_text())
remote=(W/'frozen-remote-identity.txt').read_text()
assert remote.splitlines()[0].split()[0]==parent['image_sha256'],'guest image identity'
assert 'c10086c67232d411af51ce4baee2c718374b9992e52250387b063696f66f8001' in remote,'parent manifest identity'
for name in p['runs']:
 D=W/name/'device';errors=[];row=dict(run=name,cpu_seconds=None,functional=False)
 try:
  result=json.loads((W/name/'result.json').read_text());text=(D/'startup.log').read_text()
  marks=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in text.splitlines() if l.startswith('T976_BOUNDARY ')]
  main=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in text.splitlines() if l.startswith('T886_MAIN_PROGRESS ')]
  assert [int(m['flip']) for m in marks]==[30,150],'missing boundary CPU'
  assert [int(m['flip']) for m in main]==[30,150],'missing progress'
  assert marks[0]['tid']==marks[1]['tid']==main[0]['tid']==main[1]['tid'],'TID mismatch'
  assert marks[0]['lifetime']==marks[1]['lifetime'] and int(marks[0]['lifetime'])>0,'lifetime mismatch'
  assert marks[0]['tid']==marks[0]['pid']==(D/'guest.pid').read_text().strip(),'not principal process'
  for f,m in zip([30,150],marks):
   raw=(D/f'boundary{f}.main.stat').read_text();fields=raw[raw.rindex(')')+2:].split()
   assert raw.split()[0]==m['tid'] and fields[19]==m['lifetime'],'external lifetime mismatch'
   assert m['rusage_rc']=='0' and int(m['cpu_ns'])>0,'clock or rusage failure'
   assert int(m['before_ns'])<=int(m['wall_ns'])<=int(m['after_ns']),'monotonic bracket'
  execution=json.loads((W/name/'execution.json').read_text())
  assert execution['binary_sha256']==p['binary_sha256'],'binary mismatch'
  assert json.loads((W/name/'environment.json').read_text())==p['environment'],'config mismatch'
  cpu=(int(marks[1]['cpu_ns'])-int(marks[0]['cpu_ns']))/1e9
  assert cpu>0,'nonpositive CPU'
  row.update(cpu_seconds=cpu,cpu_ms_per_flip=cpu*1000/120,wall_seconds=(int(marks[1]['wall_ns'])-int(marks[0]['wall_ns']))/1e9,process_cpu_seconds=(int(marks[1]['process_ns'])-int(marks[0]['process_ns']))/1e9,user_seconds=(int(marks[1]['user_us'])-int(marks[0]['user_us']))/1e6,kernel_seconds=(int(marks[1]['kernel_us'])-int(marks[0]['kernel_us']))/1e6,boundaries=marks,main=main,blocks_delta=int(main[1]['blocks'])-int(main[0]['blocks']),latency_ns=[int(m['after_ns'])-int(m['before_ns']) for m in marks])
  migrations=[]
  for flip in [30,150]:
   st=(D/f'boundary{flip}.main.sched').read_text()
   found=re.search(r'se.nr_migrations\s*:\s*(\d+)',st)
   migrations.append(int(found.group(1)) if found else None)
  row['sched_migrations_observed']=migrations
  row['functional']=result['sealed'] and not result['faults'] and result['complete'] and result['stop_reason']=='intentional_after_seal' and result['returncode']=='143'
  if not row['functional']:errors.append('functional gate failed')
  if not (D/'qemu.log').exists():shutil.copyfile(D/'startup.log',D/'qemu.log')
  if not (D/'capture.json').exists():fin.finalize(D)
 except Exception as e:errors.append(str(e))
 row['errors']=errors;rows.append(row)
 pins={str(f.relative_to(W/name)):sha(f) for f in sorted((W/name).rglob('*')) if f.is_file() and f.name!='acquisition-sha256.json'}
 save(W/name/'acquisition-sha256.json',pins);evidence.append(dict(run=name,acquisition_sha256=sha(W/name/'acquisition-sha256.json')))
summary=analysis.ratio_summary(analysis.ratios(rows,'cpu_seconds',p['pair_order']),4)
identity=all(not r['errors'] for r in rows)
accepted=identity and all(r['functional'] for r in rows) and summary['status']=='COMPLETE' and summary['threshold']<1
cal=dict(task='T976',measurement='main_thread_cpu_exact_boundary_v1',runs=rows,identity_verified=identity,acquisition_evidence=evidence,policy_sha256=p['policy_sha256'],protocol_sha256=p['protocol_sha256'],preregistration_sha256=sha(W/'preregistration.json'),cpu=summary,calibration='CALIBRATED' if accepted else 'NOT_CALIBRATED',acceptance_threshold=summary.get('threshold') if accepted else None,production_optimization=False,limitations=['Main CPU only; process CPU secondary clocks acquired sequentially','No identical-work certification; strict signatures remain diagnostics','Observer boundary bracket includes acquisition not full observer overhead; probe independent, no overhead subtraction','No Switch transfer or FPS claim'])
pairs=[]
for i in range(4):
 try:report=eq.compare(W/p['runs'][2*i]/'device',W/p['runs'][2*i+1]/'device')
 except Exception as e:report=dict(status='DIAGNOSTIC_FAILED',error=str(e))
 save(W/f'equivalence-pair{i+1}.json',report);pairs.append(report.get('status'))
cal['strict_signature_statuses']=pairs
save(W/'calibration.json',cal)
save(W/'calibration-digest.json',dict(canonical_sha256=hashlib.sha256(json.dumps(cal,sort_keys=True).encode()).hexdigest(),file_sha256=sha(W/'calibration.json'),accepted=accepted))
print(json.dumps({k:v for k,v in cal.items() if k not in ['runs','acquisition_evidence']},indent=2))
