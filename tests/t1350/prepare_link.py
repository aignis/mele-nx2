from pathlib import Path
import argparse,json,shlex,hashlib
p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--producer',required=True,type=Path);p.add_argument('--target',required=True);p.add_argument('--package',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--runtime-dir',type=Path);a=p.parse_args()
r=json.loads((a.package/'native-receipt.json').read_text());d=json.loads(a.base.read_text());protected={'lift_perf.o','lift_overlay.o'}
for rel,h in r['repo_sources'].items():assert hashlib.sha256((a.producer/rel).read_bytes()).hexdigest()==h,rel
old=next(x.split('=',1)[1] for x in d['command'] if x.startswith('GFX_TARGET='));command=[]
for token in d['command']:
 token=token.replace(old,a.target)
 if token.startswith('VIDEOCORE_LIB='):token='VIDEOCORE_LIB='+str(a.package/'libshadps4_videocore_sw2.a')
 if token.startswith('MAKE='):
  words=shlex.split(token[5:]);new=[];i=0
  while i<len(words):
   if words[i]=='-o' and i+1<len(words) and Path(words[i+1]).name in protected:i+=2;continue
   new.append(words[i]);i+=1
  # Mark source prerequisites newer; rebuild under the final producer flags.
  new+=['--what-if='+str(a.producer/'runtime/switch/source'/n) for n in ['lift_perf.c','lift_overlay.c','lift_overlay.h']]
  token='MAKE='+shlex.join(new)
 command.append(token)
d.update(command=command,cwd=str(a.producer/'runtime/switch'),status='T1350: pre/post link_guard.py required; no implicit acceptance')
if a.runtime_dir:
 assert a.runtime_dir.resolve().parent==(a.producer/'runtime/switch').resolve()
 assert a.runtime_dir.name=='build-'+a.target
 # Generated, reproducible objects only. This prevents inherited timestamps winning.
 for name in protected:(a.runtime_dir/name).unlink(missing_ok=True)
a.output.write_text(json.dumps(d,indent=2)+'\n');print('Prepared command: two runtime objects must rebuild, whole verified video_core archive selected')
