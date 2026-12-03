"""Clean AF variant link; F3 runtime and renderer frozen by hash."""
from pathlib import Path
import subprocess,json,shlex,hashlib,shutil,os,sys
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2330-af';B=Path('/tmp/me1-build/t2330-link');F=R.parent/'build/t2330-af';T='F3-AF-ME1'
for p in [B,F]:p.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,r):(O/n).write_text(json.dumps(r,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(c,cwd=B,stdout=f,stderr=subprocess.STDOUT,check=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
base=R/'out/t2309-f3';manifest=read(O/'delivery-manifest.json');read(O/'reception.json')
m=read(base/'link-command.json');frozen=read(base/'link-index.json')['inputs']
for p,h in frozen.items():assert sha(p)==h,p
support=manifest['targets']['switch']['support'][0]
soft=read(base/'dispatch.json');rec=read(soft['receipt']);assert rec['sources'][0]['sha256_before']==support['source_sha256'] and '-mtp=soft' in rec['command'] and sha(soft['path'])==soft['sha256']
dump('dispatch-binding.json',dict(received=support,selected=soft,reason='Exact generated C hash matches F3; reuse accredited Switch soft TLS object'))
support=soft;cmd=[];replaced=[]
for t in m['command']:
 if t.startswith('@'):cmd.append('@'+str(O/'corpus.rsp'))
 elif t==str(base/'dispatch_gen.o'):cmd.append(support['path']);replaced.append(dict(previous=t,selected=support['path'],sha256=support['sha256']))
 else:cmd.append(t)
assert len(replaced)==1
new=set();objs=dict(source_commit=read(base/'objects.json')['source_commit'])
renderer=read(base/'verification.json')['renderer']
raw=F/(T+'.elf');assert not raw.exists() or '--resume' in sys.argv,'Refuse overwrite'
cmd[cmd.index('-o')+1]=str(raw);cmd=[('-Wl,-Map,'+str(F/(T+'.map'))) if t.startswith('-Wl,-Map,') else t for t in cmd]
inputs=[t for t in cmd if t.endswith(('.o','.a'))];rsp=[]
for t in cmd:
 if t.startswith('@'):rsp.append(t[1:]);inputs+=shlex.split(Path(t[1:]).read_text())
before={p:sha(p) for p in inputs}
dump('link-command.json',dict(command=cmd,cwd=str(B),env=m['env'],source_commit=objs['source_commit'],replacements=replaced,added=sorted(new)))
dump('link-index.json',dict(inputs=before,response_files={p:sha(p) for p in rsp},provenance='Fresh F3 corpus/runtime receipts; inherited support retained by hash'))
os.environ.update(m['env']);run(cmd,'run-link.log');assert all(sha(p)==h for p,h in before.items())
elf=F/(T+'-nx2.elf');nro=F/(T+'.nro')
run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(raw),str(elf)],'patch-libgcc.log')
run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(nro),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log')
run(['python3',str(W/'scripts/check_nro.py'),str(nro),str(elf)],'check_nro.log')
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(elf)],text=True)
symbols={s.split()[-1]:s.split()[-2] for s in nm.splitlines() if len(s.split())>=2}
assert symbols.get('_recomp_guest_context_v2') in ['T','t']
assert '_recomp_guest_context_v1' not in symbols
assert not any(n.startswith(('__wrap_threadCreate','__wrap_threadClose','t2217_trace_','lift_rt_emit','lift_rt_active')) for n in symbols)
dump('linked-symbols.json',dict(context_v2=symbols['_recomp_guest_context_v2'],diagnostic_symbols=False))
run(['python3',str(R/'out/t1967/tools/verify_elf.py'),str(elf),'--json',str(O/'global-call-gate.json')],'global-call-gate.log')
gate=read(O/'global-call-gate.json');assert gate['pass_zero_calls'] and gate['pf_bridge_calls']==0 and gate['corpus_calls']==0
dump('qemu.json',dict(status='PASS_REUSED_E1',directed=read(O/'qemu64.json'),AF=read(O/'af-bank.json'),tests_repeated=False))
artifacts={}
for p in [raw,elf,nro,F/(T+'.map')]:shutil.copy2(p,O/p.name);artifacts[p.name]=dict(bytes=p.stat().st_size,sha256=sha(p))
config=read(R/'out/t2181-f2/configuration.json');assert Path(config['asset']).read_bytes()==b'0\n';shutil.copy2(config['asset'],O/Path(config['asset']).name)
proof=read(O/'result.json')
r=dict(task='T2330',status='CANDIDATE_PENDING_REVIEW_ISA',source_commit='062e7c2a',runtime_source_commit=objs['source_commit'],link='PASS',check_nro='PASS_STRUCTURAL',qemu='PASS_E1_REUSED_DIRECTED',global_gate=gate,renderer=renderer,artifacts=artifacts,configuration=config,ISA='PENDING',review='PENDING',runtime_OFF=True,diagnostic_symbols=False,corpus_objects=466,dispatch=1,Thor=proof,optimization_accepted=False,control='F3 cec8b768e253bff5da1c700c7c459846407f3fab3e630f5ad12def0022234296 unchanged',limits=manifest['limits'],whole_harness_QEMU='NOT_RUN; directed banks only')
dump('verification.json',r);M=W/'metadata/tasks/T2330';M.mkdir(parents=True,exist_ok=True)
for n in ['dispatch-binding.json','reception.json','verification.json','link-command.json','link-index.json','linked-symbols.json','qemu.json','global-call-gate.json']:shutil.copy2(O/n,M/n)
print('CANDIDATE_READY',json.dumps(artifacts[T+'.nro']),flush=True)
