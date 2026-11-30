from pathlib import Path
import json,hashlib,subprocess,concurrent.futures,re
R=Path(__file__).resolve().parents[1];O=R/'out/t1274-compose108';N='108-cpu-metrics-ME1';D=R/'runtime/switch'/('build-'+N);E=D/(N+'-nx2.elf');B=Path('/home/icasula/e2-t1214-profiler')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(list(map(str,c)),cwd=R,stdout=f,stderr=f,check=True)
def main():
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  jobs=[pool.submit(run,['python3',R/'scripts/check_nro.py',R/'dist'/(N+'.nro'),E],'check_nro.log'),pool.submit(run,['python3',R/'scripts/e2_audit_09_isa.py',E,O/'isa.json'],'isa.log'),pool.submit(run,['python3',R/'scripts/t1274_binary.py',E,R/'dist'/(N+'.nro'),O/'binary'],'binary.log')]
  for j in jobs:j.result()
 assert not json.loads((O/'isa.json').read_text())['prohibited']
 assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
 old=json.loads((B/'out/t1214/off/payload.json').read_text());recipe=json.loads((O/'e1-inputs/e2-recipe.json').read_text())
 actual={p.name:sha(p) for p in D.glob('*.o')};assert actual==recipe['all_original_objects']|recipe['replace']
 archives=lambda p:set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',p.read_text()))
 arcs=archives(D/(N+'.map'));base=archives(B/'runtime/switch/build-104-profiler-off-ME1/104-profiler-off-ME1.map');extra=str(O/'e1-inputs/candidate/libregistered_cpu.a');assert arcs==base|{extra},(arcs-base,base-arcs)
 for p in base:assert sha(p)==old['archives'][p],p
 # Preserve every instrumented guest object, including the utility correction.
 rsp=B/'out/t1214/corpus.rsp';tokens=rsp.read_text().split();corpus={p:sha(p) for p in tokens}
 expected={v['name']:v['sha256'] for v in old['corpus']};assert {Path(p).name:h for p,h in corpus.items()}==expected
 objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
 for name in ['lift_registered_cpu_set','lift_registered_cpu_sample','pf_switch_init']:
  text=subprocess.check_output([objdump,'-d','--disassemble='+name,str(E)],text=True);assert '<'+name+'>:' in text;(O/(name+'.asm')).write_text(text)
 report=dict(status='PASS',reference104_sha256=sha(B/'dist/104-profiler-off-ME1.nro'),nro_sha256=sha(R/'dist'/(N+'.nro')),elf_sha256=sha(E),changed_objects=sorted(recipe['replace']),unchanged_objects=len(actual)-4,archives={p:sha(p) for p in sorted(arcs)},corpus=corpus,default_metrics=0,profiler='exact104 OFF archive unchanged',QEMU='E1 certified mocked Horizon reused; see e1-inputs/qemu.log',physical='PENDING C4/C5 Results and OFF/ON overhead',FTP=False)
 assert report['reference104_sha256']==recipe['reference']['nro_sha256']
 (O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('108 CHECK_NRO ISA PAYLOAD PASS',flush=True)
if __name__=='__main__':main()
