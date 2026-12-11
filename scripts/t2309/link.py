"""Clean diagnostic link; frozen F2 corpus and unchanged inputs retained by hash."""
from pathlib import Path
import subprocess,json,shlex,hashlib,shutil,os,sys
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2309-f3';B=Path('/tmp/me1-build/t2309-link');F=R.parent/'build/t2309-f3';T='F3-paridad-ME1'
for p in [B,F]:p.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,r):(O/n).write_text(json.dumps(r,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(c,cwd=B,stdout=f,stderr=subprocess.STDOUT,check=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
objs=read(O/'objects.json');selected={x['member']:x for x in objs['objects']}
for x in selected.values():
 assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256']
 rec=read(x['receipt']);assert rec['compile_returncode']==0 and '-DLIFT_RUNTIME_TRACE=0' in rec['command']
 assert all(y['git_blob_sha256']==y['sha256_before']==y['sha256_after'] for y in rec['sources']+rec['headers'])
manifest=read(R/'out/t2273-jump-metadata/delivery-manifest.json')
for x in manifest['targets']['switch']['objects']+manifest['targets']['switch']['support']:assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256']
support=manifest['targets']['switch']['support'];assert len(support)==1
selected['dispatch_gen.o']=read(O/'dispatch.json')
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
abi_report=require([x['path'] for x in manifest['targets']['switch']['objects']+support]);require([selected['dispatch_gen.o']['path']]);runtime_abi={}
for x in objs['objects']:
 rec=read(x['receipt'])
 if any(y['git_path'].endswith(('guest_context.h','guest_context_abi.h')) for y in rec['headers']) or x['member'] in ['guest_context.o','guest_context_asm.o']:
  runtime_abi.update(require([x['path']]))
dump('cpu-abi.json',dict(corpus_dispatch=len(abi_report),runtime=runtime_abi,source_commit=objs['source_commit']))
frozen=read(W/'metadata/tasks/T2190/recipe.json')['inputs']['switch']
for x in frozen:assert sha(x['path'])==x['sha256'],x['path']
m=read(R/'out/t2181-f2/link-command.json');cmd=[];replaced=[];seen=set()
for t in m['command']:
 n=Path(t).name
 if n in selected:
  x=selected[n];cmd.append(x['path']);seen.add(n);replaced.append(dict(previous=t,selected=x['path'],sha256=x['sha256']))
 elif t.startswith('@'):cmd.append('@'+str(R/'out/t2297-f3-reception/switch-corpus.rsp'))
 else:cmd.append(t)
new=set(selected)-seen
at=next(i for i,t in enumerate(cmd) if t.startswith('-L'));cmd[at:at]=[selected[n]['path'] for n in sorted(new)]
renderer=dict(path='out/t2181-f2/libvideocore-f2.a',sha256=sha(R/'out/t2181-f2/libvideocore-f2.a'))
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
q=read(R/'out/t2305-f3-semantic/qemu64.json');results=[]
for i,row in enumerate(q['results']):
 qc=row['command'][:];assert sha(qc[0] if row['target']=='native' else qc[3])==row['binary_sha256'];target=O/('qemu-'+str(i)+'.bin');qc[-1]=str(target);run(qc,'qemu-'+str(i)+'.log');h=sha(target);assert h==row['output_sha256'];results.append(dict(command=qc,sha256=h,rc=0))
dump('qemu.json',dict(status='PASS',cases=64,results=results,scope='Fresh F3 directed table-dispatch excerpts, not whole-harness equivalence or graphics'))
artifacts={}
for p in [raw,elf,nro,F/(T+'.map')]:shutil.copy2(p,O/p.name);artifacts[p.name]=dict(bytes=p.stat().st_size,sha256=sha(p))
config=read(R/'out/t2181-f2/configuration.json');assert Path(config['asset']).read_bytes()==b'0\n';shutil.copy2(config['asset'],O/Path(config['asset']).name)
proof=read(R/'out/t2305-f3-semantic/result.json');assert proof['stable_seconds']>=60 and proof['binary']['sha256']==manifest['fresh_Thor_ELF']['sha256']
r=dict(task='T2309',status='CANDIDATE_PENDING_REVIEW_ISA',source_commit=objs['source_commit'],link='PASS',check_nro='PASS_STRUCTURAL',qemu='PASS64_DIRECTED_EXCERPTS',global_gate=gate,renderer=renderer,artifacts=artifacts,configuration=config,ISA='PENDING',review='PENDING',runtime_OFF=True,diagnostic_symbols=False,corpus_objects=466,dispatch=1,Thor=proof,optimization_accepted=False,provenance_limit='Fresh runtime and corpus receipts. Inherited generated imports/platform support and renderer frozen by hash; no complete provenance PASS claimed.',whole_harness_QEMU='NOT_RUN; directed64 only')
dump('verification.json',r);M=W/'metadata/tasks/T2309';M.mkdir(parents=True,exist_ok=True)
for n in ['dispatch.json','cpu-abi.json','verification.json','objects.json','link-command.json','link-index.json','linked-symbols.json','qemu.json','global-call-gate.json']:shutil.copy2(O/n,M/n)
print('CANDIDATE_READY',json.dumps(artifacts[T+'.nro']),flush=True)
