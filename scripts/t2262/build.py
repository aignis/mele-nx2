"""Compile only CPU-independent OFF runtime closure; no link or Thor."""
from pathlib import Path
import subprocess,json,tarfile,io,hashlib,shutil,sys,datetime
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2262-runtime-off';B=Path('/tmp/me1-build/t2262');S=O/'source'
for p in [O,B,B/'objects']:p.mkdir(parents=True,exist_ok=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,r):(O/n).write_text(json.dumps(r,indent=2)+'\n')
G=['git','--git-dir='+str(R/'.git')];head=subprocess.check_output(G+['rev-parse','e2/t2262-runtime-off'],text=True).strip()
if '--prepare' in sys.argv:
 assert not S.exists()
 with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',head,'runtime','scripts/t1987']))) as t:t.extractall(S,filter='data')
 # Native synchronization/queue/job/UI plus OFF no-op controllers have fixed
 # contracts; no CPU-layout, HLE-call or generated-code consumer is selected.
 allowed={'lift_sync.o','lift_pm4_queue.o','lift_render_job.o','lift_overlay.o','lift_trace_capture.o','lift_trace_capture_switch.o'}
 old=read(R/'out/t2248-diagnostic/recipe.json');units=[]
 for u in old['units']:
  if u['unit'] not in allowed:continue
  cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2248-diagnostic/source',str(S)) for x in u['command'] if not x.startswith(('-DLIFT_RUNTIME_TRACE=','-DT2217_TRACE='))]
  cmd+=['-DLIFT_RUNTIME_TRACE=0','-DT2217_TRACE=0'];cmd[cmd.index('-o')+1]=str(B/'objects'/u['unit']);cmd[cmd.index('-MF')+1]=str(B/'objects'/(u['unit']+'.d'));units.append(dict(unit=u['unit'],command=cmd))
 assert {x['unit'] for x in units}==allowed
 minimum=read(W/'metadata/tasks/T2258/recipe.json')['runtime_OFF']['minimum_current_source_rebuild']
 dump('recipe.json',dict(task='T2262',source_commit=head,source_repo=str(R),units=units,reserved=sorted(set(minimum)-allowed),configuration=dict(profiler=False,LIFT_RUNTIME_TRACE=0,T2217_TRACE=0),limits=['These6 objects are freshly compiled, not diagnostic objects; only compiler command templates reused.','Other minimum11 runtime consumers and any additional CPU/ABI/context/generated support await E1 contract; no completeness claim.']))
r=read(O/'recipe.json');sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
rows=read(O/'objects.json')['objects'] if (O/'objects.json').exists() else []
for u in r['units']:
 prior=next((x for x in rows if x['member']==u['unit']),None)
 if prior:
  assert sha(prior['path'])==prior['sha256'] and sha(prior['receipt'])==prior['receipt_sha256'];continue
 cmd=u['command'];src=Path(cmd[cmd.index('-c')+1]);obj=Path(cmd[cmd.index('-o')+1]);dep=Path(cmd[cmd.index('-MF')+1]);probe=cmd[:];probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/(u['unit']+'.deps'));p=subprocess.run(probe,cwd=B,capture_output=True);assert p.returncode==0,p.stderr.decode()[-1500:]
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();project=[p for p in deps if Path(p).is_relative_to(S) and Path(p).is_file()];assert not any(p.endswith(('/guest_context.h','/guest_context_abi.h','/hle_call.h')) for p in project),u['unit']
 before={p:sha(p) for p in deps if Path(p).is_file()};headers=[(Path(p).resolve().relative_to(S.resolve()).as_posix(),p) for p in project if p!=str(src)];rec=O/(u['unit']+'.receipt.json');started=datetime.datetime.now(datetime.timezone.utc).isoformat()
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=u['unit'],receipt_path=str(rec),command=cmd,source_repo=str(R),source_commit=r['source_commit'],sources=[(src.relative_to(S).as_posix(),str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(u['unit']+'.log')).write_text(stdout+stderr);assert rc==0,(u['unit'],stderr[-2000:]);assert all(sha(p)==h for p,h in before.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
 target=O/u['unit'];shutil.copy2(obj,target);rows.append(dict(member=u['unit'],path=str(target),sha256=sha(target),receipt=str(rec),receipt_sha256=sha(rec),project_headers=[Path(p).resolve().relative_to(S.resolve()).as_posix() for p in project],started=started,ended=datetime.datetime.now(datetime.timezone.utc).isoformat()));dump('objects.json',dict(task='T2262',source_commit=r['source_commit'],objects=rows,complete_subset=len(rows)==len(r['units']),full_runtime_complete=False));print('COMPILED_OFF',u['unit'],flush=True)
# OFF objects must not reference/define the diagnostic control or ring APIs.
for row in rows:
 nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',row['path']],text=True)
 assert not any(token in nm for token in ['t2217_trace_','lift_rt_emit','lift_rt_active','T2217','__wrap_threadCreate','__wrap_threadClose']),row['member']
v=dict(task='T2262',status='PASS6_FRESH_OFF_RUNTIME_OBJECTS_ONLY',source_commit=r['source_commit'],configuration=r['configuration'],objects=rows,reserved=r['reserved'],symbol_gate='No ABI2 trace ring/hooks or lifecycle wrapper symbols in selected OFF objects',project_header_gate='No guest_context/guest_context_abi/hle_call header dependencies',pending=['Final E1 466/466 corpus/support receipts and generator/transform contract','Resolve remaining runtime/context/CPU ABI closure with OFF macros','Only then link; fresh emulator and Thor Normandy gates, check_nro, review/ISA and Auditor before upload'],NRO=False,Thor_used=False,tests_repeated=False)
dump('verification.json',v);M=W/'metadata/tasks/T2262';M.mkdir(parents=True,exist_ok=True)
for n in ['recipe.json','objects.json','verification.json']:shutil.copy2(O/n,M/n)
print('PASS6_OFF_SUBSET_NO_LINK',flush=True)
