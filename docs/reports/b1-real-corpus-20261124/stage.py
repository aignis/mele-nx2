#!/usr/bin/env python3
"""Batch-copy the real corpus to a fresh ext4 evidence dir, no input mutations."""
from pathlib import Path
import json,sys,hashlib,shutil,concurrent.futures,time
root=Path(sys.argv[1]);dest=Path(sys.argv[2]).resolve();assert str(dest).startswith(('/home/icasula/','/tmp/'));dest.mkdir(exist_ok=False)
for folder in ['sources','objects','metadata']:(dest/folder).mkdir()
rsp=root/'out/t1-generic-spin-switch-corpus-20261123/switch-corpus.rsp';shutil.copy2(rsp,dest/'switch-corpus.rsp')
manifest=root/'out/t1-generic-spin-switch-corpus-20261123/manifest.json';shutil.copy2(manifest,dest/'metadata/manifest.json')
expected={Path(x['path'].replace('\\','/')).name:x['sha256'] for x in json.loads(manifest.read_text())['cpu_inputs']}
items=[]
for line in rsp.read_text().splitlines():
 obj=Path(line.strip().strip('"'));src=obj.with_suffix('.s')
 if not src.exists():src=root/'out/pfof-pc-evaluation/corpus-evaluation/on/objects'/(obj.stem+'.s')
 assert src.exists(),src
 items.append(dict(name=obj.stem,object=str(obj),source=str(src)))
t=time.monotonic()
def cp(it):
 src=Path(it['source']);obj=Path(it['object']);shutil.copy2(src,dest/'sources'/src.name);shutil.copy2(obj,dest/'objects'/obj.name)
 it['object_sha256']=hashlib.sha256((dest/'objects'/obj.name).read_bytes()).hexdigest();it['source_sha256']=hashlib.sha256((dest/'sources'/src.name).read_bytes()).hexdigest();it['source_bytes']=(dest/'sources'/src.name).stat().st_size
 assert expected[obj.name]==it['object_sha256']
 if '/pfof-pc-evaluation/' in it['source']:
  it['baseline_object_sha256']=hashlib.sha256(src.with_suffix('.o').read_bytes()).hexdigest();assert it['baseline_object_sha256']==it['object_sha256']
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(cp,items))
(dest/'inventory-paths.json').write_text(json.dumps(items,indent=2));print('STAGE_PASS',len(items),'seconds',time.monotonic()-t)
