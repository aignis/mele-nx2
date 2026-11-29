import argparse,collections,hashlib,importlib.util,json,re,shutil,subprocess
from pathlib import Path
from analyze import report,sha,fields

def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve()
report(w);data=json.loads((w/'analysis.json').read_text());pr=json.loads((w/'preregistration.json').read_text())
base=Path('/home/icasula/e2-t897-equivalence')
fin=module('thor_finalize',base/'tests/t899/finalize.py');eq=module('thor_eq',base/'tests/t886/equivalence.py')
diag_sources={str(p):sha(p) for p in [base/'tests/t899/finalize.py',base/'tests/t886/equivalence.py']}
for row in data['runs']:
 if row['errors']:continue
 d=w/row['run']/'device'
 row['cpu_seconds']=row['main_cpu_seconds'];row['cpu_ms_per_flip']=row['main_cpu_ms_per_flip']
 row['user_seconds']=row['main_user_seconds'];row['kernel_seconds']=row['main_kernel_seconds'];row['blocks_delta']=row['work']['blocks_delta']
 row['main']=[fields(l) for l in (d/'startup.log').read_text().splitlines() if l.startswith('T886_MAIN_PROGRESS ')]
 migrations=[]
 for flip in [30,150]:
  m=re.search(r'se.nr_migrations\s*:\s*(\d+)',(d/f'boundary{flip}.main.sched').read_text());migrations.append(int(m.group(1)) if m else None)
 row['sched_migrations_observed']=migrations
 if not (d/'qemu.log').exists():shutil.copyfile(d/'startup.log',d/'qemu.log')
 if not (d/'capture.json').exists():fin.finalize(d)
statuses=[]
for i in range(4):
 try:
  d=eq.compare(w/pr['runs'][i*2]/'device',w/pr['runs'][i*2+1]/'device');statuses.append(d['status'])
 except Exception as e:d={'status':'DIAGNOSTIC_ERROR','error':repr(e)};statuses.append(d['status'])
 (w/f'equivalence-pair{i+1}.json').write_text(json.dumps(d,indent=2)+'\n')
data['strict_signature_statuses']=statuses;data['diagnostic_source_sha256']=diag_sources
data['timing_stable']={k:v.get('stable',False) for k,v in data['metrics'].items()}
data['new_acceptance_authorized']=False
if not data['complete']:data['verdict']='INCOMPLETE_BANK_NO_CALIBRATION'
elif not all(data['timing_stable'].values()):data['verdict']='UNSTABLE_AA_DESCRIPTIVE_ONLY'
elif not data['coarse_work_comparable']:data['verdict']='TIMING_STABLE_WORK_VARIABLE_DESCRIPTIVE_ONLY'
else:data['verdict']='COARSE_NATIVE_SCREENING_ONLY_WORK_NOT_CERTIFIED'
data['allowed_comparison']='Descriptive CPU/wall per120 mock flips and coarse native screening only after separate work review; no equal-work CPU gain, no FPS/whole-game/Switch claim.'
data['sampled_frequency_khz_min_max']={c:[min(v),max(v)] for c in ['cpu'+str(i) for i in range(8)] if (v:=[f[c] for row in data['runs'] if not row['errors'] for f in row['frequencies_khz'] if f.get(c) is not None])}
(w/'summary.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps({k:v for k,v in data.items() if k not in ['runs','limits','metrics','work_pairs']},indent=2))
