"""Drive the extended PS4Recomp operand emitter; no second emitter/backend."""
from pathlib import Path
import argparse,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--install',action='store_true');a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False);records=[];pending=[]
for spec,name,file in [('core_605120','lift_cpp_core_605120','lift_cpp_core.cpp'),('prefix_604f7c','lift_cpp_prefix_604f7c','lift_cpp_prefix.cpp')]:
 d=o/spec;cmd=['python3',str(R/'tests/t1087/emit.py'),'/mnt/v/masseffect/me1-sw2/out/t1087/cfg.json',str(d),'--spec',str(R/'tests/t1174/regions'/(spec+'.json')),'--ordered','--function',name];subprocess.run(cmd,check=True)
 generated=(d/'core.cpp').read_bytes();target=R/'runtime/switch/source'/file;pending.append((target,generated));plan=json.loads((d/'analysis.json').read_text());records.append(dict(spec=spec,function=name,instructions=len(plan['instructions']),source_sha256=hashlib.sha256(generated).hexdigest(),flag_live_in=plan['flag_live_in'],flag_live_out=plan['flag_live_out'],exported_flags=plan['exported_flags'],entries=plan['entries'],exits=plan['exits'],command=cmd))
for target,data in pending:
 if a.install:target.write_bytes(data)
 else:assert target.read_bytes()==data,'stale/manual C++ body: '+str(target)
s=R/'runtime/switch/source';adapt=(s/'lift_cpp_prefix_adapter.S').read_text().replace('lift_cpp_prefix_guest_entry','lift_cpp_core_guest_entry').replace('lift_cpp_prefix_604f7c','lift_cpp_core_605120');assert adapt==(s/'lift_cpp_core_adapter.S').read_text(),'ABI bridge changed beyond symbols'
(o/'generation.json').write_text(json.dumps(dict(status='PASS',regions=records,emitter_sha256=hashlib.sha256((R/'tests/t1087/emit.py').read_bytes()).hexdigest(),analyzer_sha256=hashlib.sha256((R/'tests/t1087/region.py').read_bytes()).hexdigest(),adapter_changed_symbols_only=True,production_sources_match=True),indent=2)+'\n')
