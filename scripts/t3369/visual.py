"""Bind T3343 retained rasterizations to selected final HUD functions, with content limits."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3369';G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(c,p):return subprocess.check_output(G+['show',c+':'+p])
def fun(data,name):
 s=data.decode('utf-8-sig');a=s.index(name);b=s.index('{',a);i=b+1;n=1
 while n:n+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
old=load(R/'out/t3343/receipt.json');selpath=R/'out/t3350/link-selection.json';s=load(selpath);d=load(R/'out/t3350/delivery.json');expected='d5d29563c641d1551f4bbf018ad3fe69e37783a2a28827657a6d774a11b61f16';nro=next(Path(x['path'])for x in d['files']if x['path'].endswith('.nro'));assert sha(nro)==expected and sha(selpath)==d['selection_sha256']
ref='a4f63e6cd18f9d226c67f78a13329f9160ed9fcd';checks=[];units={}
for name in ['lift_overlay.o','backend.cpp.o','lift_off_bench.o','lift_capture_exit.o','lift_capture_context.o','lift_scene_observe.o']:
 row=next(r for r in s['objects']if r['member']==name);assert sha(row['path'])==row['sha256']and sha(row['receipt'])==row['receipt_sha256'];rec=load(row['receipt']);assert rec['compile_returncode']==0 and rec['object']['sha256']==row['sha256'];checks.append(row)
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='git':continue
  if x['git_path'].endswith(('lift_overlay.c','t8_fps_hud.h','lift_off_bench.c','lift_capture_exit.c','lift_capture_context.c','lift_scene_observe.c')):
   assert hashlib.sha256(blob(x['commit'],x['git_path'])).hexdigest()==x['sha256_after'];units[x['git_path']]=x
functions={'runtime/switch/source/lift_overlay.c':['int lift_overlay_capture_lines(','void lift_overlay_get_hud_lines('], 'runtime/switch/source/lift_off_bench.c':['void lift_off_bench_text('], 'runtime/switch/source/lift_capture_exit.c':['const char *lift_capture_exit_text('], 'runtime/switch/source/lift_capture_context.c':['static void set_phase(','void lift_capture_sequence_poll(']}
proofs=[]
for gp,names in functions.items():
 x=units[gp];a=blob(x['commit'],gp);b=blob(ref,gp)
 for name in names:
  fa=fun(a,name);fb=fun(b,name);assert fa==fb,(gp,name)
  proofs.append(dict(path=gp,function=name,selected_source_commit=x['commit'],selected_source_sha256=x['sha256_after'],function_sha256=hashlib.sha256(fa.encode()).hexdigest(),identical_to_visual_bank=True))
gp='renderer/base133/layers/01/t8_fps_hud.h';x=units[gp];assert blob(x['commit'],gp)==blob(ref,gp);proofs.append(dict(path=gp,entire_header_identical=True,sha256=x['sha256_after']))
# Match the bank's helper block as well as the exported HUD functions.
gp='runtime/switch/source/lift_overlay.c';x=units[gp]
def helpers(b):
 t=b.decode('utf-8-sig');return t[t.index('/* T3260:'):t.index('static int config_error(')]
assert helpers(blob(x['commit'],gp))==helpers(blob(ref,gp))
for row in old['images']:assert sha(row['path'])==row['sha256']
maptext=(R/'out/t3350/switch.map').read_text();assert next(r['path']for r in checks if r['member']=='lift_overlay.o')in maptext
backend=next(r for r in checks if r['member']=='backend.cpp.o');assert hashlib.sha256(subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',s['archive']['archive'],'backend.cpp.o'])).hexdigest()==backend['sha256']
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(R/'out/t3350/switch-nx2.elf')],text=True);symbols=[line for line in nm.splitlines()if line.split()[-1]=='lift_runtime_renderer_settings_snapshot'];assert any(len(line.split())==3 and line.split()[1]in ['T','W']for line in symbols)
assert sha(nro)==expected
(O/'visual-receipt.json').write_text(json.dumps(dict(task='T3369',status='PASS_RETAINED_PHASE_RASTERIZATIONS_WITH_CONTENT_LIMITS',nro=str(nro),nro_sha256=expected,selection_sha256=sha(selpath),parent_visual_receipt_sha256=sha(R/'out/t3343/receipt.json'),objects=checks,function_proofs=proofs,helper_block_identical=True,images=old['images'],image_execution='Retained Linux source-equivalent rasterization only; no Switch/NRO/physical execution',runtime_provider_defined=True,provider_symbols=symbols,bank_acquisition_closed=True,physical_context_complete=False,scene_ready=None,new_scene_message_legibility_accredited=False,global_accepted=False,limits=['T3317 fixtures rasterized six phase/result states with scene status text empty; functions and image bytes match.','The selected T3349 observer now supplies scene-status messages. Their populated text was not shown in these images; new scene-message layout/legibility is not accredited.','Identical functions establish source/object binding and retained state legibility, not identical runtime input/state, complete dynamic HUD coverage or physical scanout.','Acquisition closed in QEMU bank; contextual identification remains unknown; corrections review separate.']),indent=2));print('PASS retained HUD functions/helper block/images; runtime provider defined; new scene-status content legibility remains unknown')
