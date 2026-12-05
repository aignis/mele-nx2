"""Summarize preserved native Vulkan pair and prior directed/ISA evidence."""
from pathlib import Path
import hashlib,json,re,subprocess,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3444';N=R/'out/t3439/T3439-N3.3-BLACKBOX-ME1.nro'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
expected='8f68c2ed136abfc12a1d8c141966278418688b93d48794348d3caf6e1768e712';assert sha(N)==expected
reports=[]
for mode in ['control','variant']:
 d=O/mode;run=load(d/'run.json');assert run['rc']==0 and not run['timeout'];assert sha(run['command'][0])==run['binary_sha256'];assert sha(run['command'][1])==run['capture_sha256']
 text=(d/'replay.stderr').read_text();assert all(x in text for x in ['T8B_NATIVE PNG=present-0.png','T8B_DRAIN CPU_CP_IDLE GPU_DEVICE_IDLE','T8B_BINK_DONE frames=1'])
 out=d/'outputs';out.mkdir(exist_ok=True)
 if mode=='variant':
  for p in Path(run['cwd']).iterdir():
   if p.is_file() and p.name.startswith(('present-','candidate')):shutil.copyfile(p,out/p.name)
 assert (out/'present-0.png').exists() and (out/'present-0.rgba').exists()
 stdout=(d/'replay.stdout').read_text();device=[x.split('CollectDeviceParameters: ',1)[1] for x in stdout.splitlines() if 'CollectDeviceParameters: GPU_' in x]
 headers=load(d/'headers.json');assert headers['guard']==(mode=='variant')
 objects=load(d/'objects.json')['objects'];assert len(objects)==64
 consumed=[]
 for obj in objects:
  assert sha(obj['path'])==obj['sha256'] and sha(obj['receipt'])==obj['receipt_sha256']
  rec=load(obj['receipt']);assert all(x['sha256_before']==x['sha256_after']==x['git_blob_sha256'] for x in rec['sources']+rec['headers'])
  assert '-DT3367_BLACKBOX_GUARD='+str(int(mode=='variant')) in obj['command']
  for x in rec['headers']:
   if x['git_path'].endswith(('blackbox116.h','commands116.h')):consumed.append(dict(object=obj['name'],path=x['git_path'],commit=x['commit'],sha256=x['sha256_after']))
 assert consumed and all(x['commit']=='107e14a7d4ef601ca6347480cc0597949577a852' for x in consumed)
 provider=load(d/'provider.json');assert 'return 0;' in provider['source'];assert sha(d/'off_provider.o')==provider['object_sha256']
 dis=subprocess.check_output(['objdump','-d','--disassemble=lift_diag_enabled',run['command'][0]],text=True);(d/'off-provider.disassembly.txt').write_text(dis);assert mode=='control' or ('<lift_diag_enabled>:' in dis and 'xor' in dis and 'ret' in dis)
 link=load(d/'link.json');assert all(sha(x['path'])==x['sha256'] for x in link['inputs'])
 inherited={x['path']:x['sha256'] for x in link['inputs'] if not x['path'].startswith(str(d))}
 configuration=[x for x in text.splitlines() if x.startswith(('T5572 frozen','T292_BUDGET','T1285','1354_GUARD','115_CONFIG'))]
 reports.append(dict(inherited=inherited,configuration=configuration,mode=mode,run=run,device=device,headers=headers,header_consumers=consumed,provider=provider,outputs={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in out.iterdir()},issues=[x for x in text.splitlines() if 'T8B_ERROR' in x],limits=['Explicit noinline provider returns zero in linked x86-64 binary; destructor counter not emitted by replay exit, no runtime call-count claim.']))
a,b=reports;assert a['inherited']==b['inherited'];assert a['configuration']==b['configuration'];assert a['provider']['object_sha256']==b['provider']['object_sha256'];assert a['device']==b['device'];assert a['run']['command'][1:]==b['run']['command'][1:];assert a['run']['cwd']==b['run']['cwd'] and a['run']['environment_override']==b['run']['environment_override'];assert a['headers']['headers']==b['headers']['headers'];assert a['outputs']['present-0.rgba']['sha256']==b['outputs']['present-0.rgba']['sha256']
directed=load(O/'receipt.json');isa=load(R/'out/t3443/receipt.json');assert directed['nro_sha256']==isa['nro_sha256']==expected;assert len(directed['results'])==7 and all(x['returncode']==0 for x in directed['results'])
report=dict(status='NATIVE_VULKAN_PAIR_PASS_QEMU_PENDING',nro_sha256=expected,pair=reports,rgba_equal=True,prior_evidence={str(p.relative_to(R)):sha(p) for p in [O/'receipt.json',R/'out/t3443/receipt.json',R/'out/t3367/bank.json']},limits=['Native Linux x86-64 Vulkan on llvmpipe; not Vulkan under QEMU, not Horizon or R0 PASS.','Same real capture replay and presentation pixels; no gameplay or integral equivalence claim.','Five exact candidate headers reused; surrounding native backend is T3396/50623881 with its documented transformations and inherited objects. Native binaries are not the reviewed Switch NRO.','Real native Vulkan forwarding; fatal/error/timeout protocol only covered by prior seven directed cases with fake vkCmdFillBuffer.','QEMU AArch64 candidate startup and real Vulkan device path remain untested; no AArch64 Linux Vulkan runtime/compiler recipe accredited.','Historical unmapped EOP destinations, libunwind warnings and cache_write failure retained; no clean-cache or fidelity claim.'])
(O/'native-receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],'RGBA equal; 64 consumers per member; NRO unchanged')
