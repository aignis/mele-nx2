"""Static proof of T2385 native selection and real mutex ordering versus F3-AF; no execution."""
from pathlib import Path
import subprocess,json,re,hashlib,datetime
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2393';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
refs={'candidate':R/'out/t2385-f4-thor/thor.elf','F3_AF':R/'out/t2328-af-variant/lift-host-thor-af-t2328'}
functions=['main','lift_arena_init_state','me1_threads_init','me1_threads_activate_main','me1_thread_create','me1_thread_launch','native_pthread_entry','hle_dispatch_body','___pthread_mutex_lock','__pthread_mutex_unlock_usercnt','__aarch64_cas4_acq','__aarch64_swp4_rel','pf_bridge','me1_native_threads_enabled','me1_wait_concurrent']
proof={}
for label,exe in refs.items():
 nm=subprocess.check_output(['aarch64-linux-gnu-nm',str(exe)],text=True)
 symbols={a[2]:(a[0],a[1]) for line in nm.splitlines() if len(a:=line.split())==3}
 rows={}
 for name in functions:
  assert name in symbols,name
  text=subprocess.check_output(['aarch64-linux-gnu-objdump','-d','--disassemble='+name,str(exe)],text=True)
  asm=[line for line in text.splitlines() if re.match(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s',line)]
  assert asm,name
  (O/(label+'-'+name+'.txt')).write_text(text)
  edges=sorted(set(re.findall(r'\b(?:bl|b)\s+[0-9a-f]+ <([^>]+)>',text)))
  rows[name]=dict(address=symbols[name][0],binding=symbols[name][1],disassembly_sha256=hashlib.sha256(text.encode()).hexdigest(),edges=edges,ordering=[x.strip() for x in asm if re.search(r'\b(ldar|stlr|ldaxr|stlxr|casal|casa|swpl)\b',x)],asm=asm)
 for src,target in [('main','lift_arena_init_state'),('lift_arena_init_state','me1_threads_init'),('hle_dispatch_body','me1_thread_create'),('hle_dispatch_body','me1_thread_launch'),('me1_thread_launch','__pthread_create'),('native_pthread_entry','call_guest_thread'),('me1_threads_init','getenv')]:
  assert target in rows[src]['edges'],(label,src,target)
 assert any('___pthread_mutex_lock' in x for x in rows['me1_thread_create']['edges'])
 assert any('___pthread_mutex_unlock' in x for x in rows['me1_thread_create']['edges'])
 assert '__aarch64_swp4_rel' in rows['__pthread_mutex_unlock_usercnt']['edges']
 assert '__aarch64_cas4_acq' in rows['___pthread_mutex_lock']['edges']
 assert rows['__aarch64_cas4_acq']['ordering'] and rows['__aarch64_swp4_rel']['ordering']
 assert any('stlr' in x for x in rows['me1_thread_create']['ordering'])
 # pf_bridge OFF advances LR past metadata, and does not implement any thread entry point.
 assert len(rows['pf_bridge']['asm'])==2 and 'add' in rows['pf_bridge']['asm'][0] and 'ret' in rows['pf_bridge']['asm'][1]
 proof[label]=dict(elf_sha256=sha(exe),functions=rows)
# Validate the actual launch contract of the retained control, never run it.
launch=R/'out/t2328-af-variant/run.sh';assert 'ME1_NATIVE_THREADS=1' in launch.read_text()
audit=read(W/'metadata/tasks/T2389/audit.json')
sync=next(x for x in audit['rows'] if Path(x['path']).name=='lift_sync.o')['receipts'][0]
flags=sync['command'];assert '-DME1_SERVICE_TEST' in flags
source_proof=[]
for z in sync['sources']+sync['headers']:
 b=subprocess.check_output(['git','--git-dir',str(R/'.git'),'show',z['commit']+':'+z['git_path']])
 assert hashlib.sha256(b).hexdigest()==z['sha256_after'];assert b'ME1_SERVICE_TEST' not in b
 source_proof.append(dict(commit=z['commit'],path=z['git_path'],sha256=z['sha256_after']))
selector_sources=[]
for row in audit['rows']:
 if Path(row['path']).name not in ('lift_threads.o','native_off_S.o'):continue
 for z in row['receipts'][0]['sources']:
  b=subprocess.check_output(['git','--git-dir',str(R/'.git'),'show',z['commit']+':'+z['git_path']]);assert hashlib.sha256(b).hexdigest()==z['sha256_after']
  if Path(row['path']).name=='lift_threads.o':
   text=b.decode();assert 'native_enabled=native && native[0]' in text and 'pthread_create(&t->os_thread' in text
  selector_sources.append(dict(object=row['path'],commit=z['commit'],path=z['git_path'],sha256=z['sha256_after']))
result=dict(selector_sources=selector_sources,task='T2393',status='PASS_STATIC_NATIVE_PATH_AND_REAL_SYNC',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),backend='GNU/Linux pthread when ME1_NATIVE_THREADS=1 exactly; cooperative without that setting',launch_contract=dict(control_path=str(launch),sha256=sha(launch),required_environment={'ME1_NATIVE_THREADS':'1'}),candidate_changed=False,correction_required=False,native_off='pf_bridge and lift_fixed720_stub only: profiler OFF, unrelated to thread activation',ME1_SERVICE_TEST='No occurrence in any recorded lift_sync source/header; does not replace pthread locks. lift_sync.o is a clock/helper provider; mutexes are inline at consuming objects.',sync_source_proof=source_proof,proof=proof,limits=['Static executable path and inherited AF identity; no candidate game run','27 TID/render slot15 observation is compatible, not reproduced here','T2389 twelve provenance gaps remain unchanged; this task resolves activation/ordering inference only'])
for entry in proof.values():
 for row in entry['functions'].values():row.pop('asm')
(O/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
