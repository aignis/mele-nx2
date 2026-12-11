"""Clean diagnostic link; frozen F2 corpus and unchanged inputs retained by hash."""
from pathlib import Path
import subprocess,json,shlex,hashlib,shutil,os
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2301-registry-diagnostic';B=Path('/tmp/me1-build/t2301-link');F=R.parent/'build/t2301-registry-diagnostic';T='F2-hilos-registro-ME1'
for p in [B,F]:p.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,r):(O/n).write_text(json.dumps(r,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(c,cwd=B,stdout=f,stderr=subprocess.STDOUT,check=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
objs=read(O/'objects.json');assert objs['complete'];selected={x['member']:x for x in objs['objects']}
assert set(selected)=={'lift_sync.o','lift_trace_capture.o','lift_overlay.o'}
baseindex=read(W/'metadata/tasks/T2248/link-index.json');frozen=dict(inputs=dict(switch=[dict(path=p,sha256=h) for p,h in baseindex['inputs'].items()]))
for x in frozen['inputs']['switch']:assert sha(x['path'])==x['sha256'],x['path']
for x in selected.values():
 assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256']
 rec=read(x['receipt']);assert rec['compile_returncode']==0 and '-DLIFT_RUNTIME_TRACE=1' in rec['command']
 assert all(y['git_blob_sha256']==y['sha256_before']==y['sha256_after'] for y in rec['sources']+rec['headers'])
renderer=read(W/'metadata/tasks/T2234/receipt.json')['archive'];assert sha(R/renderer['path'])==renderer['sha256']
m=read(R/'out/t2248-diagnostic/link-command.json');cmd=[];replaced=[];seen=set()
for t in m['command']:
 n=Path(t).name
 if n in selected:
  x=selected[n];cmd.append(x['path']);seen.add(n);replaced.append(dict(previous=t,selected=x['path'],sha256=x['sha256']))
 elif t==str(R/'out/t2181-f2/libvideocore-f2.a'):
  cmd.append(str(R/renderer['path']));replaced.append(dict(previous=t,selected=str(R/renderer['path']),sha256=renderer['sha256']))
 else:cmd.append(t)
new=set(selected)-seen
assert not new and len(replaced)==3,new
at=next(i for i,t in enumerate(cmd) if t.startswith('-L'));cmd[at:at]=[selected[n]['path'] for n in sorted(new)]

raw=F/(T+'.elf');assert not raw.exists(),'Refuse overwrite'
cmd[cmd.index('-o')+1]=str(raw);cmd=[('-Wl,-Map,'+str(F/(T+'.map'))) if t.startswith('-Wl,-Map,') else t for t in cmd]
inputs=[t for t in cmd if t.endswith(('.o','.a'))];rsp=[]
for t in cmd:
 if t.startswith('@'):rsp.append(t[1:]);inputs+=shlex.split(Path(t[1:]).read_text())
before={p:sha(p) for p in inputs}
dump('link-command.json',dict(command=cmd,cwd=str(B),env=m['env'],source_commit=objs['source_commit'],replacements=replaced,added=sorted(new)))
dump('link-index.json',dict(inputs=before,response_files={p:sha(p) for p in rsp},provenance='PARTIAL_DIAGNOSTIC; inherited corpus/support conserved by hash, not globally accredited'))
os.environ.update(m['env']);run(cmd,'run-link.log');assert all(sha(p)==h for p,h in before.items())
elf=F/(T+'-nx2.elf');nro=F/(T+'.nro')
run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(raw),str(elf)],'patch-libgcc.log')
run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(nro),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log')
run(['python3',str(W/'scripts/check_nro.py'),str(nro),str(elf)],'check_nro.log')
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(elf)],text=True)
symbols={s.split()[-1]:s.split()[-2] for s in nm.splitlines() if len(s.split())>=2}
required=['threadCreate','threadClose','__wrap_threadCreate','__wrap_threadClose','t2217_trace_arm','t2217_trace_stop','t2217_trace_status','t2217_trace_read','lift_trace_capture_init','lift_trace_capture_step','lift_trace_capture_action','lift_heap_dispatch']
for n in required:assert symbols.get(n) in ['T','t'],(n,symbols.get(n))
assert '__real_threadCreate' not in symbols and '__real_threadClose' not in symbols
dump('linked-symbols.json',{n:symbols[n] for n in required})
run(['python3',str(R/'out/t1967/tools/verify_elf.py'),str(elf),'--json',str(O/'global-call-gate.json')],'global-call-gate.log')
gate=read(O/'global-call-gate.json');assert gate['pass_zero_calls'] and gate['pf_bridge_calls']==0 and gate['corpus_calls']==0
q=read(R/'out/t2181-f2/qemu.json');results=[]
for i,row in enumerate(q['results']):
 qc=row['command'][:];target=O/('qemu-'+str(i)+'.bin');qc[-1]=str(target);run(qc,'qemu-'+str(i)+'.log');h=sha(target);assert h==row['sha256'];results.append(dict(command=qc,sha256=h,rc=0))
dump('qemu.json',dict(status='PASS',cases=64,results=results,scope='Directed table-dispatch bank, not Horizon capture; T2290 real60s same-path bank reused'))
artifacts={}
for p in [raw,elf,nro,F/(T+'.map')]:shutil.copy2(p,O/p.name);artifacts[p.name]=dict(bytes=p.stat().st_size,sha256=sha(p))
config=read(R/'out/t2181-f2/configuration.json');assert Path(config['asset']).read_bytes()==b'0\n';shutil.copy2(config['asset'],O/Path(config['asset']).name)
r=dict(task='T2301',status='CANDIDATE_PARTIAL_DIAGNOSTIC_PENDING_REVIEW_ISA',source_commit=objs['source_commit'],link='PASS',check_nro='PASS_STRUCTURAL',qemu='PASS64',selected_runtime_objects=len(selected),global_gate=gate,renderer=renderer,artifacts=artifacts,configuration=config,readiness=read(O/'readiness.json'),symbol_gate='PASS',ISA='PENDING_PARALLEL',review='PENDING_T2288_SINGLE_REVIEW',capture_accepted=False,optimization_accepted=False,known_provenance_gap='New runtime sources/headers/object compile receipts and reused renderer receipts accredited. Inherited corpus/support conserved by hash. Repository check_nro supports structural checks only; explicit provenance inventory separate.',activation_bank=read(O/'readiness.json')['activation_bank'],physical_instructions=['Install distinct F2-hilos-registro-ME1.nro and cfg0 alongside restorable exact F2. Default capture OFF.','Restore same Normandy/save/camera; stabilize then OFF60s. Hold ZL+ZR+Minus; Avanzado -> Captura runtime OFF [A] iniciar60s.','Wait automatic Stop/seal/drain and OFF guardado or visible error; measure OFF60s after closure. Repeat3 comparable runs; one capture per process.','Output reserved sdmc:/me1/runs/<build>/<run>/trace-abi2.bin and trace-abi2.json or .partial on error. Collect/archive completed runs only with tools/sw2_ftp.','Offline scripts/t2235/analyze.py trace-abi2.json --records-bin trace-abi2.bin --out analysis.json. Preserve losses, errors and unknown TIDs; transport COMPLETE is not complete CPU coverage.'])
dump('verification.json',r);M=W/'metadata/tasks/T2301';M.mkdir(parents=True,exist_ok=True)
for n in ['verification.json','readiness.json','objects.json','link-command.json','link-index.json','linked-symbols.json','qemu.json','global-call-gate.json']:shutil.copy2(O/n,M/n)
print('CANDIDATE_READY',json.dumps(artifacts[T+'.nro']),flush=True)
