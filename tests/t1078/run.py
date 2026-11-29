"""Destination89 revalidation and regeneration; keep immutable inputs and old outputs."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse,hashlib,json,os,subprocess,sys,datetime
p=Path(__file__).resolve().parents[2];sys.path.insert(0,str(p/'tests/t985'))
from capture_input import destination,prepare,sha
from run_capture import run
out=p/'out/t1078';binding=out/'decoder-binding.json';os.environ['T985_DECODER_BINDING']=str(binding)
compiler=p/'out/t985/destination89-final';delivery=Path(json.loads((compiler/'compiler-binding.json').read_text())['delivery_path'])
captures=Path('/home/icasula/e4-ftp-nro89-20261129-690311ac-5d4bb71e');runid='5d4bb71ec94ead53ae427f0831ea0323'
def save(path,v):path.write_text(json.dumps(v,indent=2)+'\n')
def worker(name,phase):
 d=out/name;d.mkdir(exist_ok=True)
 if phase=='validate':
  prepare(captures/name,destination(delivery),runid,name,d/'prepared');return
 prepared=d/'prepared';old=p/'out/t1071/bulk89'/name/'generation'
 if old.exists() and len(list(old.iterdir()))==3:
  generation=old;save(d/'reuse.json',dict(source=str(old),files={f.name:sha(f) for f in old.iterdir()}))
 else:
  generation=d/'generation';run(prepared,compiler/'driver/producer',compiler/'compiler-binding.json',generation)
 decoder=out/'decoder-final/decode'
 subprocess.run([sys.executable,str(p/'tests/t1071/audit_generation.py'),'--generation',str(generation),'--prepared',str(prepared),'--binding',str(compiler/'compiler-binding.json'),'--decoder',str(decoder),'--out',str(d/'audit')],check=True)
 tool=Path('/home/icasula/e3-t480-tools/usr/bin/spirv-val');results=[]
 for f in generation.glob('*.spv'):
  raw=d/(f.name+'.raw');raw.write_bytes(f.read_bytes()[88:]);r=subprocess.run([str(tool),'--target-env','vulkan1.3',str(raw)],text=True,capture_output=True);(d/'spirv-val.log').write_text(r.stdout+r.stderr);results.append(dict(file=f.name,returncode=r.returncode,diagnostic=r.stdout+r.stderr))
 save(d/'validation.json',dict(generation=str(generation),spirv=results,conforming=all(x['returncode']==0 for x in results),GPU_validated=False))
if __name__=='__main__':
 if len(sys.argv)>1:worker(sys.argv[2],sys.argv[1]);sys.exit()
 out.mkdir(exist_ok=True)
 decoder=out/'decoder-final/decode';save(binding,dict(task='T1078',checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),delivery_path=str(delivery),delivery_sha256=sha(delivery),decoder=str(decoder),decoder_sha256=sha(decoder),source_sha256=sha(p/'tests/t985/decode.cpp'),full_vector_equality=True,cursor_equality=True,supersedes_decoder_only=str(delivery.parent/'t985-decode'),build_receipt=str(out/'decoder-final/build.json')))
 originals={str(f.relative_to(captures)):sha(f) for f in captures.rglob('*') if f.is_file()};save(out/'originals.json',originals)
 names=sorted((f.name for f in captures.glob('shader-input-*')),key=lambda n:int(n.rsplit('-',1)[1]));summary=dict(validation=[],translations=[],package_generated=False,GPU_validated=False)
 def job(name,phase):
  with (out/(name+'-'+phase+'.log')).open('w') as log:r=subprocess.run([sys.executable,__file__,phase,name],stdout=log,stderr=log)
  return dict(capture=name,returncode=r.returncode)
 if os.environ.get('T1078_RESUME'):
  summary=json.loads((out/'result.json').read_text());assert len(summary['validation'])==109 and not any(x['returncode'] for x in summary['validation'])
 else:
  with ThreadPoolExecutor(max_workers=4) as pool:
   for row in pool.map(lambda n:job(n,'validate'),names):summary['validation'].append(row);save(out/'result.json',summary)
 accepted=[x['capture'] for x in summary['validation'] if x['returncode']==0]
 # Invalid serializer version, exact reserved tail content, truncated and extended vectors.
 negatives=[];negdir=out/'negatives';negdir.mkdir(exist_ok=True)
 reserved={x['capture'] for x in json.loads((p/'out/t1071/physical89/validation.json').read_text())['rejections']}
 for name in accepted:
  b=(captures/name/'meta478').read_bytes()
  for label,data in [('field-version',bytes([b[0]^1])+b[1:]),('tail',b[:-1]+bytes([b[-1]^1])),('truncate',b[:-1]),('extend',b+b'\0')]:
   f=negdir/(name+'-'+label);f.write_bytes(data);r=subprocess.run([str(decoder),'meta',str(f)],text=True,capture_output=True,env=dict(os.environ,XDG_DATA_HOME=str(negdir)));negatives.append(dict(capture=name,case=label if label!='tail' else ('reserved-tail' if name in reserved else 'serialized-field-control'),expected_reject=label!='tail' or name in reserved,returncode=r.returncode,stderr=r.stderr))
 save(out/'negatives.json',negatives)
 if any((x['returncode']!=0)!=x['expected_reject'] for x in negatives):raise RuntimeError('negative/control expectation mismatch')
 with ThreadPoolExecutor(max_workers=4) as pool:
  for row in pool.map(lambda n:job(n,'translate'),accepted):summary['translations'].append(row);save(out/'result.json',summary)
 summary['originals_unchanged']=originals=={str(f.relative_to(captures)):sha(f) for f in captures.rglob('*') if f.is_file()};assert summary['originals_unchanged']
 summary['conforming']=[x['capture'] for x in summary['translations'] if x['returncode']==0 and json.loads((out/x['capture']/'validation.json').read_text())['conforming']]
 merged=out/'conforming-generation';merged.mkdir();collisions=[]
 for name in summary['conforming']:
  g=Path(json.loads((out/name/'validation.json').read_text())['generation'])
  for f in g.iterdir():
   target=merged/f.name
   if target.exists() and target.read_bytes()!=f.read_bytes():collisions.append(dict(capture=name,file=f.name));continue
   target.write_bytes(f.read_bytes())
 summary['collisions']=collisions
 if not collisions:
  r=subprocess.run([sys.executable,str(p/'scripts/t235_make_package.py'),str(merged),str(out/'package')],capture_output=True,text=True);(out/'package.log').write_text(r.stdout+r.stderr);summary['package_returncode']=r.returncode;summary['package_generated']=r.returncode==0
 save(out/'result.json',summary);print('DONE',len(accepted),len(summary['conforming']),summary.get('package_returncode'),flush=True)
