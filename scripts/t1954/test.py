from pathlib import Path
import subprocess,json,hashlib,sys
W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=Path('/mnt/v/masseffect/me1-sw2/out/t1954-thor-console-load');T=Path('/tmp/me1-build/t1954');O.mkdir(exist_ok=True);T.mkdir(parents=True,exist_ok=True)
C=sys.argv[1];checks=[]
for n in ['test.c','witness.h','decode.h']:
 p=W/'scripts/t1954'/n;b=subprocess.check_output(['git','-C','/mnt/v/masseffect/me1-sw2','show',C+':scripts/t1954/'+n]);assert b==p.read_bytes();checks.append(dict(path='scripts/t1954/'+n,sha256=hashlib.sha256(b).hexdigest()))
(T/'trap-guard.jsonl').write_text('')
cmd=['aarch64-linux-gnu-gcc','-static','-O1','-g',str(W/'scripts/t1954/test.c'),'-o',str(T/'test')];subprocess.run(cmd,check=True)
p=subprocess.run(['qemu-aarch64-static',str(T/'test')],cwd=T,capture_output=True,text=True,timeout=30);(O/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
records=[json.loads(x) for x in (T/'world-witness.jsonl').read_text().splitlines()];w=next(x for x in records if x['root_matches_MapNOR01']);assert w['root_matches_MapNOR01'] and w['nodes'][-1]['name']=='MapNOR01';assert any(x['eax']==1 and x['nodes'][-1]['name']=='entrymenu' and not x['root_matches_MapNOR01'] for x in records)
guards=[json.loads(x) for x in (T/'trap-guard.jsonl').read_text().splitlines()];assert [g['reason'] for g in guards]==['unexpected_pc','return_guest_base_mismatch','application_guest_base_mismatch','unsupported_displaced_opcode'];assert all(len(g['registers'])==31 for g in guards)
(O/'qemu-guards.json').write_text(json.dumps(guards,indent=2)+'\n')
(O/'test.json').write_text(json.dumps(dict(status='PASS_QEMU',commit=C,command=cmd,sources=checks,log_sha256=hashlib.sha256((O/'qemu.log').read_bytes()).hexdigest(),witness=w),indent=2)+'\n');print('PASS_QEMU')
