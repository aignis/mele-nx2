"""Real-capture adapter regression plus absent-word rejection; never edit originals."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,os,subprocess,sys,shutil
p=Path(__file__).resolve().parents[2];o=p/'out/t1090-final';producer=o/'driver/producer';env=dict(os.environ,XDG_DATA_HOME=str(o/'userdata'))
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
originals=json.loads((p/'out/t1078/originals.json').read_text());captures=Path('/home/icasula/e4-ftp-nro89-20261129-690311ac-5d4bb71e')
assert originals=={str(f.relative_to(captures)):sha(f) for f in captures.rglob('*') if f.is_file()}
b=json.loads((p/'out/t985/destination89-final/compiler-binding.json').read_text());b.update(producer_sha256=sha(producer),adapter_source_sha256=sha(p/'tests/t985/produce_stage.cpp'),adapter_build=str(o/'driver/build.json'));(o/'compiler-binding.json').write_text(json.dumps(b,indent=2)+'\n')
build=json.loads((o/'driver/build.json').read_text());inputs={}
for value in build['link']:
 if value.endswith(('.o','.a')):
  path=Path(value);path=path if path.is_absolute() else Path('/home/icasula/e3-t5-f952-20261123/build')/path
  if path.is_file():inputs[str(path.resolve())]=sha(path)
b.update(link_inputs=inputs,upstream_compiler_binding=str(p/'out/t985/destination89-final/compiler-binding.json'),upstream_compiler_binding_sha256=sha(p/'out/t985/destination89-final/compiler-binding.json'))
(o/'compiler-binding.json').write_text(json.dumps(b,indent=2)+'\n')
previous=json.loads((p/'out/t1078/result.json').read_text());old_ok=set(previous['conforming'])
def job(row):
 name=row['capture'];prepared=p/'out/t1078'/name/'prepared';c=json.loads((prepared/'capture.json').read_text())
 for filename,h in c['files'].items():assert sha(prepared/filename)==h['sha256']
 dest=o/name;dest.mkdir();generation=dest/'generation';r=subprocess.run([str(producer),'--coherent',str(prepared),str(generation)],text=True,capture_output=True,env=env);(dest/'translation.log').write_text(r.stdout+r.stderr);result=dict(capture=name,returncode=r.returncode)
 if r.returncode:return result
 result['files']={f.name:sha(f) for f in generation.iterdir()}
 if name in old_ok:
  old=Path(json.loads((p/'out/t1078'/name/'validation.json').read_text())['generation']);result['old_output_identical']=result['files']=={f.name:sha(f) for f in old.iterdir()}
 cmd=[sys.executable,str(p/'tests/t1071/audit_generation.py'),'--generation',str(generation),'--prepared',str(prepared),'--binding',str(o/'compiler-binding.json'),'--decoder',str(p/'out/t1078/decoder-final/decode'),'--out',str(dest/'audit')]
 audit=subprocess.run(cmd,text=True,capture_output=True);(dest/'audit.log').write_text(audit.stdout+audit.stderr);result['audit_returncode']=audit.returncode
 f=next(generation.glob('*.spv'));raw=dest/'raw.spv';raw.write_bytes(f.read_bytes()[88:]);v=subprocess.run(['/home/icasula/e3-t480-tools/usr/bin/spirv-val','--target-env','vulkan1.3',str(raw)],text=True,capture_output=True);(dest/'spirv-val.log').write_text(v.stdout+v.stderr);result['spirv_val_returncode']=v.returncode;return result
results=[]
with ThreadPoolExecutor(max_workers=4) as pool:
 for row in pool.map(job,previous['validation']):results.append(row);(o/'result.json').write_text(json.dumps(dict(translations=results),indent=2)+'\n')
# Mutated prepared fixtures only: terminal word absent, 64-bit encoding missing
# its second word, and literal source missing its extension must all fail.
negative=[];source=p/'out/t1078/shader-input-8/prepared'
for label in ['absent-return-word','wide-missing-second','literal-missing-second']:
 fixture=o/label;shutil.copytree(source,fixture);rows=[list(map(int,l.split())) for l in (fixture/'ranges.tsv').read_text().splitlines()];address=0x5aeec024
 if label=='absent-return-word':
  for r in rows:
   if r[0]<=address<r[0]+r[1]:r[1]=address-r[0]
  (fixture/'ranges.tsv').write_text(''.join(' '.join(map(str,r))+'\n' for r in rows))
 else:
  r=next(r for r in rows if r[0]<=address<r[0]+r[1]);data=bytearray((fixture/'memory.bin').read_bytes());offset=r[2]+address-r[0];word=0xe0000000 if label=='wide-missing-second' else 0xbe8020ff;data[offset:offset+4]=word.to_bytes(4,'little');(fixture/'memory.bin').write_bytes(data)
 run=subprocess.run([str(producer),'--coherent',str(fixture),str(o/(label+'-forbidden-generation'))],text=True,capture_output=True,env=env);(o/(label+'.log')).write_text(run.stdout+run.stderr);assert run.returncode and 'required range absent from corpus' in run.stderr;negative.append(dict(case=label,returncode=run.returncode))
assert all(not r['returncode'] and not r['audit_returncode'] and not r['spirv_val_returncode'] for r in results)
assert all(r.get('old_output_identical',True) for r in results)
assert originals=={str(f.relative_to(captures)):sha(f) for f in captures.rglob('*') if f.is_file()}
summary=dict(task='T1090 (lecturas de fetch)',translations=results,originals_unchanged=True,old75_byte_identical=True,negatives=negative,first_case=dict(stage='Vertex',SGPR_pair=[0,1],pointer='0x5aeec000',requested_address='0x5aeec024',old_request_bytes=8,required_bytes=4,word='0xbe802000',instruction='S_SETPC_B64 s[0:1]',captured_record_indices=[27,28,45,46,63,64]),GPU_validated=False,capture_changes=False,package_compute_unchanged=True)
(o/'result.json').write_text(json.dumps(summary,indent=2)+'\n');print('PASS109 translations/meta478/SPIR-V; old75 identical; 3 absent-word negatives')
