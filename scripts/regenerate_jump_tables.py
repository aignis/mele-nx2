"""Regenerate metadata-bearing chunks; retain verified identical ABI-v2 objects."""
import argparse,concurrent.futures,hashlib,json,shutil,subprocess,sys,time
from pathlib import Path
import cpu_abi
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--sources',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];stage=a.stage.resolve();baseline=a.baseline.resolve();sources=a.sources.resolve();inv=json.loads(a.inventory.read_text());names=sorted({x['chunk'] for x in inv});out=stage/'corpus-evaluation';out.mkdir(exist_ok=False)
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
exe=stage/'relift.exe';compiler=Path('C:/Program Files/LLVM/bin/clang.exe');commands=[]
for mode in ['on','off']:
 d=out/mode
 for sub in ['objects','emitted','elf']:(d/sub).mkdir(parents=True,exist_ok=True)
def job(item):
 mode,name=item;d=out/mode;old=baseline/'corpus-evaluation'/mode;source=sources/(name+'.s');oldasm=old/'emitted'/name/(name+'.s')
 output=d/'emitted'/name;cmd=[str(exe)]+(['--no-liveness'] if mode=='off' else [])+[str(sources/'guest_image.bin'),str(source),str(output)]
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(d/'emitted'/(name+'.txt')).write_bytes(r.stdout)
 if r.returncode:raise RuntimeError((name,mode,r.stdout[-2000:]))
 asm=output/(name+'.s');report=json.loads((output/'relift.json').read_text());expected=[x for x in inv if x['chunk']==name]
 got=report['jump_tables'];want=[{'function':'0x'+x['fn'],'site':'0x'+x['site'],'targets':['0x'+v for v in x['targets']]} for x in expected]
 assert sorted(got,key=lambda r:(r['function'],r['site']))==sorted(want,key=lambda r:(r['function'],r['site'])),(name,'metadata lost')
 assert report['unsupported_references']==0
 changed=asm.read_bytes()!=oldasm.read_bytes();obj=d/'objects'/(name+'.o');lowercmd=None
 if changed:
  lowercmd=[sys.executable,str(root/'scripts/lower_pfof_chunk.py'),str(asm),str(d/'elf'/(name+'.s')),str(d/'objects'/(name+'.s')),str(compiler)]
  r=subprocess.run(lowercmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(d/'objects'/(name+'-lower.txt')).write_bytes(r.stdout)
  if r.returncode:raise RuntimeError((name,mode,r.stdout[-2000:]))
 else:shutil.copyfile(old/'objects'/(name+'.o'),obj)
 cpu_abi.require([obj])
 return {'mode':mode,'chunk':name,'changed':changed,'tables':len(got),'emit_command':cmd,'lower_command':lowercmd,'source_sha256':h(source),'emitted_sha256':h(asm),'object_sha256':h(obj),'prior_object_sha256':h(old/'objects'/(name+'.o'))}
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
 for i,row in enumerate(pool.map(job,[(mode,name) for mode in ['on','off'] for name in names])):
  rows.append(row)
  if (i+1)%20==0:print('RECOVERED',i+1,'changed',sum(r['changed'] for r in rows),flush=True)
  (stage/'partial.json').write_text(json.dumps(rows,indent=2))
for mode in ['on','off']:
 old=baseline/'corpus-evaluation'/mode
 for obj in (old/'objects').glob('*.o'):
  dest=out/mode/'objects'/obj.name
  if not dest.exists():shutil.copyfile(obj,dest)
 allobjects=list((out/mode/'objects').glob('*.o'));assert len(allobjects)==466;cpu_abi.require(allobjects)
 (out/mode/'object-origins.json').write_text(json.dumps({obj.name:{'sha256':h(obj),'baseline_sha256':h(old/'objects'/obj.name),'recompiled':next((r['changed'] for r in rows if r['mode']==mode and r['chunk']==obj.stem),False)} for obj in allobjects},indent=2))
(stage/'regeneration.json').write_text(json.dumps({'status':'ABI_V2_REGENERATED_NOT_PROMOTED','emitter_sha256':h(exe),'compiler_sha256':h(compiler),'inventory_sha256':h(a.inventory),'metadata_sites':len(inv),'rows':rows},indent=2)+'\n')
print('JUMP_TABLE_REGENERATION_PASS',len(rows),sum(r['changed'] for r in rows),flush=True)
