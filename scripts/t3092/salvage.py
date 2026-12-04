"""Collect an interrupted attempt without inventing runner completion markers."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

O=Path(sys.argv[1]);D=O/'salvage';D.mkdir(exist_ok=True)
remote=(O/'game-attempt.launched').read_text().strip()
A=['C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43'];rows=[]
def call(args):
    p=subprocess.run(A+args,capture_output=True,text=True,timeout=120)
    rows.append(dict(args=args,rc=p.returncode,stdout=p.stdout,stderr=p.stderr));return p
for name in ['runner.log','runner.pid','guest.pid','returncode','stop-reason','runner.complete','start-utc','end-utc','world-witness.jsonl','application-witness.jsonl','trap-guard.jsonl','t1984-state.jsonl']:
    call(['pull',remote+'/'+name,str(D/name)])
p=call(['shell','gzip -c '+remote+'/startup.log > '+remote+'/t3092-salvaged-startup.log.gz']);assert p.returncode==0
p=call(['pull',remote+'/t3092-salvaged-startup.log.gz',str(D/'startup.log.gz')]);assert p.returncode==0
files=[dict(name=p.name,bytes=p.stat().st_size,sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in D.iterdir() if p.is_file()]
(D/'receipt.json').write_text(json.dumps(dict(status='COLLECTED_WITHOUT_RUNNER_CLOSE',files=files,commands=rows,limits=['No cause of termination established; returncode/end/complete were not fabricated. stop-reason was written by failed resume cleanup and does not establish cause.']),indent=2)+'\n')
print('SALVAGED',len(files),'files')
