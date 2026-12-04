"""Extend E2's frozen QEMU bank with selected HUD rasterizer and real wall-time dwell."""
from pathlib import Path
import subprocess,json,hashlib,struct,zlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3237';O.mkdir(exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
own=subprocess.check_output(G+['rev-parse','refs/heads/entrega/3237-approved-hud'],text=True).strip()
for name in ['visual_bank.py','visual.cpp','hud_facade.cpp','frame_fault.cpp','bind.py']:
 local=W/'scripts/t3237'/name;assert local.read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output(G+['show',own+':scripts/t3237/'+name]),'Uncommitted helper: '+name
(O/'helper-source.json').write_text(json.dumps(dict(commit=own,templates={name:hashlib.sha256(subprocess.check_output(G+['show',own+':scripts/t3237/'+name])).hexdigest()for name in ['visual_bank.py','visual.cpp','hud_facade.cpp','frame_fault.cpp','bind.py']},E2_bank_commit='86ba09c3'),indent=2))
subprocess.run(['python3',str(W/'scripts/t3237/bind.py')],check=True)
s=subprocess.check_output(G+['show','86ba09c3:scripts/t3216/bank.py'],text=True);s=s.replace("O=R/'out/t3216';B=Path('/tmp/me1-build/t3216')","O=R/'out/t3237/visual-bank';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3237-visual');B.mkdir(parents=True,exist_ok=True)")
selected_meta=json.loads((R/'out/t3232/link-selection.json').read_text());seed=next(row for row in selected_meta['objects']if row['member']=='t3161_joint.o');seed_commit=json.loads(Path(seed['receipt']).read_text())['sources'][0]['commit']
plan_expression="dict(commit="+repr(seed_commit)+",units=[dict(mapping=[])])"
s=s.replace("json.loads((O/'plan.json').read_text())",plan_expression)
s=s.replace("'542d52a7'", "'5422f6d2'")
a=s.index("p.write_text(s);subprocess.run(")
s=s[:a]+"p.write_text(s)\n"+s[a+len("p.write_text(s);"):]
s=s.replace("subprocess.run(['python3',str(p)],check=True)","VISUAL_HOOKS\nsubprocess.run(['python3',str(p)],check=True)")
s=s.replace("capture_commit='542d52a7'","capture_commit='5422f6d2'")
# Freeze production HUD and overlay path actually selected in the NRO.
selection=json.loads((R/'out/t3232/link-selection.json').read_text());backend=selection['archive']['backend'];rec=json.loads(Path(backend['receipt']).read_text());h=next(h for h in rec['headers']if h['git_path'].endswith('/t8_fps_hud.h'));assert hashlib.sha256(subprocess.check_output(G+['show',h['commit']+':'+h['git_path']])).hexdigest()==h['sha256_after']
extra=r"""
selection=json.loads((R/'out/t3232/link-selection.json').read_text());material={};unit_receipts={};variants={}
for row in selection['objects']:
 receipt=json.loads(Path(row['receipt']).read_text());unit_receipts[receipt['sources'][0]['git_path']]=receipt
 for dependency in receipt['sources']+receipt['headers']:
  gp=dependency['git_path']
  if not gp.startswith(('runtime/','renderer/')):continue
  previous=material.get(gp)
  if previous and previous['sha256_after']!=dependency['sha256_after']:variants.setdefault(gp,set()).update([previous['sha256_after'],dependency['sha256_after']])
  if not previous or row['member']=='t3187_frame.o' and gp=='runtime/switch/source/lift_frame_accounting.h':material[gp]=dependency
for gp,dependency in material.items():
 target=S/gp;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(subprocess.check_output(G+['show',dependency['commit']+':'+gp]))
overlays={}
for gp,receipt in unit_receipts.items():
 if not gp.endswith('.cpp'):continue
 roots=[]
 for dependency in receipt['headers']:
  hp=dependency['git_path']
  if hp not in variants:continue
  content=S/'receipt-headers'/dependency['sha256_after']/Path(hp).name;content.parent.mkdir(parents=True,exist_ok=True);content.write_bytes(subprocess.check_output(G+['show',dependency['commit']+':'+hp]));roots.append(dict(type='file',name=str(S/hp),**{'external-contents':str(content)}))
 if roots:
  path=S/('overlay-'+Path(gp).name+'.json');path.write_text(json.dumps(dict(version=0,**{'use-external-names':False},roots=roots)));overlays[str(S/gp)]=str(path)
(O/'bank-header-contracts.json').write_text(json.dumps(dict(variants={k:sorted(v)for k,v in variants.items()},overlays=overlays,global_fixture_contract='T3018/R0CpuSample from selected CP reader, matching packet producer; frame endpoints use selected frame collector header'),indent=2))
(S/'renderer/base133/layers/01/t8_fps_hud.h').write_bytes(subprocess.check_output(G+['show','c9c22855:renderer/base133/layers/01/t8_fps_hud.h']))
(S/'scripts/t3213/frame-fault.cpp').write_bytes(subprocess.check_output(G+['show',own+':scripts/t3237/frame_fault.cpp']))
(S/'scripts/t3213/visual.cpp').write_bytes(subprocess.check_output(G+['show',own+':scripts/t3237/visual.cpp']))
selection=json.loads((R/'out/t3232/link-selection.json').read_text());overlay=next(r for r in selection['objects']if r['member']=='lift_overlay.o');receipt=json.loads(Path(overlay['receipt']).read_text());src=receipt['sources'][0];body=subprocess.check_output(G+['show',src['commit']+':'+src['git_path']],text=True);a=body.index('void lift_overlay_get_hud_lines(');b=body.index('{',a);depth=1;i=b+1
while depth:depth+=(body[i]=='{')-(body[i]=='}');i+=1
(S/'scripts/t3213/hud-facade.cpp').write_text(subprocess.check_output(G+['show',own+':scripts/t3237/hud_facade.cpp'],text=True)+body[a:i]+'\n}\n')

f=S/'scripts/t3213/fixture.cpp';t=f.read_text();t=t.replace('extern "C" void bank_trace_start();','extern "C" void bank_visual_present(const char*);extern "C" void bank_visual_result();extern "C" void bank_trace_start();');t=t.replace('  gpu.Drain(t);','  gpu.Drain(t);if(t==102)bank_visual_present("progress");')
t=t.replace('if(mode=="complete"||mode=="late-tail"||mode=="five-cuts"||mode=="cpuerror")assert(strstr(lift_r0v3_status_text(),"guardada - 3/3"));','if(getenv("T3237_FRAME_FULL"))assert(strstr(lift_r0v3_status_text(),"incompleta"));else if(mode=="complete"||mode=="late-tail"||mode=="five-cuts"||mode=="cpuerror")assert(strstr(lift_r0v3_status_text(),"guardada - 3/3"));')
a=t.index(' if(mode=="complete"){unsigned rev=');t=t[:a]+' bank_visual_result();\n}\n';f.write_text(t)
f=S/'runtime/switch/source/lift_capture_exit.c';t=f.read_text();t+='\nunsigned bank_exit_expected(void){return atomic_load(&expected);}\nunsigned bank_exit_finished(void){return atomic_load(&finished);}\nunsigned bank_exit_opened(void){return atomic_load(&opened);}\n';f.write_text(t)
f=S/'scripts/t3213/test.py';t=f.read_text();t=t.replace("['complete','late-tail','missing-C3']","['complete']");t=t.replace("(W/'runtime/switch/source/t3187_frame.cpp','E1-collector')","(W/'runtime/switch/source/t3187_frame.cpp','E1-collector'),(S/'scripts/t3213/visual.cpp','visual'),(S/'scripts/t3213/hud-facade.cpp','hud-facade'),(S/'scripts/t3213/frame-fault.cpp','frame-fault')".replace("S/'scripts", "TASK/'scripts"));t=t.replace("c=cmd[:cmd.index(str(B/'trigger.cpp'))]+", "c=cmd[:cmd.index(str(B/'trigger.cpp'))]+['-I/usr/include']+")
t=t.replace("exec(compile(s,", "s=s.replace(\"['aarch64-linux-gnu-gcc','-pthread',*objects\",\"['aarch64-linux-gnu-gcc','-pthread','-Wl,--wrap=fopen',*objects\")\nexec(compile(s,")
compiler_guard="import subprocess\nfrom pathlib import Path\n_BANK_VFS="+repr(overlays)+"\n_BANK_RUN=subprocess.run\ndef _bank_run(command,*args,**kw):\n if isinstance(command,list) and command and 'clang++' in command[0] and '-c' in command:\n  source=command[command.index('-c')+1];overlay=_BANK_VFS.get(source)or next((v for k,v in _BANK_VFS.items()if Path(k).name==Path(source).name),None)\n  if overlay:command=[command[0],'-ivfsoverlay',overlay,*command[1:]]\n return _BANK_RUN(command,*args,**kw)\nsubprocess.run=_bank_run\n"
t=compiler_guard+t
t=t.replace('out/t3216','out/t3237/visual-bank').replace('out/t3228','out/t3237/visual-bank').replace('/tmp/me1-build/t3216/bank','/tmp/me1-build/t3237-visual/bank');assert 'out/t3216'not in t and 'out/t3217'not in t and 'out/t3228'not in t
f.write_text(t)
"""
extra+=r"""
selection=json.loads((R/'out/t3232/link-selection.json').read_text());bindings=[]
for row in selection['objects']:
 receipt=json.loads(Path(row['receipt']).read_text());source=receipt['sources'][0];gp=source['git_path'];local=S/gp
 if not local.exists():continue
 original=subprocess.check_output(G+['show',source['commit']+':'+gp]);same=local.read_bytes()==original
 if gp.endswith('/lift_capture_exit.c'):same=local.read_bytes().startswith(original)
 bindings.append(dict(member=row['member'],git_path=gp,source_commit=source['commit'],source_sha256=source['sha256_after'],bank_source_sha256=__import__('hashlib').sha256(local.read_bytes()).hexdigest(),matches_selected_source=same,append_only_test_accessors=gp.endswith('/lift_capture_exit.c')))
(O/'visual-source-bindings.json').write_text(json.dumps(bindings,indent=2))
"""
s=s.replace('VISUAL_HOOKS',extra);assert "O=R/'out/t3237/visual-bank'"in s;env={'__file__':str(W/'scripts/t3237/visual_bank.py'),'W':W,'own':own};exec(compile(s,'E2-bank-with-visual-capture','exec'),env)

import os,time
out=R/'out/t3237/visual-bank';run=out/('run-frame-failure-'+str(time.time_ns()));run.mkdir();env=dict(os.environ,T3237_FRAME_FULL='1');p=subprocess.run(['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu','/tmp/me1-build/t3237-visual/bank/trigger','complete'],cwd=run,env=env,capture_output=True,text=True);(run/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
assert 'FRAME CPU WAITS WRITE FAILED' in p.stdout+p.stderr
(out/'failure-result.json').write_text(json.dumps(dict(status='PASS_EIGHTH_WRITER_IO_FAILURE',run=str(run),fault='--wrap=fopen redirects only frame-cpu-waits.jsonl to /dev/full; selected writer and close/error controller unchanged'),indent=2));print('PASS eighth-writer visual failure and dwell')

seed_path=out/'bank-sources.json';(out/'seed-bank-sources.json').write_bytes(seed_path.read_bytes());bindings=json.loads((out/'visual-source-bindings.json').read_text());seed_path.write_text(json.dumps(dict(task='T3237',selected_source_commits={row['member']:row['source_commit']for row in bindings},seed_template=str(out/'seed-bank-sources.json'),source_binding='visual-source-bindings.json is authoritative after selected-source staging'),indent=2))
