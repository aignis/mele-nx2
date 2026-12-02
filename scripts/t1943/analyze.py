"""Streaming analysis of the completed run; no device access or inference of guest state."""
from pathlib import Path
from collections import Counter,deque
import re,json,hashlib
O=Path('V:/masseffect/me1-sw2/out/t1943-thor-console-load');kern=Counter();warnings=Counter();tail=deque(maxlen=10);handles={};reads=[]
with (O/'device/startup.log').open(encoding='utf-8',errors='replace') as f:
 for line in f:
  line=line.rstrip();tail.append(line)
  if line.startswith('T1943_FILE api=sceKernelOpen '):
   path=line.split(' path=',1)[1].split(' ret=',1)[0];ret=int(line.rsplit('ret=',1)[1],16)
   if 0x145800<=ret<0x145840:handles[ret]=path
  if line.startswith('T1943_HLE sceKernel'):
   kern[line.split()[1]]+=1
   if 'sceKernelRead ' in line or 'sceKernelClose ' in line:
    fd=int(line.rsplit('a5=',1)[1],16)
    if fd in handles:
     ret=int(line.split('ret=',1)[1].split()[0],16)
     if 'sceKernelRead ' in line:reads.append(dict(path=handles[fd],returned_bytes=ret,requested_bytes=int(line.split('a3=',1)[1].split()[0],16)))
     else:del handles[fd]
  if any(k in line for k in ['UNIMPL','HOST_FIOS_OPEN_MISS','FATAL','FAIL']):warnings[line[:250]]+=1
p=json.loads((O/'startup-proof.json').read_text());inv=json.loads((O/'save-inventory.json').read_text())
for name in ['John00_01.ps4sav','John00_AutoSave.ps4sav']:
 expected=next(x['bytes'] for x in inv['files'] if x['relative'].endswith('/'+name))
 observed=[x for x in reads if x['path']=='/savedata0/'+name];assert observed and all(x['returned_bytes']==expected for x in observed),(name,observed)
result=dict(task='T1943',status='SAVE_BYTES_READ_BUT_RESTORED_STATE_NOT_OBSERVED',private_save_reads=reads,kernel_call_counts=dict(kern),warning_counts=dict(warnings),tail=list(tail),normandy_package_requests=[x for x in p['file_lines'] if 'BIOA_NOR' in x],fatal_lines=p['fatal_lines'],stop_reason=p['stop_reason'],diagnosis='Both saved payloads were fully read and Normandy packages requested successfully. The bounded run ended without a positive loaded-map/world-state witness. No filesystem/content failure established; timing-counter traffic does not prove a hang.',instrumentation=dict(startup_log_bytes=(O/'device/startup.log').stat().st_size,scope='HLE event logging, not statistical sampling',performance_claim=False),claims=dict(restored_state=False,Normandy=False),next_step_requires='Observed loaded-map/world-state criterion before any sampling; no alternative route attempted')
(O/'restore-assessment.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(reads),'private save reads',len(result['normandy_package_requests']),'Normandy package requests')
