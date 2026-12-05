"""Stop before composition when retained Blackbox backend removes control contracts."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3490';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def ref(p):return dict(path=str(p),sha256=sha(p))
def local(p):return Path(p.replace('/mnt/v/','V:/'))
def git(*args):return subprocess.check_output(['git',*args])
c=load(R/'out/t3264/link-selection.json');v=load(R/'out/t3376/objects.json');rows=[x for x in v['objects']if x['enabled']==1];assert len(rows)==13
backend=next(x for x in rows if x['member']=='backend.cpp.o');cb=c['archive']['backend']
for row in rows:
 assert sha(local(row['path']))==row['sha256'];assert sha(local(row['receipt']))==row['receipt_sha256']
assert sha(local(cb['path']))==cb['sha256'];assert sha(local(cb['receipt']))==cb['receipt_sha256']
control_receipt=load(local(cb['receipt']));variant_receipt=load(local(backend['receipt']))
paths=['renderer/base133/layers/01/backend.cpp','renderer/base133/layers/01/t8_fps_hud.h'];source_evidence=[]
for path in paths:
 a=next(x for x in control_receipt['sources']+control_receipt['headers']if x.get('git_path')==path);b=next(x for x in variant_receipt['sources']+variant_receipt['headers']if x.get('git_path')==path)
 for x,label in [(a,'control'),(b,'blackbox')]:
  raw=git('show',x['commit']+':'+path);assert hashlib.sha256(raw).hexdigest()==x['sha256_before']==x['sha256_after']==x['git_blob_sha256'];(O/(label+'-'+Path(path).name)).write_bytes(raw)
 diff=git('diff',a['commit'],b['commit'],'--',path).decode();(O/(Path(path).name+'.diff')).write_text(diff)
 source_evidence.append(dict(path=path,control_commit=a['commit'],control_sha256=a['git_blob_sha256'],blackbox_commit=b['commit'],blackbox_sha256=b['git_blob_sha256'],diff=ref(O/(Path(path).name+'.diff'))))
functions=['lift_capture_present_trace_adopt','lift_vc_present_mark','lift_vc_present_close','lift_vc_present_boundary','lift_vc_present_snapshot']
symbols={}
for label,row in [('control',cb),('blackbox',backend)]:
 p=subprocess.run(['wsl','-d','Ubuntu','--','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','--defined-only',row['path']],capture_output=True,text=True);assert p.returncode==0,p.stderr
 selected=[l for l in p.stdout.splitlines()if any(l.endswith(' '+name)for name in functions)];(O/(label+'-backend-symbols.txt')).write_text('\n'.join(selected)+'\n');symbols[label]=selected
assert len(symbols['control'])==5 and not symbols['blackbox']
receipt=dict(task='T3490',status='BLOCKED_REUSED_BACKEND_INCOMPATIBLE_NO_NRO_COMPOSED',integration_commit=git('rev-parse','integration/me1').decode().strip(),source_commit=git('rev-parse','HEAD').decode().strip(),base=ref(R/'out/t3264/link-selection.json'),control_nro=ref(R/'out/t3264/T3264-OFF-ME1.nro'),consumer_closure=ref(R/'out/t3376/objects.json'),planned_blackbox_consumers=rows,control_backend=cb,blackbox_backend=backend,source_comparison=source_evidence,symbols=symbols,missing_contracts=['State::Presented and lift_capture_exit_presented_revision HUD acknowledgement removed by precompiled Blackbox HUD header','T3059 persistence/boundary/start/stop and five exported present functions removed by precompiled Blackbox backend','T2736 RV_FRAME and related control instrumentation removed by precompiled Blackbox backend'],preserve_exact=['runtime_lift.o','lift_overlay.o','lift_session.o','lift_autobench.o','lift_off_bench.o','lift_capture_exit.o','lift_capture_context.o','r0v3_capture.o'],required_resolution='A coherent Blackbox backend built with control T3179 backend and HUD/call contracts preserved, using the five T3367 guarded headers and the existing T3179 compile recipe; validate consumer dependency closure before replacing archive members.',limits=['No replacement, link, check_nro or functional PASS claimed.','No T3457 capture objects, original Blackbox NRO autonomous delivery or FTP.','Other consumers retained by their existing receipts; not independently approved for a combined rebuilt backend yet.'])
(O/'compatibility.json').write_text(json.dumps(receipt,indent=2));print('BLOCKED: precompiled backend loses five control exports and HUD presentation acknowledgement; no NRO linked')
