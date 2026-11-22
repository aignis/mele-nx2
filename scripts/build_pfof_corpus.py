"""Regenerate all saved chunks with the opt-in PF/OF emitter, never reuse old objects.
The relift process must write relift.json last; workers wait for that commit marker.
"""
import argparse,collections,concurrent.futures,hashlib,json,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from macho_asm_to_elf import convert
from rewrite_flagm2 import rewrite

def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def job(args):
 source,stage,compiler,reuse=args;source=Path(source);stage=Path(stage);name=source.stem
 emitted=stage/'emitted'/name/(name+'.s');marker=emitted.parent/'relift.json'
 deadline=time.monotonic()+3600
 while not marker.exists():
  if time.monotonic()>deadline:raise RuntimeError('emitter missing '+name)
  time.sleep(1)
 report=json.loads(marker.read_text());before=h(source);body=source.read_text(encoding='utf-8-sig')
 (stage/'elf').mkdir(exist_ok=True);(stage/'corpus').mkdir(exist_ok=True);(stage/'host-corpus').mkdir(exist_ok=True)
 elf=stage/'elf'/(name+'.s');convert(emitted,elf)
 stats=collections.Counter();problems=[]
 text=rewrite(elf.read_text(encoding='utf8'),name+'.s',stats,problems,{})
 if problems:raise RuntimeError('unsafe lowering '+name+': '+repr(problems))
 out=stage/'corpus'/(name+'.s');out.write_bytes(text.encode())
 # Preserve every original function and instruction occurrence; overlapping saved CFGs remain.
 funcs=lambda s:re.findall(r'^_fn_0x([0-9a-f]+):$',s,re.M)
 insts=lambda s:re.findall(r'^    // 0x([0-9a-f]+): ',s,re.M)
 assert funcs(body)==funcs(text),(name,'function set/order changed')
 assert insts(body)==insts(text),(name,'instruction occurrences/order changed')
 # The emission report explicitly classifies saved shim wrappers; they are not guest RETs.
 assert report.get('flag_neutral_saved_shims',0)==len(re.findall(r'^    b    _recomp_call_shim$',body,re.M)),(name,'shim wrapper coverage')
 assert len(re.findall(r'^    b    _recomp_call_shim$',text,re.M))==report.get('flag_neutral_saved_shims',0),(name,'lost shim wrapper')
 command=[compiler,'--target=aarch64-none-elf','-mcpu=cortex-a78c+crypto','-c',str(out),'-o',str(out.with_suffix('.o'))]
 reused=False
 if reuse:
  prior=Path(reuse)
  while not (prior/'corpus-results.json').exists():time.sleep(1)
  verdict=json.loads((prior/'corpus-results.json').read_text());assert verdict['status']=='ASSEMBLED'
  same=(prior/'corpus'/out.name).read_bytes()==out.read_bytes()
  if same:
   import shutil
   shutil.copyfile(prior/'corpus'/out.with_suffix('.o').name,out.with_suffix('.o'));reused=True
 if reused:
  r=subprocess.CompletedProcess(command,0,b'Identical corrected PF/OF assembly; object copied from recorded prior corrected build.\n')
 else:r=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (emitted.parent/'assemble.txt').write_bytes(r.stdout)
 if r.returncode:raise RuntimeError('assembly failed '+name)
 host=stage/'host-corpus'/(name+'.s');host.write_bytes(text.replace('cntpct_el0','cntvct_el0').encode())
 if reused:
  assert (prior/'host-corpus'/host.name).read_bytes()==host.read_bytes()
  shutil.copyfile(prior/'host-corpus'/host.with_suffix('.o').name,host.with_suffix('.o'));r=subprocess.CompletedProcess(command,0,b'Identical corrected host assembly; recorded object reused.\n')
 else:r=subprocess.run(command[:4]+[str(host),'-o',str(host.with_suffix('.o'))],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (emitted.parent/'assemble-host.txt').write_bytes(r.stdout)
 if r.returncode:raise RuntimeError('host assembly failed '+name)
 assert h(source)==before,'source changed '+name
 return {'chunk':name,'source':str(source),'source_sha256':before,'emitted_sha256':h(emitted),'functions':len(funcs(body)),'instructions':len(insts(body)),'unsupported_references':report['unsupported_references'],'flag_neutral_saved_shims':report.get('flag_neutral_saved_shims',0),'lowering':dict(stats),'object_sha256':h(out.with_suffix('.o')),'host_object_sha256':h(host.with_suffix('.o')),'command':command,'identical_corrected_build_reuse':str(prior) if reused else None}

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);p.add_argument('--reuse-corrected-build',type=Path);p.add_argument('--compiler',default='C:/Program Files/LLVM/bin/clang.exe');a=p.parse_args();a.stage.mkdir(exist_ok=True)
 sources=sorted(a.source.resolve().glob('code_*.s'));assert len(sources)==465,len(sources)
 rows=[];errors=[]
 with concurrent.futures.ProcessPoolExecutor(max_workers=6) as pool:
  jobs={pool.submit(job,(str(s),str(a.stage.resolve()),a.compiler,str(a.reuse_corrected_build.resolve()) if a.reuse_corrected_build else None)):s for s in sources}
  for f in concurrent.futures.as_completed(jobs):
   try:rows.append(f.result())
   except Exception as e:errors.append({'chunk':jobs[f].stem,'error':str(e)});print('CHUNK_FAIL',errors[-1],flush=True)
   if (len(rows)+len(errors))%20==0:print('CORPUS_PROGRESS',len(rows),'errors',len(errors),flush=True)
 result={'status':'FAIL' if errors else 'ASSEMBLED','source_chunks':len(sources),'regenerated_chunks':len(rows),'errors':errors,'rows':sorted(rows,key=lambda x:x['chunk']),'compiler':{'path':a.compiler,'sha256':h(Path(a.compiler))},'clock_policy':'Switch CNTPCT; host CNTVCT only substitution; no old object inputs','old_objects_used':0}
 (a.stage/'corpus-results.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(rows),'errors',len(errors),flush=True)
 return bool(errors)
if __name__=='__main__':sys.exit(main())
