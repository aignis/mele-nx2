from pathlib import Path
import json,subprocess
root=Path(__file__).resolve().parents[2];out=root/'out/t751/candidate';out.mkdir(parents=True,exist_ok=True);p=Path('/home/icasula/e2-t721-pc-runtime/out/t721')
j=next(x for x in json.loads((p/'rebuild-results.json').read_text()) if x['source'].endswith('/shared_memory_barrier_pass.cpp'))
src=Path(j['source']).read_text();old='shared_memory_size == 0 || threadgroup_size > GcnSubgroupSize ||';assert src.count(old)==1;src=(root/'tests/t748/candidate_barrier.cpp').read_text();assert src==Path(j['source']).read_text().replace(old,'shared_memory_size == 0 ||');(out/'barrier.cpp').write_text(src)
cmd=[str(out/'barrier.cpp') if x==j['source'] else str(out/'barrier.o') if x==j['object'] else str(out/'barrier.d') if x==str(Path(j['object']).with_suffix('.d')) else x for x in j['command']];(out/'compile.json').write_text(json.dumps(cmd))
with (out/'compile.log').open('w') as f:c=subprocess.run(cmd,stdout=f,stderr=f)
print('COMPILE',c.returncode,flush=True);assert c.returncode==0
cmd=json.loads((root/'out/t751/build/link.json').read_text());cmd=[str(out/'barrier.o') if x==j['object'] else str(out/'lift-host') if x==str(root/'out/t751/build/lift-host') else '-Wl,-Map='+str(out/'lift-host.map') if x.startswith('-Wl,-Map=') else x for x in cmd];(out/'link.json').write_text(json.dumps(cmd))
with (out/'link.log').open('w') as f:c=subprocess.run(cmd,stdout=f,stderr=f)
print('LINK',c.returncode,flush=True);assert c.returncode==0
