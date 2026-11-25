#!/usr/bin/env python3
"""Preserve the five-seed bank and compare descriptively to the accepted09 bank."""
from pathlib import Path
import json,hashlib,gzip,shutil,os
ROOT=Path(__file__).resolve().parents[2]
OUT=Path('/home/icasula/e1-t126-validation')
DEST=Path(__file__).parent/'evidence'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def save(p,data):p.write_text(json.dumps(data,indent=2)+'\n')
def cpu(path):
 import gzip
 opener=gzip.open if path.suffix=='.gz' else open
 rows={}
 with opener(path,'rt') as f:
  for line in f:
   r=json.loads(line);tid=str(r['tid']);x=rows.setdefault(tid,dict(tid=r['tid'],roles=[],cpus=[],samples=0,first_ticks=r['user_ticks']+r['system_ticks'],last_ticks=0))
   x['samples']+=1;x['last_ticks']=r['user_ticks']+r['system_ticks']
   if r['role'] not in x['roles']:x['roles'].append(r['role'])
   if r['host_cpu'] not in x['cpus']:x['cpus'].append(r['host_cpu'])
 for x in rows.values():x['consumed_ticks']=x['last_ticks']-x['first_ticks'];x['cpus'].sort()
 return list(rows.values())
meta=json.loads((OUT/'preflight.json').read_text())
assert sha(meta['nro'])==meta['nro_sha256']
for x in meta['historical_failures']:assert sha(x['path'])==x['sha256']
summary=json.loads((OUT/'five-seeds/summary.json').read_text())
base=json.loads(Path(meta['baseline']).read_text());byseed={x['seed']:x for x in base['results']}
assert summary['planned_seeds']==base['planned_seeds'] and summary['image_sha256']==base['image_sha256']
comparison=[];percpu={}
for x in summary['results']:
 b=byseed[x['seed']];comparison.append(dict(seed=x['seed'],status=x['status'],baseline_status=b['status'],stop=x['stop'],ime_seconds=x['ime_seconds'],seconds=x['seconds'],baseline_ime_seconds=b['ime_seconds'],ime_delta_seconds=x['ime_seconds']-b['ime_seconds'] if x['ime_seconds'] is not None else None,flips=x['flips'],baseline_flips=b['flips'],flip_delta=x['flips']-b['flips'],crashes=x['crashes'],baseline_crashes=b['crashes']))
 percpu[str(x['seed'])]=dict(candidate=cpu(OUT/'five-seeds'/str(x['seed'])/'cpu-threads.jsonl'),baseline=cpu(Path(meta['baseline']).parent/str(x['seed'])/'cpu-threads.jsonl.gz'))
DEST.mkdir(exist_ok=False)
manifest=[]
for src in list(OUT.rglob('*')):
 if not src.is_file():continue
 rel=src.relative_to(OUT);dst=DEST/rel;dst.parent.mkdir(parents=True,exist_ok=True)
 rawsha=sha(src)
 if src.suffix in ['.log','.jsonl']:
  dst=Path(str(dst)+'.gz')
  with src.open('rb') as inp,dst.open('wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as out:shutil.copyfileobj(inp,out)
 else:shutil.copyfile(src,dst)
 manifest.append(dict(source=str(src),source_sha256=rawsha,stored=str(dst.relative_to(DEST)),stored_sha256=sha(dst)))
save(DEST/'comparison-to-09.json',dict(scope=meta['baseline_scope'],clock_ticks_per_second=os.sysconf('SC_CLK_TCK'),comparison=comparison,cpu_by_thread=percpu))
save(DEST/'manifest.json',manifest)
save(DEST/'result.json',dict(task='T126',status=summary['status'],completed=summary['completed'],ime_passes=summary['ime_passes'],planned_seeds=summary['planned_seeds'],nro_sha256=meta['nro_sha256'],runner_commit=meta['runner_commit'],historical_failures_unchanged=True,scope='CPU/HLE guest AArch64 with VC mock; no Horizon, real renderer or menu FPS. '+meta['baseline_scope'],eligible_for_E2_combined=summary['status']=='PASS' and summary['ime_passes']==5))
print(json.dumps(json.loads((DEST/'result.json').read_text())),flush=True)
