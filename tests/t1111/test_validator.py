from pathlib import Path
import argparse,subprocess,shutil,json
R=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--build',required=True);a=p.parse_args();B=Path(a.build).resolve();O=B/'validator-tests';O.mkdir(exist_ok=False)
script=R/'tests/t1111/validate_results.py';source=B/'tests/thor-results'
cmd=['python3',str(script),str(source),'--package',str(B)]
v=subprocess.run(cmd,capture_output=True,text=True);assert v.returncode==0,v.stderr
results={'complete_consumed_fields':'PASS'}
for name,filename,kind in [('consumed','case-00-cpp.bin','flip'),('trailing','case-00-arm64.bin','append'),('ordered','case-00-cpp.writes','flip')]:
 D=O/name;shutil.copytree(source,D);f=D/filename;raw=bytearray(f.read_bytes())
 if kind=='append':raw.append(0)
 else:raw[32]^=1
 f.write_bytes(raw);v=subprocess.run(['python3',str(script),str(D),'--package',str(B)],capture_output=True,text=True)
 assert v.returncode!=0,name;(O/(name+'.log')).write_text(v.stdout+v.stderr);results[name]='PASS rejected'
v=subprocess.run(cmd+['--physical'],capture_output=True,text=True);assert v.returncode!=0 and 'not a physical Switch2 log' in v.stderr
(O/'physical.log').write_text(v.stdout+v.stderr);results['thor_cannot_certify_switch']='PASS rejected'
(O/'summary.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
