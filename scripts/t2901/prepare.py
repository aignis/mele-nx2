"""Bind existing timing artifacts and candidate equivalence by hash; no Thor access."""
from pathlib import Path
import argparse,json,os
from pairs import sha,gate
p=argparse.ArgumentParser();p.add_argument('--instruction',type=Path,required=True);p.add_argument('--candidate',type=Path);p.add_argument('--equivalence',type=Path);p.add_argument('--equivalence-arm64',type=Path);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--results',type=Path,required=True);p.add_argument('--repetitions',type=int,default=256);p.add_argument('--adb',default='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe');a=p.parse_args()
def local(s):return Path(s.replace('/mnt/v/','V:/')) if os.name=='nt' else Path(s)
def entry(p):
 b=json.loads(p.read_text());exe=local(b['binary']['path']);assert sha(exe)==b['binary']['sha256'];return dict(receipt=str(p.resolve()),receipt_sha256=sha(p),binary=str(exe.resolve()),binary_sha256=sha(exe))
m=dict(task='T2901',pairs=8,repetitions=a.repetitions,stabilize_seconds=30,adb=a.adb,serial='ff1a3e43',output=str(a.results.resolve()),instruction=entry(a.instruction),protocol_origin='T2864: instruction/block alternating, 8 pairs, 30s stabilization, observed frequency/temperature every 2s; clocks not forced',status='REFERENCE_READY_CANDIDATE_EQUIVALENCE_PENDING')
if a.candidate or a.equivalence:
 assert a.candidate and a.equivalence;m['block']=entry(a.candidate);m['equivalence']=dict(receipt=str(a.equivalence.resolve()),sha256=sha(a.equivalence));
 if a.equivalence_arm64:m['equivalence_arm64']=dict(receipt=str(a.equivalence_arm64.resolve()),sha256=sha(a.equivalence_arm64))
 gate(m);m['status']='READY_FOR_EXPLICIT_EXECUTE'
a.manifest.parent.mkdir(parents=True,exist_ok=True);a.manifest.write_text(json.dumps(m,indent=2)+'\n');print(m['status'])
