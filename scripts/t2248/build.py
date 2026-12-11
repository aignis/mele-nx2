"""Frozen runtime dependency closure and generated compiler receipts; no NRO link."""
from pathlib import Path
import subprocess,json,shlex,tarfile,io,hashlib,sys,shutil,concurrent.futures,datetime
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2248-diagnostic';B=Path('/tmp/me1-build/t2248');S=O/'source'
for p in [O,B,B/'objects']:p.mkdir(parents=True,exist_ok=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,r):(O/n).write_text(json.dumps(r,indent=2)+'\n')
G=['git','--git-dir='+str(R/'.git')];head=subprocess.check_output(G+['rev-parse','e2/t2248-diagnostic'],text=True).strip()
if '--prepare' in sys.argv:
 assert S.exists() if '--reuse-freeze' in sys.argv else not S.exists()
 if '--reuse-freeze' not in sys.argv:
  with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',head,'runtime','renderer/base133','scripts/t1987']))) as t:t.extractall(S,filter='data')
 # Verify executable source call chain, not receipt prose or test doubles.
 checks={
 'runtime_lift.c':['lift_overlay_runtime_init();','lift_trace_capture_init();','lift_trace_capture_shutdown();'],
 'lift_overlay.c':['s->selected==11)lift_trace_capture_action();','lift_trace_capture_line(rows[11],128)'],
 'lift_trace_capture_switch.c':['threadCreate(&consumer,consume','lift_trace_capture_step(','lift_trace_capture_request_stop();'],
 'lift_trace_capture.c':['t2217_trace_arm()','t2217_trace_read(cursor,','t2217_trace_stop();','lift_threads_trace_snapshot_final();','fsync(','rename(partialpath,jsonpath)','trace-abi2.bin','trace-abi2.json']}
 for name,words in checks.items():
  text=(S/'runtime/switch/source'/name).read_text()
  for word in words:assert word in text,(name,word)
 dump('readiness.json',dict(status='PASS_SOURCE_CALL_CHAIN',source_commit=head,checks=checks,scope='Real compiled source route; physical activation and SD semantics remain unvalidated.'))
 units=[];skips=[]
 for u in read(R/'out/t1958-rebuild/replay-plan.json')['units']:
  if u['group']!='runtime':continue
  lines=[l for l in u['command'].splitlines() if l.startswith(('aarch64-none-elf-gcc ','aarch64-none-elf-g++ ','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc ','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++ '))]
  assert len(lines)==1,u['unit'];cmd=shlex.split(lines[0]);cmd[0]='/opt/devkitpro/devkitA64/bin/'+Path(cmd[0]).name
  src=cmd[cmd.index('-c')+1]
  if '/runtime/' not in src or '/build-' in src:skips.append(dict(unit=u['unit'],source=src,reason='Generated corpus support is frozen, not regenerated'));continue
  cmd=[x.replace('/tmp/me1-build/t1958/final-src/runtime',str(S/'runtime')) for x in cmd]
  obj=B/'objects'/u['unit'];dep=Path(str(obj)+'.d');cmd[cmd.index('-o')+1]=str(obj)
  if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(dep)
  else:cmd+=['-MF',str(dep)]
  cmd+=['-DLIFT_RUNTIME_TRACE=1','-DT2217_TRACE=1'];units.append(dict(unit=u['unit'],command=cmd))
 base=next(x['command'] for x in units if x['unit']=='lift_threads.o')
 for name in ['lift_runtime_trace_thread_wrap','lift_trace_capture','lift_trace_capture_switch']:
  cmd=base[:];cmd[cmd.index('-c')+1]=str(S/'runtime/switch/source'/(name+'.c'));cmd[cmd.index('-o')+1]=str(B/'objects'/(name+'.o'));cmd[cmd.index('-MF')+1]=str(B/'objects'/(name+'.o.d'));units.append(dict(unit=name+'.o',command=cmd,force=True))
 # Shared sink consumes the exact same immutable E3 inline ABI2 header.
 name='lift_runtime_trace_sink';cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','-std=c++23','-O2','-D__SWITCH__','-D__SWITCH2__','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-fdata-sections','-DT2217_TRACE=1','-DLIFT_RUNTIME_TRACE=1','-I'+str(S/'runtime/switch/source'),'-I'+str(S/'renderer/base133/layers/01'),'-MD','-MF',str(B/'objects'/(name+'.o.d')),'-c',str(S/'runtime/switch/source'/(name+'.cpp')),'-o',str(B/'objects'/(name+'.o'))];units.append(dict(unit=name+'.o',command=cmd,force=True))
 dump('recipe.json',dict(task='T2248',source_commit=head,source_repo=str(R),units=units,skipped=skips))
