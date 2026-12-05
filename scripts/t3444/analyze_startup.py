"""Analyze T3454 preserved outputs; process rc=0 is not a startup PASS."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3454'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
r=load(O/'receipt.json');selected={x['path']:x['sha256'] for x in r['selected_inputs']};obj=R/'out/t2309-f3/lift_2c0.o';recpath=obj.with_name(obj.name+'.receipt.json');rec=load(recpath)
assert sha(obj)==selected[str(obj)]==rec['object']['sha256'];assert '-DLIFT_T73_SIX_CORE' in rec['command']
for src in rec['sources']+rec['headers']:
 assert sha(src['local_path'])==src['sha256_before']==src['sha256_after']==src['git_blob_sha256']
 blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',src['commit']+':'+src['git_path']]);assert hashlib.sha256(blob).hexdigest()==src['git_blob_sha256']
for run in r['runs']:
 d=O/run['label'];q=(d/'qemu.log').read_text();assert sha(d/'qemu.log')==run['log_sha256'];assert 'main thread 0x100: entry 0x8000000' in q and 'svcExitProcess' in q
 files=list((d/'sdmc').rglob('emergency.log'));assert len(files)==1;f=files[0];em=f.read_text();fatal=(f.parent/'t8-fatal.log').read_text();tele=(f.parent/'t8-telemetry.log').read_text();session=(f.parent/'session.partial').read_text()
 assert 'operation=main.session.ready result=1' in em and 'phase=abort operation=abort' in fatal and 'RUN_END' not in session
 m=re.search(r'input_valid=1 input_updates=1 input_process=([0-9a-f]+) input_chosen=([0-9a-f]+).*?input_rc=([^\s]+)',tele);assert m and m.groups()==('f','0','0,0,0,fffffffe,0')
 caller=re.search(r'caller_pc=elf\+(0x[0-9a-f]+)',em).group(1);elf=R/('out/t3439/switch-nx2.elf' if run['label']=='candidate' else 'out/t2643/switch-nx2.elf');expected=load(R/'out/t3443/receipt.json')['elf_sha256'] if run['label']=='candidate' else load(R/'out/t2643/receipt.json')['artifacts']['switch-nx2.elf']['sha256'];assert sha(elf)==expected
 symbol=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-addr2line','-e',str(elf),'-f','-C',caller],text=True);assert 'lift_2c0_bind_role' in symbol
 dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--start-address='+hex(int(caller,16)-16),'--stop-address='+hex(int(caller,16)+8),str(elf)],text=True);assert '<__wrap_abort>' in dis;(d/'abort-caller.txt').write_text(symbol+'\n'+dis)
 build=re.search(r'RUN_BEGIN build=([0-9a-f]{32}) run=([0-9a-f]{32})',session).group(1)
 with Path(run['command'][-1]).open('rb') as nr:header=nr.read(96)
 assert build==header[64:80].hex()
 run.update(phase='MAIN_SESSION_READY_INPUT_AFFINITY_UNAVAILABLE',startup_pass=False,build=build,affinity=dict(process_mask='0xf',chosen=0,set_rc='0xfffffffe',meaning='LIFT_2C0_PROFILE_UNAVAILABLE; T73 requires six available cores, retained bank supplies four'),abort_caller=caller,abort_symbol=symbol,elf_used_only_for_symbolization=dict(path=str(elf),sha256=expected),files={str(x.relative_to(d)):dict(bytes=x.stat().st_size,sha256=sha(x)) for x in d.rglob('*') if x.is_file()},renderer_reached=False,run_end=False)
r.update(status='EXACT_NRO_STARTUP_OBSERVED_SHARED_BANK_LIMIT_NOT_PASS',comparison='Candidate and F4-V1+T2592 control abort at same selected lift_2c0 input affinity binding before guest arena/renderer. ExitProcess and loader rc=0 do not establish successful application startup.',affinity_object=dict(path=str(obj),sha256=sha(obj),receipt=str(recpath),receipt_sha256=sha(recpath),source_commit=rec['sources'][0]['commit'],command=rec['command']),pending=['No renderer/Blackbox initialization or guest execution reached in this bank; startup beyond T73 affinity unavailable.','No claim of candidate success under QEMU. Further startup coverage requires an already validated compatible service/core-mask bank; no service spoofing or downgrade performed.','Vulkan under QEMU is not a required gate; native Vulkan/directed/ISA evidence remains separate.'])
(O/'analysis.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status']);print('candidate/control: selected T73 input affinity unavailable; NRO loaded, main/session reached, no renderer, no RUN_END')
