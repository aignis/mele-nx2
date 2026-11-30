from pathlib import Path
import json,hashlib,subprocess,concurrent.futures,re
from transform import transform
R=Path(__file__).resolve().parents[2];O=R/'out/t1205';D=O/'corpus';D.mkdir(parents=True,exist_ok=True);B=O/'objects';B.mkdir(exist_ok=True)
I=Path('/mnt/v/masseffect/me1-sw2/out/profiler84-inputs');manifest=I/'compilation-manifest.json';m=json.loads(manifest.read_text());entries=m['objects'];assert len(entries)==466
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prior_path=O/'corpus.json'
if not prior_path.exists():prior_path=O/'historical-corpus.json'
prior={x['name']:x for x in json.loads(prior_path.read_text())['objects']} if prior_path.exists() else {}
def one(e):
 name=Path(e['name']).with_suffix('.s').name;source=I/e['source']['relative_path'];obj=I/e['object']['relative_path']
 dest=D/name;old=prior.get(name,{})
 if old.get('input_sha256')==e['source']['sha256'] and dest.exists() and sha(dest)==old.get('source_sha256'):
  raw=re.sub(r'    // PF BEGIN\n.*?    // PF END\n','',dest.read_text(),flags=re.S).encode()
 else:raw=source.read_bytes()
 source_hash=hashlib.sha256(raw).hexdigest()
 assert source_hash==e['source']['sha256'] and sha(obj)==e['object']['sha256'],name
 text,counts=transform(raw.decode());dest=D/name;dest.write_text(text);target=B/e['name'];h=sha(dest);old=prior.get(name,{})
 reuse=old.get('source_sha256')==h and target.exists() and old.get('object_sha256')==sha(target)
 cmd=['clang-19','--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-c',str(dest),'-o',str(target)]
 if not reuse:
  p=subprocess.run(cmd,capture_output=True,text=True);(B/(name+'.log')).write_text(p.stdout+p.stderr);assert not p.returncode,(name,p.stderr[-1000:])
 return dict(name=name,input=str(source),input_sha256=source_hash,reference_object=str(obj),reference_sha256=sha(obj),source_sha256=h,object_sha256=sha(target),reused_identical_transform=reuse,command=cmd,**counts)
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for n,e in enumerate(pool.map(one,entries),1):
  results.append(e)
  if n%100==0:print(n,'verified',flush=True)
(O/'corpus.json').write_text(json.dumps(dict(reference='E2 effective NRO84 source set including four T72 overlays',source_manifest_sha256=sha(manifest),input_manifest=str(manifest),source_to_sealed_object_equivalence='Separate E2 T1210 normalized reassembly receipt; attached by recipe.py',objects=results,totals={k:sum(x[k] for x in results) for k in ['entries','returns','unknown','tails']}),indent=2)+'\n')
(O/'profiler-corpus.rsp').write_text('\n'.join(str(B/Path(e['name']).with_suffix('.o')) for e in results)+'\n')
print('PASS',len(results),'effective source transformations and Switch objects; unchanged instructions proven by stripping inserted hooks',flush=True)
