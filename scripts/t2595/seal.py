"""Seal gates and exact final identity for T2598; never opens FTP."""
from pathlib import Path
import hashlib,json,shutil,subprocess,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2595';F=O/'final';M=W/'metadata/tasks/T2600';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
v=read(F/'verification.json');tests=read(O/'tests/result.json');isa=read(O/'isa/receipt.json');coherence=read(O/'coherence.json');objects=read(O/'objects.json')
assert all(x['returncode']==0 for x in tests['commands'])
assert {'runtime-qemu','backend-qemu'}<={x['name'] for x in tests['commands']}
assert isa['status']=='PASS_INCREMENTAL_ISA_ONLY' and coherence['status']=='PASS_CHANGED_INPUT_COHERENCE'
commit=objects['source_commit'];backend=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',commit+':renderer/base133/layers/01/backend.cpp'])
tested_backend=W/'renderer/base133/layers/01/backend.cpp'
assert sha(tested_backend)==tests['backend_sha256']
assert tested_backend.read_bytes().replace(b'\r\n',b'\n')==backend
assert isa['candidate']==v['artifacts']['switch']
for n,h in v['artifacts']['switch'].items():assert sha(F/n)==h
q=dict(task='T2600',status='PASS_QEMU_ARM64_CONTROLLED_CP',candidate=v['artifacts']['switch'],source_commit=commit,test_receipt_sha256=sha(O/'tests/result.json'),bank_sha256=sha(O/'tests/backend-bank.cpp'),tests=[x for x in tests['commands'] if x['name'] in ['runtime-qemu','backend-qemu']],limits=['QEMU executes controlled CP/runtime banks using candidate sources and telemetry path; not final Horizon ELF or Vulkan rendering','No physical acceptance or performance claim'])
(F/'qemu.json').write_text(json.dumps(q,indent=2)+'\n')
nro=F/'F4-22-flip-ME1.nro';elf=F/'switch-nx2.elf'
package=dict(task='T2600',status='READY_FOR_UNIQUE_REVIEW',source_commit=commit,base_commit='a338290a58a2d7c0fb1e9399648fefc4adedd232',candidate=dict(path=str(nro),sha256=sha(nro),bytes=nro.stat().st_size),elf=dict(path=str(elf),sha256=sha(elf),bytes=elf.stat().st_size),gates=dict(check_nro='PASS_STRUCTURAL',isa='PASS_INCREMENTAL_ISA_ONLY',qemu=q['status'],coherence=coherence['status'],review='PENDING_EXTERNAL_UNIQUE_REVIEW'),telemetry=dict(sink='CP -> existing T633 SPSC -> t8-telemetry.log',tag='T2600 flip',frame='One successful wait/GPU-idle/output phase of a VideoOut flip, identified by port generation and sequence; final callback may still fail if subsequent housekeeping throws',labels_deferred='Count of per-slot label obligations admitted for this flip: 1 indexed, 0 blank. Repeated index may remain held by a later outstanding flip. Not count of physical clear stores.',wait_samples='One combined backend wait interval per flip',wait_max_ns='Nanoseconds across wait_pending, WaitGpuIdle and output_buffer/present. Maximum of the single combined sample. Excludes API FIFO residence and producer time.',batch_frames=120,loss='dropped_frames cumulative failed-enqueue frame count; recorder may independently lose batches; last 0..119 frames remain buffered. Missing records invalidate their intervals.',scope='VideoOut only; EOP/RELEASE_MEM and Liverpool unchanged'),receipts={str(p.relative_to(R)):sha(p) for p in [F/'identity.json',F/'verification.json',F/'qemu.json',O/'coherence.json',O/'objects.json',O/'tests/result.json',O/'isa/receipt.json']},inherited='Owners selected objects retained by hash, without global source-to-object reaccreditation',ftp_opened=False,space_free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'package.json').write_text(json.dumps(package,indent=2)+'\n')
for p in [O/'package.json',O/'coherence.json',O/'objects.json',O/'tests/result.json',O/'isa/receipt.json',F/'qemu.json',F/'verification.json']:
 shutil.copyfile(p,M/('tests.json' if p==O/'tests/result.json' else 'isa.json' if p==O/'isa/receipt.json' else p.name))
print(json.dumps(dict(candidate=package['candidate'],elf=package['elf'],status=package['status'])),flush=True)
