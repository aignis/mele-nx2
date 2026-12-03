from pathlib import Path
import hashlib,json,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2656/qemu';O.mkdir(exist_ok=True);rows=[];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bank=R/'out/t2624-on-04/capture-arm';proof=json.loads(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','1462e9cf:metadata/tasks/T2624/proof.json']));assert proof['tests']['on']['status']=='PASS_ISOLATED_ON_PATH'
for mode in ['happy','cancel','timeout','prestop']:
 d=O/mode;d.mkdir(exist_ok=True);cmd=['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(bank),str(d),mode];p=subprocess.run(cmd,capture_output=True,text=True,timeout=90);(O/(mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(mode,p.stderr);assert 'PASS'in p.stdout;rows.append(dict(mode=mode,command=cmd,binary_sha256=sha(bank),stdout=p.stdout))
owner=R/'out/t2624-owner-02/owner-arm';p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',owner],capture_output=True,text=True,timeout=90);(O/'owner.log').write_text(p.stdout+p.stderr);assert p.returncode==0
(O/'receipt.json').write_text(json.dumps(dict(status='PASS_QEMU_CAPTURE_AND_CP_OWNER',cases=rows,owner_binary_sha256=sha(owner),owner_stdout=p.stdout,source_proof='1462e9cf:T2624',limits=proof['limits']),indent=2)+'\n');print('PASS_QEMU_CAPTURE_AND_CP_OWNER')
