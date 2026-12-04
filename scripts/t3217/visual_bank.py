"""Extend E2's frozen QEMU bank with selected HUD rasterizer and real wall-time dwell."""
from pathlib import Path
import subprocess,json,hashlib,struct,zlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3217';O.mkdir(exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
own=subprocess.check_output(G+['rev-parse','refs/heads/entrega/3217-hud-images'],text=True).strip()
for name in ['visual_bank.py','visual.cpp','hud_facade.cpp']:
 local=W/'scripts/t3217'/name;assert local.read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output(G+['show',own+':scripts/t3217/'+name]),'Uncommitted helper: '+name
(O/'helper-source.json').write_text(json.dumps(dict(commit=own,templates={name:hashlib.sha256(subprocess.check_output(G+['show',own+':scripts/t3217/'+name])).hexdigest()for name in ['visual_bank.py','visual.cpp','hud_facade.cpp']},E2_bank_commit='86ba09c3'),indent=2))
s=subprocess.check_output(G+['show','86ba09c3:scripts/t3216/bank.py'],text=True);s=s.replace("O=R/'out/t3216';B=Path('/tmp/me1-build/t3216')","O=R/'out/t3217/visual-bank';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3217-visual');B.mkdir(parents=True,exist_ok=True)")
s=s.replace("plan=json.loads((O/'plan.json').read_text())", "plan=json.loads((R/'out/t3216/plan.json').read_text())").replace("json.loads((O/'plan.json').read_text())['commit']", "json.loads((R/'out/t3216/plan.json').read_text())['commit']")
s=s.replace("'542d52a7'", "'5422f6d2'")
a=s.index("p.write_text(s);subprocess.run(")
s=s[:a]+"p.write_text(s)\n"+s[a+len("p.write_text(s);"):]
s=s.replace("subprocess.run(['python3',str(p)],check=True)","VISUAL_HOOKS\nsubprocess.run(['python3',str(p)],check=True)")
s=s.replace("capture_commit='542d52a7'","capture_commit='5422f6d2'")
# Freeze production HUD and overlay path actually selected in the NRO.
selection=json.loads((R/'out/t3216/link-selection.json').read_text());backend=selection['archive']['backend'];rec=json.loads(Path(backend['receipt']).read_text());h=next(h for h in rec['headers']if h['git_path'].endswith('/t8_fps_hud.h'));assert hashlib.sha256(subprocess.check_output(G+['show',h['commit']+':'+h['git_path']])).hexdigest()==h['sha256_after']
extra=r"""
(S/'renderer/base133/layers/01/t8_fps_hud.h').write_bytes(subprocess.check_output(G+['show','c9c22855:renderer/base133/layers/01/t8_fps_hud.h']))
(S/'scripts/t3213/visual.cpp').write_bytes(subprocess.check_output(G+['show',own+':scripts/t3217/visual.cpp']))
selection=json.loads((R/'out/t3216/link-selection.json').read_text());overlay=next(r for r in selection['objects']if r['member']=='lift_overlay.o');receipt=json.loads(Path(overlay['receipt']).read_text());src=receipt['sources'][0];body=subprocess.check_output(G+['show',src['commit']+':'+src['git_path']],text=True);a=body.index('void lift_overlay_get_hud_lines(');b=body.index('{',a);depth=1;i=b+1
while depth:depth+=(body[i]=='{')-(body[i]=='}');i+=1
(S/'scripts/t3213/hud-facade.cpp').write_text(subprocess.check_output(G+['show',own+':scripts/t3217/hud_facade.cpp'],text=True)+body[a:i]+'\n}\n')

f=S/'scripts/t3213/fixture.cpp';t=f.read_text();t=t.replace('extern "C" void bank_trace_start();','extern "C" void bank_visual_present(const char*);extern "C" void bank_visual_result();extern "C" void bank_trace_start();');t=t.replace('  gpu.Drain(t);','  gpu.Drain(t);if(t==102)bank_visual_present("progress");')
a=t.index(' if(mode=="complete"){unsigned rev=');t=t[:a]+' bank_visual_result();\n}\n';f.write_text(t)
f=S/'runtime/switch/source/lift_capture_exit.c';t=f.read_text();t+='\nunsigned bank_exit_expected(void){return atomic_load(&expected);}\nunsigned bank_exit_finished(void){return atomic_load(&finished);}\nunsigned bank_exit_opened(void){return atomic_load(&opened);}\n';f.write_text(t)
f=S/'scripts/t3213/test.py';t=f.read_text();t=t.replace("['complete','late-tail','missing-C3']","['complete']");t=t.replace("(W/'runtime/switch/source/t3187_frame.cpp','E1-collector')","(W/'runtime/switch/source/t3187_frame.cpp','E1-collector'),(S/'scripts/t3213/visual.cpp','visual'),(S/'scripts/t3213/hud-facade.cpp','hud-facade')".replace("S/'scripts", "TASK/'scripts"));t=t.replace("c=cmd[:cmd.index(str(B/'trigger.cpp'))]+", "c=cmd[:cmd.index(str(B/'trigger.cpp'))]+['-I/usr/include']+")
t=t.replace('out/t3216','out/t3217/visual-bank').replace('/tmp/me1-build/t3216/bank','/tmp/me1-build/t3217-visual/bank');f.write_text(t)
"""
extra+=r"""
selection=json.loads((R/'out/t3216/link-selection.json').read_text());bindings=[]
for row in selection['objects']:
 receipt=json.loads(Path(row['receipt']).read_text());source=receipt['sources'][0];gp=source['git_path'];local=S/gp
 if not local.exists():continue
 original=subprocess.check_output(G+['show',source['commit']+':'+gp]);same=local.read_bytes()==original
 if gp.endswith('/lift_capture_exit.c'):same=local.read_bytes().startswith(original)
 bindings.append(dict(member=row['member'],git_path=gp,source_commit=source['commit'],source_sha256=source['sha256_after'],bank_source_sha256=__import__('hashlib').sha256(local.read_bytes()).hexdigest(),matches_selected_source=same,append_only_test_accessors=gp.endswith('/lift_capture_exit.c')))
(O/'visual-source-bindings.json').write_text(json.dumps(bindings,indent=2))
"""
s=s.replace('VISUAL_HOOKS',extra);env={'__file__':str(W/'scripts/t3217/visual_bank.py'),'W':W,'own':own};exec(compile(s,'E2-bank-with-visual-capture','exec'),env)
