"""Seal corrected candidate and regression for the Investigator's focused check."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2608';F=O/'final';M=W/'metadata/tasks/T2608';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
objects=read(O/'objects.json');tests=read(O/'tests/result.json');v=read(F/'verification.json');isa=read(O/'isa/receipt.json');coherence=read(O/'coherence.json')
assert tests['status']=='PASS_REAL_WAIT_REG_MEM_REGRESSION'
assert all(x.get('reused_successful_execution') or x.get('returncode')==0 or x.get('expected_failure') for x in tests['commands'])
assert any(x['name']=='negative-7ef80ab7' and x['expected_failure'] for x in tests['commands'])
assert any(x['name']=='arm-wait-bank' and x['returncode']==0 for x in tests['commands'])
assert isa['status']=='PASS_INCREMENTAL_ISA_ONLY' and coherence['status']=='PASS_CHANGED_INPUT_COHERENCE'
assert isa['candidate']==v['artifacts']['switch']
for n,h in v['artifacts']['switch'].items():assert sha(F/n)==h
commit=objects['source_commit'];G=['git','--git-dir='+str(R/'.git')]
path='runtime/switch/source/lift_videoout.c';tested=W/path
assert sha(tested)==tests['videoout_sha256']
assert tested.read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output(G+['show',commit+':'+path])
path='renderer/base133/layers/09/liverpool.cpp'
assert subprocess.check_output(G+['show',commit+':'+path])==subprocess.check_output(G+['show','a338290a:'+path])
q=dict(task='T2608',status='PASS_QEMU_ARM64_REAL_WAIT_BANK',candidate=v['artifacts']['switch'],source_commit=commit,test_receipt_sha256=sha(O/'tests/result.json'),bank_sha256=sha(O/'tests/wait-bank.cpp'),binary_retention='Temporary executable no longer present when sealing; source bank, commands and successful result are preserved; binary hash unavailable',limits=tests['limits'])
(F/'qemu.json').write_text(json.dumps(q,indent=2)+'\n')
nro=F/'F4-22-flip-ME1.nro';elf=F/'switch-nx2.elf'
p=dict(task='T2608',status='READY_FOR_INVESTIGATOR_FOCUSED_CHECK',branch='entrega/2608-f4-22-flip',source_commit=commit,base='integration/me1@a338290a58a2d7c0fb1e9399648fefc4adedd232',candidate=dict(path=str(nro),sha256=sha(nro),bytes=nro.stat().st_size),elf=dict(path=str(elf),sha256=sha(elf),bytes=elf.stat().st_size),supersedes_do_not_upload='33ebcb1409fd106182ac661ac6f05af9d5121d2975050295299a4a569877f31e',change='GPU packets arm labels in command order; every completed presentation clears its labels regardless of later pending flips. Descriptor/cancellation/lifecycle preserved; EOP/RELEASE_MEM and Liverpool unchanged.',proof=dict(regression='Real runtime encoder + upstream PM4 WAIT structure/Test, with real runtime/bridge/backend FIFO and CP tickets. No manual flip completions or timeout bypass.',positive='asan-wait-bank.log and arm-wait-bank.log: queued same-index A/B and admission after A complete; 3 automatic flips/tickets and 2 wait predicates.',negative='negative-7ef80ab7.log: exact old runtime aborts on WAIT_REG_MEM label retained by future flip'),gates=dict(check_nro='PASS_STRUCTURAL',qemu=q['status'],isa=isa['status'],coherence=coherence['status'],focused_review='PENDING_INVESTIGADOR_RELEVO; no new general review requested'),receipts={str(x.relative_to(R)):sha(x) for x in [F/'identity.json',F/'verification.json',F/'check_nro.log',F/'qemu.json',O/'tests/result.json',O/'isa/receipt.json',O/'coherence.json',O/'objects.json']},telemetry='Existing T2600 counters unchanged: obligation count 0/1; one CP/GPU/output wait interval in ns; buffered tail <=119 frames and recorder losses remain limits.',inherited='Only lift_videoout.o recompiled; other three T2595/T2600 changed units retained by compile receipts and bytes, other owners inputs retained by hash without global source-object reaccreditation.',ftp_opened=False,space_free={d:shutil.disk_usage(d).free for d in ['/mnt/c','/mnt/v']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'package.json').write_text(json.dumps(p,indent=2)+'\n')
for x in [O/'package.json',F/'identity.json',F/'verification.json',F/'qemu.json',O/'coherence.json',O/'objects.json',O/'tests/result.json',O/'isa/receipt.json',O/'lift_videoout.o.receipt.json']:
 shutil.copyfile(x,M/('tests.json' if x==O/'tests/result.json' else 'isa.json' if x==O/'isa/receipt.json' else x.name))
print(json.dumps(dict(candidate=p['candidate'],elf=p['elf'],status=p['status'])),flush=True)
