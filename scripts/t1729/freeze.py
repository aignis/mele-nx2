import json,subprocess,hashlib
from pathlib import Path
j=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/variant-C-profiler-only/freeze-job.json').read_text());o=Path(j['dest']);meta=[]
for h in j['headers']:
 b=subprocess.check_output(['git','-C','/home/icasula/e1-spin-fastpath/src','show',h['commit']+':'+h['git_path']]);assert hashlib.sha256(b).hexdigest()==h['git_blob_sha256']
 rel='dependencies/'+h['git_blob_sha256']+'/'+Path(h['local_path']).name;p=o/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);meta.append(dict(original=h['local_path'],git_path='scripts/t1729/'+rel,sha256=h['git_blob_sha256']))
(o/'dependencies.json').write_text(json.dumps(meta,indent=2));print('frozen headers',len(meta))
