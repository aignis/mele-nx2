import json,hashlib,datetime,shutil,re
from pathlib import Path
O=Path('V:/masseffect/me1-sw2/out/135-136-crash-retrieval');j=json.loads((O/'index.json').read_text());j['status']='RUNS_VERIFIED_AND_ARCHIVED';j['runs']=[]
for num in ['135','136']:
 m=json.loads((O/num/'manifest.sha256.json').read_text());assert m['complete'] and all(a['complete'] for a in m['archives'])
 for f in m['files']:
  p=Path(f['local']);assert f['verified'] and p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
 for a in m['archives']:
  files=[f for f in m['files'] if f['remote'].startswith(a['source']+'/')];em=next(Path(f['local']) for f in files if f['remote'].endswith('/emergency.log'));text=em.read_text(errors='replace');build=j['builds'][num];run=em.parent.name;assert 'build='+build in text and 'run='+run in text
  choices=re.findall(r'CACHED_CONFIG requested=(\d) frozen=1',text)
  j['runs'].append(dict(candidate=num,build=build,run=run,file_count=len(files),bytes=sum(f['bytes'] for f in files),identity_evidence=str(em),cached_requested=choices[-1] if choices else 'NOT_APPLICABLE',cached_effective='NOT_ACCREDITED',archive=a,manifest=str(O/num/'manifest.sha256.json')))
j['unidentifiable_executions']='No additional execution can be accredited from collected evidence; pre-RUN failures without persisted identity cannot be counted or mapped.'
j['pre_run_search']='Root /me1 and /switch listings inspected; BOOT uses svcOutputDebugString before emergency open. KaiDump.log collected separately; no inference from timestamps alone.'
j['limits']=['No crash resolution attribution','No physical stability or valid capture PASS','Interrupted broad discovery retained incomplete, excluded from evidence']
j['utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();j['free_bytes']={d:shutil.disk_usage(d+':/').free for d in ['C','V']};(O/'index.json').write_text(json.dumps(j,indent=2)+'\n');print(len(j['runs']),'verified runs')
