from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3306');B=Path('/tmp/me1-build/t3306-bank');O.mkdir(parents=True,exist_ok=True);B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];ref='a3ea225993a167e599244c1c30b05b4ed867bc50';data=subprocess.check_output(G+['show',ref+':runtime/switch/source/t3187_ledger.h']);(B/'t3187_ledger.h').write_bytes(data)
cmd=['g++','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(B),'-I'+str(W/'scripts/t2004'),'-I'+str(W/'runtime/switch/source'),'-I'+str(W/'renderer/base133/layers/01'),str(W/'scripts/t3306/bank.cpp'),'-o',str(B/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'bank-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'bank')],capture_output=True,text=True,timeout=30);(O/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
s=(W/'renderer/base133/layers/01/backend.cpp').read_text();assert s.count('LiftFrameLock lock{Vulkan::Scheduler::submit_mutex}')==2;assert 'LiftFrameLock serial(presentation_mutex)' in s;assert 'LiftFrameWaitScope wait(LF_GPU);c.gpu->WaitGpuIdle();' in s;assert 'LiftFrameWaitScope wait(LF_TICKET,ticket);return g.WaitSubmitTicket(ticket);' in s
(O/'bank.json').write_text(json.dumps(dict(status='PASS',command=cmd,ledger_commit=ref,ledger_sha256=hashlib.sha256(data).hexdigest(),scope='Actual t2004 queue + LiftFrameLock/WaitScope + existing ledger; native contended threads, main pthread CPU clock; fake CP, no Horizon/GPU execution',result=p.stdout),indent=2));print(p.stdout)
