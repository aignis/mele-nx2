"""Read-only T3291-style binding of existing T3317 visuals to final T3336 bytes.
No build, bank execution or preflight. Visual acceptance is not global diagnostic acceptance.
"""
from pathlib import Path
import subprocess,json,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3343';O.mkdir(exist_ok=True)
def path(p):return Path(p.replace('/mnt/v/','V:/'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(c,p):return subprocess.check_output(['git','show',c+':'+p],stderr=subprocess.DEVNULL)
def fun(data,name):
 s=data.decode('utf-8-sig');a=s.index(name);b=s.index('{',a);i=b+1;n=1
 while n:n+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
ref='a4f63e6cd18f9d226c67f78a13329f9160ed9fcd';nro=R/'out/t3336/T3336-JOINT-ME1.nro';expected='40bf9dc9b0bbe563b872cf86b1dfacefd4a7fa8e7992734bec3e7a972193219b';assert sha(nro)==expected
selpath=R/'out/t3336/link-selection.json';sel=json.loads(selpath.read_text());delivery=json.loads((R/'out/t3339/delivery.json').read_text());assert sha(selpath)==delivery['selection_sha256'];checks=[];source_units={}
for name in ['lift_overlay.o','backend.cpp.o','lift_off_bench.o','lift_capture_exit.o','lift_capture_context.o']:
 row=next(x for x in sel['objects']if x['member']==name);assert sha(path(row['path']))==row['sha256'];assert sha(path(row['receipt']))==row['receipt_sha256'];rec=json.loads(path(row['receipt']).read_text());assert rec['compile_returncode']==0
 for x in rec['sources']+rec['headers']:
  assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
  gp=x['git_path']
  if gp.endswith(('lift_overlay.c','t8_fps_hud.h','lift_off_bench.c','lift_capture_exit.c','lift_capture_context.c')):
   data=blob(x['commit'],gp);assert hashlib.sha256(data).hexdigest()==x['sha256_after'];source_units[gp]=dict(commit=x['commit'],sha256=x['sha256_after'],equal_visual_bank=data==blob(ref,gp))
 checks.append(dict(member=name,path=row['path'],sha256=row['sha256'],receipt=row['receipt'],receipt_sha256=row['receipt_sha256']))
for gp in ['runtime/switch/source/lift_overlay.c','renderer/base133/layers/01/t8_fps_hud.h','runtime/switch/source/lift_capture_exit.c']:assert source_units[gp]['equal_visual_bank']
for gp,names in {'runtime/switch/source/lift_off_bench.c':['void lift_off_bench_text('], 'runtime/switch/source/lift_capture_context.c':['static void set_phase(','void lift_capture_sequence_poll(']}.items():
 for name in names:assert fun(blob(source_units[gp]['commit'],gp),name)==fun(blob(ref,gp),name)
maptext=(R/'out/t3336/switch.map').read_text();assert '/mnt/v/masseffect/me1-sw2/out/t3330/lift_overlay.o' in maptext
archive=sel['archive']['archive'];data=subprocess.check_output(['wsl','-d','Ubuntu','--','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',archive,'backend.cpp.o']);assert hashlib.sha256(data).hexdigest()==next(x['sha256']for x in checks if x['member']=='backend.cpp.o')
bank=json.loads((R/'out/t3317/bank.json').read_text());images=[]
for tag in ['ok-off','ok-transition','ok-joint','ok-drain','ok-result','drain-timeout-failure']:
 row=next(x for x in bank['images']if x['path'].endswith('-'+tag+'.png'));assert sha(path(row['path']))==row['sha256'];images.append(row)
for case in ['ok','drain-timeout']:
 log=(R/'out/t3317'/case/'bank.log').read_text();assert 'menu=0 mode=0' in log and 'PASS '+case in log
assert 'Datos guardados - validez por verificar' in (R/'out/t3317/ok/bank.log').read_text()
nm=subprocess.check_output(['wsl','-d','Ubuntu','--','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','/mnt/v/masseffect/me1-sw2/out/t3336/switch-nx2.elf'],text=True);symbols=[line for line in nm.splitlines()if 'renderer_settings_snapshot' in line]
provider=any('lift_runtime_renderer_settings_snapshot' in line and len(line.split())==3 and line.split()[1].upper() in ['T','W']for line in symbols)
assert sha(nro)==expected
result=dict(task='T3343',status='PASS_VISUAL_SOURCE_OBJECT_BINDING_ONLY',nro=str(nro),nro_sha256=expected,selection_sha256=sha(selpath),delivery_commit=delivery['repository_commit'],objects=checks,source_units=source_units,images=images,legibility='Six existing images previously inspected completely in T3317; same bytes verified, menu closed and monitor hidden. Result: Datos guardados - validez por verificar.',runtime_provider_defined=provider,symbols=symbols,global_accepted=False,blocks=['No defined runtime settings provider accredited in final ELF' if not provider else 'runtime settings provider functional coverage remains separate','T3339 delivery lacks OFF telemetry from same original root; completion is E2 work'],limits=['Source-equivalent Linux rasterized bank, not execution of Switch objects/NRO','Coordinator visual transition functions match; later image-arm admission was not exercised in T3317 visuals','Synthetic 2s exit gates only, no physical wall-time dwell or scanout evidence'])
(O/'receipt.json').write_text(json.dumps(result,indent=2));print(result['status']);print('runtime_provider_defined',provider);print(symbols)
