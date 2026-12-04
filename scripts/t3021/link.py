"""Clean link-only composition of T3019; no source compilation and no FTP."""
from pathlib import Path
import subprocess,hashlib,json,os
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3021';B=Path('/home/icasula/me1-build/t3019/ru');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt=json.loads((R/'out/t3019/full-receipt.json').read_text());assert receipt['returncode']==0
rows=json.loads((R/'out/t3019/compiled-objects.json').read_text())
for row in rows:
 assert sha(Path(row['object']))==row['object_sha256'],row['object']
 assert sha(Path(row['source']))==row['source_sha256'],row['source']
commands=subprocess.check_output(['ninja','-C',str(B),'-t','commands',str(R/'out/t3019/bin/masseffect')],text=True).splitlines();cmd=next(l for l in reversed(commands)if 'aarch64-none-elf-g++'in l and ' -o 'in l)
cmd=cmd.replace('/out/t3019/bin/','/out/t3021/');cmd=cmd.replace(' -o ',' -Wl,-Map,'+str(O/'masseffect.map')+' -o ',1)
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\ncd '+str(B)+'\n'+cmd+'\n')
env=os.environ.copy();env['DEVKITPRO']='/opt/devkitpro'
p=subprocess.run(['bash',str(O/'run-link.sh')],cwd=B,env=env,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
W=Path(__file__).resolve().parents[2]
p=subprocess.run(['python3',str(W/'scripts/check_nro.py'),str(O/'masseffect.nro'),str(O/'masseffect')],capture_output=True,text=True);(O/'check_nro.log').write_text(p.stdout+p.stderr)
loads={l[5:].strip()for l in (O/'masseffect.map').read_text().splitlines()if l.startswith('LOAD ')and l[5:].strip()!='linker stubs'}
selected={str((B/p).resolve()if not Path(p).is_absolute()else Path(p)):sha((B/p).resolve()if not Path(p).is_absolute()else Path(p))for p in loads if ((B/p)if not Path(p).is_absolute()else Path(p)).is_file()}
libs={n:h for n,h in selected.items()if n.endswith('.a')}
r=dict(task='T3021',status='LINKED_CHECK_NRO_'+('PASS'if p.returncode==0 else 'FAIL')+'_REVIEW_ISA_PENDING',base='d756acd9ad3ba0cab0877cafb0dec3c987e0f774',fork_commit=receipt['fork_commit'],producer='out/t3019/full-receipt.json',producer_sha256=sha(R/'out/t3019/full-receipt.json'),objects_verified=len(rows),selected=selected,libraries=libs,command=cmd,artifacts={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['masseffect','masseffect.stripped.elf','masseffect.map','masseffect.nro']},gates=dict(link='PASS',check_nro=p.returncode),limits=['PARTIAL_PROVENANCE: T3019 does not accredit all header/source-to-object bindings.','No physical functional boot; QEMU does not implement Horizon GPU services.','Review and ISA required for exact delivered SHA; no FTP.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status']);print(r['artifacts']['masseffect.nro']);print(p.stdout[-1800:])
