"""Isolated saved-CFG corpus emission/assembly using frozen v2 packages; no promotion."""
import argparse,concurrent.futures,collections,hashlib,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--sources',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
root=Path(__file__).resolve().parents[1];stage=a.stage.resolve();exe=stage/'relift.exe';sources=a.sources.resolve();out=stage/'corpus-evaluation';out.mkdir(exist_ok=a.resume)
sys.path.insert(0,str(root/'tools'));import macho_asm_to_elf as convert;from rewrite_flagm2 import rewrite
sys.path.insert(0,str(root/'scripts'));import cpu_abi
h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
frozen=json.loads((stage/'frozen-source.json').read_text());checked=0
for rel,sha in frozen['files'].items():
 if rel.replace(chr(92),'/').startswith('pkg/'):
  assert h(stage/'lifter'/rel)==sha,rel;checked+=1
srcs=sorted(sources.glob('code_*.s'));assert len(srcs)==465
before={str(f):h(f) for f in srcs+[sources/'guest_modules_synth.s',sources/'guest_image.bin']}
compiler=Path('C:/Program Files/LLVM/bin/clang.exe');results={'frozen_package_files_verified':checked,'emitter_binary_sha256':h(exe),'inputs':before,'compiler':{'path':str(compiler),'sha256':h(compiler)},'modes':{}}
for mode in ['on','off']:
 d=out/mode;d.mkdir(exist_ok=a.resume);args=[str(exe)]+(['--no-liveness'] if mode=='off' else [])+[str(sources/'guest_image.bin'),str(sources),str(d/'emitted')]
 if not (a.resume and len(list((d/'emitted').glob('*/relift.json')))==465):
  with (d/'emit.txt').open('wb') as log:subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True)
 modargs=[str(exe)]+(['--no-liveness'] if mode=='off' else [])+[str(sources/'guest_image.bin'),str(sources/'guest_modules_synth.s'),str(d/'module')]
 if not (a.resume and (d/'module/relift.json').exists()):
  with (d/'module.txt').open('wb') as log:subprocess.run(modargs,stdout=log,stderr=subprocess.STDOUT,check=True)
 (d/'elf').mkdir(exist_ok=a.resume);(d/'objects').mkdir(exist_ok=a.resume)
 inputs=[(f.stem,d/'emitted'/f.stem/f.name) for f in srcs]+[('guest_modules_synth',d/'module/guest_modules_synth.s')]
 def compile_chunk(item):
  name,source=item;elf=d/'elf'/(name+'.s');target=d/'objects'/(name+'.s');obj=target.with_suffix('.o');log=d/'objects'/(name+'.log')
  stats=collections.Counter();cached=a.resume and obj.exists() and target.exists() and log.exists() and not log.read_bytes()
  if cached:
   cpu_abi.require([obj])
   for op in ['axflag','xaflag']:
    count=target.read_text().count('// '+op+' (FEAT_FlagM2)')
    if count:stats[op+' dead']=count
  else:
   r=subprocess.run([sys.executable,str(root/'scripts/lower_pfof_chunk.py'),str(source),str(elf),str(target),str(compiler)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   if r.returncode:raise RuntimeError((name,r.stderr.decode(errors='replace')))
   stats.update(json.loads(r.stdout))
  command=[str(compiler),'--target=aarch64-none-elf','-mcpu=cortex-a78c+crypto','-c',str(target),'-o',str(obj)]
  cpu_abi.require([obj]);report=json.loads((source.parent/'relift.json').read_text())
  return {'chunk':name,'reused_completed_object':cached,'functions':report['functions'],'instructions':report['instructions'],'skip_flags_count':report['skip_flags_count'],'skip_flags_by_opcode':report['skip_flags_by_opcode'],'unsupported_references':report['unsupported_references'],'saved_shims':report['flag_neutral_saved_shims'],'source_sha256':h(source),'lowered_sha256':h(target),'object_sha256':h(obj),'rewrite':dict(stats),'command':command}
 rows=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
  for i,row in enumerate(pool.map(compile_chunk,inputs)):
   rows.append(row)
   if (i+1)%20==0:print(mode,'assembled',i+1,flush=True)
 result={'chunks':len(rows),'instructions':sum(r['instructions'] for r in rows),'functions':sum(r['functions'] for r in rows),'skip_flags_count':sum(r['skip_flags_count'] for r in rows),'unsupported_references':sum(r['unsupported_references'] for r in rows),'rows':rows,'emit_commands':[args,modargs]}
 assert result['unsupported_references']==0
 if mode=='off':assert result['skip_flags_count']==0
 (d/'results.json').write_text(json.dumps(result,indent=2)+'\n');results['modes'][mode]=result
 (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
 print(mode,'COMPLETE',result['chunks'],'skip_flags',result['skip_flags_count'],flush=True)
on={r['chunk']:r for r in results['modes']['on']['rows']};off={r['chunk']:r for r in results['modes']['off']['rows']};comparisons=[]
for name,row in on.items():
 other=off[name];assert row['instructions']==other['instructions'] and row['functions']==other['functions']
 diff=row['lowered_sha256']!=other['lowered_sha256'];assert diff==bool(row['skip_flags_count']),(name,diff,row['skip_flags_count'])
 comparisons.append({'chunk':name,'skip_flags_count':row['skip_flags_count'],'lowering_changed':diff})
assert before=={str(f):h(f) for f in srcs+[sources/'guest_modules_synth.s',sources/'guest_image.bin']}
results['on_off_comparison']=comparisons;results['status']='ASSEMBLED_ABI_V2_NOT_PROMOTED';(out/'results.json').write_text(json.dumps(results,indent=2)+'\n');print('CORPUS_ON_OFF_COMPLETE',flush=True)
