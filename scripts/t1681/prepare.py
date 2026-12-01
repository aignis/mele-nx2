import json,hashlib,subprocess,re,struct,difflib
from pathlib import Path
repo=Path('V:/masseffect/wt-e1-native-compose');root=Path('V:/masseffect/me1-sw2');out=root/'out/128c-crash-ab';out.mkdir(exist_ok=True)
def blob(c,p):return subprocess.check_output(['git','-C',str(repo),'show',c+':'+p]).decode().replace('\r\n','\n')
def sha(b):return hashlib.sha256(b).hexdigest()
idx=json.loads((root/'out/128c-loader1-crash/index.json').read_text());anal=[]

# Verify every retrieved file against the index, then summarize bounded evidence.
receipt=json.loads((root/'out/128c-loader1-crash/receipt.json').read_text())
for run in receipt['runs_retrieved']:
 d=root/'out/128c-loader1-crash/runs'/run
 ir=idx['runs'][run]
 if ir:
  for f in ir['files']:
   data=(d/f['name']).read_bytes();assert len(data)==f['bytes'] and sha(data)==f['sha256']
 term=(d/'terminal.log').read_text();lines=term.splitlines();last=lines[-1];kv=dict(re.findall(r'(\w+)=([^ ]+)',last.split(' payload=')[0]))
 emergency=(d/'emergency.log').read_text();fatal=(d/'t8-fatal.log').read_text();meta=struct.unpack('<20Q',(d/'guest-functions.partial').read_bytes()[-160:])
 anal.append({'run':run,'last_terminal':kv,'terminal_events':dict((e,len(re.findall('event='+e+r'\b',term))) for e in set(re.findall(r'event=(\w+)',term))),'t351_success': 'success=1 step=complete VkResult=0' in fatal,'first_fatal_logged':'profiler.first_fatal' in emergency,'bind_trace':re.findall(r'path=seq=.*',emergency),'profile':dict(zip(['owner','actual_start_ns','end_ns','ticks','state','reason'],[meta[6],meta[10],meta[11],meta[12],meta[16],meta[17]])),'tail_after_profile_ns':int(kv['ns'])-meta[11]})
(out/'analysis.json').write_text(json.dumps({'runs':anal,'conclusion':'Logs do not identify crash cause. T351 success is persisted; profile stops START with zero owner/ticks; later heartbeat proves continued process activity. No cause attributed to informational routing or bind.','control_nro':'06ae08c48663b9f838ce5d4237e947a9a15e32a0cf3ed6d97a1f71e94c8bea8f','crash_nro':'237810538f69d2ce054e09d039e3569d8e1e3e4cdcd73f8397df358e5a538425'},indent=2))
variants={'A':{},'B':{}};bases={}
def add(v,p,b,s):
 assert b!=s;variants[v][p]=s;bases[(v,p)]=b
# A: exact effective session baseline, retain failure APIs and profiler hooks.
p='runtime/switch/source/lift_session.c';b=(root/'out/profile-lifecycle-fix/recovered/lift_session.c').read_text();s=b.replace('int lift_session_fatal_write(const char *data,unsigned long size){pf_switch_failure();','int lift_session_record_write(const char *data,unsigned long size);\nint lift_session_fatal_write(const char *data,unsigned long size){pf_switch_failure();return lift_session_record_write(data,size);}\nint lift_session_record_write(const char *data,unsigned long size){');add('A',p,b,s)
p='renderer/switch_videocore/diagnostics/t351_host_import.h';s=blob('1e20cfd0',p);b=s.replace('if(n>0) { auto sink=success?lift_session_record_write:lift_session_fatal_write; sink(line,(unsigned long)(n<(int)sizeof line?n:(int)sizeof line-1)); }','if(n>0) lift_session_fatal_write(line,(unsigned long)(n<(int)sizeof line?n:(int)sizeof line-1));');assert s!=b
# Declare only the new C API explicitly; leave original producer header intact.
s=s.replace('namespace T351 {','extern "C" int lift_session_record_write(const char *,unsigned long);\nnamespace T351 {');add('A',p,b,s)
# B: control switch_capture plus getters/publication only; no bind/mark/failure changes.
p='runtime/switch/profiler/switch_capture.c';b=(root/'out/128b-driver-profile/switch_capture.c').read_text();s=b.replace('static unsigned mark_id;','''static unsigned mark_id;
static atomic_uint visible_reason;
const char *pf_switch_reason(void){unsigned r=atomic_load(&visible_reason);if(!r)r=atomic_load(&reason);switch(r){case PC_FATAL:return "FATAL";case PC_START:return "START";case PC_STOP:return "STOP";case PC_IO:return "IO";case PC_LIMIT:return "LIMIT";default:return "NONE";}}
const char *pf_switch_mark_result(void){switch(atomic_load(&mark_state)){case 1:case 2:return "PENDING";case 3:return "ACCEPT";case 4:return "REJECT";default:return atomic_load(&rejected)?"REJECT":"WAIT";}}
''').replace('atomic_store(&visible,capture.meta.state);','atomic_store(&visible_reason,capture.meta.reason);atomic_store(&visible,capture.meta.state);').replace('lift_pf_close(ok&&capture.meta.state==PC_COMPLETE);','atomic_store(&visible_reason,capture.meta.reason);atomic_store(&visible,capture.meta.state);\n lift_pf_close(ok&&capture.meta.state==PC_COMPLETE);').replace('capture.meta.state=PC_FAILED;atomic_store(&visible,PC_FAILED);','capture.meta.state=PC_FAILED;atomic_store(&visible_reason,PC_IO);atomic_store(&visible,PC_FAILED);');add('B',p,b,s)
p='runtime/switch/source/lift_overlay.c';b=(root/'out/128-normandy-profile-runtime/source/lift_overlay.c').read_text();s=b.replace('extern const char *pf_switch_status(void) __attribute__((weak));','extern const char *pf_switch_status(void) __attribute__((weak));\nextern const char *pf_switch_reason(void) __attribute__((weak));\nextern const char *pf_switch_mark_result(void) __attribute__((weak));').replace('if(!mode && !open) { *dst=0; return; }','if(!mode && !open) { snprintf(dst,n,"PF %s %s mark=%s",pf_switch_status?pf_switch_status():"OFF",pf_switch_reason?pf_switch_reason():"NONE",pf_switch_mark_result?pf_switch_mark_result():"WAIT"); return; }').replace('}\nvoid lift_overlay_sample_system(void)', ''' {size_t used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\\nPF %s %s mark=%s",pf_switch_status?pf_switch_status():"OFF",pf_switch_reason?pf_switch_reason():"NONE",pf_switch_mark_result?pf_switch_mark_result():"WAIT");}
}
void lift_overlay_sample_system(void)''');add('B',p,b,s)
manifest={}
for v,files in variants.items():
 patch='';manifest[v]={}
 for p,s in files.items():
  b=bases[v,p];dst=out/v/p;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(s.encode());base=out/v/'baseline'/p;base.parent.mkdir(parents=True,exist_ok=True);base.write_bytes(b.encode());patch+=''.join(difflib.unified_diff(b.splitlines(True),s.splitlines(True),'a/'+p,'b/'+p));manifest[v][p]={'baseline_sha256':sha(b.encode()),'source_sha256':sha(s.encode())}
 (out/(v+'.patch')).write_text(patch)
(out/'variants.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({'runs':[(r['run'],r['profile'],r['tail_after_profile_ns']) for r in anal],'variants':{v:list(f) for v,f in variants.items()}},indent=2))
