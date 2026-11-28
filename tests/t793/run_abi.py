#!/usr/bin/env python3
"""Serial acceptance suites; choose a new output directory to preserve prior evidence."""
import argparse,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
r=Path(__file__).resolve().parents[2];results=[]
try:
 for mode in ['none','legacy','row']:
  cmd=[sys.executable,str(r/'tests/arm64/indirect/acceptance/run_slow.py'),'--cache',mode,'--out',str(a.out/('slow-'+mode))]
  x=subprocess.run(cmd,capture_output=True,text=True,timeout=60);(a.out/('slow-'+mode+'.log')).write_text(x.stdout+x.stderr);results.append({'suite':'slow-'+mode,'rc':x.returncode});print('SLOW',mode,x.returncode,flush=True);assert x.returncode==0
 x=subprocess.run([sys.executable,str(r/'tests/hle_reentry/run.py'),str(a.out/'hle-reentry')],capture_output=True,text=True,timeout=90);(a.out/'hle-reentry.log').write_text(x.stdout+x.stderr);results.append({'suite':'hle-reentry','rc':x.returncode});print('HLE_REENTRY',x.returncode,flush=True);assert x.returncode==0
finally:(a.out/'abi-results.json').write_text(json.dumps(results,indent=2)+'\n')