r=read(O/'recipe.json')
if '--discover' in sys.argv:
 def scan(u):
  cmd=u['command'][:];cmd[cmd.index('-c')]='-M';cmd[cmd.index('-o')+1]=str(B/(u['unit']+'.deps'));p=subprocess.run(cmd,cwd=B,capture_output=True);(O/(u['unit']+'.scan.log')).write_bytes(p.stderr);assert p.returncode==0,(u['unit'],p.stderr.decode()[-1500:]);deps=Path(cmd[cmd.index('-MF')+1]).read_text().replace('\\\n',' ').split(':',1)[1].split();uses=[p for p in deps if p.endswith(('/lift_sync.h','/lift_runtime_trace.h','/lift_trace_capture.h'))]
  force=u.get('force',False) or u['unit'] in ['lift_dispatch.o','lift_2c0.o','runtime_lift.o','lift_overlay.o','lift_threads.o','lift_sync.o']
  return dict(member=u['unit'],affected=bool(uses or force),uses=uses,dependencies={p:sha(p) for p in deps if Path(p).is_file()})
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(scan,r['units']))
 dump('closure.json',dict(rows=rows,scanned=len(rows),affected=[x['member'] for x in rows if x['affected']]));print('CLOSURE',[x['member'] for x in rows if x['affected']],flush=True)
if '--build' in sys.argv:
 sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
 chosen={x['member']:x for x in read(O/'closure.json')['rows'] if x['affected']};rows=read(O/'objects.json')['objects'] if (O/'objects.json').exists() else []
 for u in r['units']:
  if u['unit'] not in chosen:continue
  prior=next((x for x in rows if x['member']==u['unit']),None)
  if prior:
   assert sha(prior['path'])==prior['sha256'] and sha(prior['receipt'])==prior['receipt_sha256']
   continue
  cmd=u['command'];src=Path(cmd[cmd.index('-c')+1]);obj=Path(cmd[cmd.index('-o')+1]);dep=cmd[cmd.index('-MF')+1];before=chosen[u['unit']]['dependencies'];assert all(sha(p)==h for p,h in before.items())
  headers=[(Path(p).resolve().relative_to(S.resolve()).as_posix(),p) for p in before if Path(p).is_relative_to(S) and p!=str(src)];rec=O/(u['unit']+'.receipt.json');started=datetime.datetime.now(datetime.timezone.utc).isoformat()
  receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=u['unit'],receipt_path=str(rec),command=cmd,source_repo=str(R),source_commit=r['source_commit'],sources=[(src.relative_to(S).as_posix(),str(src))],headers=headers,depfile=dep,depfile_repo_root=str(S));(O/(u['unit']+'.log')).write_text(stdout+stderr);assert rc==0,(u['unit'],stderr[-2000:]);assert all(sha(p)==h for p,h in before.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
  target=O/u['unit'];shutil.copy2(obj,target);rows.append(dict(member=u['unit'],path=str(target),sha256=sha(target),receipt=str(rec),receipt_sha256=sha(rec),started=started,ended=datetime.datetime.now(datetime.timezone.utc).isoformat()));dump('objects.json',dict(source_commit=r['source_commit'],objects=rows,complete=len(rows)==len(chosen)));print('COMPILED',u['unit'],flush=True)
