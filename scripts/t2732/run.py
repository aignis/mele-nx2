"""Entrypoint separating legacy native coverage from versioned data validation.
No flattening, generated ranges, zero-fill or descendant snapshots are supplied.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('/mnt/v/masseffect/me1-sw2'));group=p.add_mutually_exclusive_group(required=True);group.add_argument('--check-versioned',type=Path);group.add_argument('--legacy',nargs='+');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.check_versioned:
 cap=a.check_versioned.resolve();exe=a.root/'out/t2546/me1_replay-linux'
 assert cap.is_file() and exe.is_file()
 assert hashlib.sha256(exe.read_bytes()).hexdigest()=='ad586be586b8f504a8f9dc8252580f617f24fb3e5444d179f9837578f0f6dcb1'
 cmd=[str(exe),'--check-temporal',str(cap)];r=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
 result=dict(mode='versioned-validation-only',command=cmd,capture_sha256=hashlib.sha256(cap.read_bytes()).hexdigest(),validator_rc=r.returncode,stdout=r.stdout,stderr=r.stderr,backend_executed=False,frame3_abort_reproduction=False,limitation='Existing strict temporal reader only; native consumption of versioned memory/events is not connected. Validation does not authorize replay or attribution. No missing bytes or PM4-generated descendants materialized.')
 rc=r.returncode if r.returncode else 3
else:
 assert len(a.legacy)%2==0,'Legacy args: capture target pairs'
 exe=a.root/'out/t2732/replay-control';cmd=[str(exe),*a.legacy]
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
 result=dict(mode='historical-native-coverage-only',command=cmd,rc=r.returncode,stdout=r.stdout,stderr=r.stderr,frame3_abort_reproduction=False,limitation='Legacy me1cap memory snapshots do not retain versions per consumption; cannot reproduce Owners frame3 or establish F4-22 lifetime correctness. Timing is native fixture cost only, not Switch CP frame time.')
 rc=r.returncode
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(result['mode'],'result',rc,'frame3_abort_reproduction=False');sys.exit(rc)
