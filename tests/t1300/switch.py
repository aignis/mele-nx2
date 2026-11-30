from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[2];T=R/'tests/t1300';P=R/'runtime/switch/profiler';O=R/'out/t1300';O.mkdir(parents=True,exist_ok=True)
B=Path('/home/icasula/e2-t1214-profiler');C=Path('/home/icasula/e2-t1283-compose110/runtime/switch/build-110-profiler-transfer-ME1')
commands=[]
def run(cmd,n):
 cmd=list(map(str,cmd));commands.append(cmd);v=subprocess.run(cmd,capture_output=True,text=True);(O/(n+'.log')).write_text(v.stdout+v.stderr);assert not v.returncode,(n,v.stderr[-2200:]);print(n,'PASS',flush=True)
a=json.loads((B/'out/t1214/runtime-commands.json').read_text())['lift_threads.o'];cc=a[0];objdump=cc.replace('gcc','objdump');f=a[1:a.index('-c')];j=f.index('-MF');del f[j:j+2]
def dis(p):return subprocess.check_output([objdump,'-dr',str(p)],text=True).splitlines()[2:]
run([cc,*f,'-c',B/'out/t1214/overlay/lift_threads.c','-o',O/'threads-control.o'],'threads-control')
assert dis(O/'threads-control.o')==dis(C/'lift_threads.o')
run([cc,'-I'+str(P),'-DLIFT_HLE_OBSERVER=1',*f,'-c',T/'lift_threads.c','-o',O/'lift_threads.o'],'threads-candidate')
# Reproduce dispatch and overlay controls with the effective runtime flags.
S=Path('/home/icasula/e2-t72-all-in-one/runtime/switch/source')
f=['-I/home/icasula/e2-t72-all-in-one/out/codex-imports/final']+f
for n in ['lift_dispatch','lift_overlay']:
 run([cc,*f,'-c',S/(n+'.c'),'-o',O/(n+'-control.o')],n+'-control')
 same=dis(O/(n+'-control.o'))==dis(C/(n+'.o'))
 print(n,'control equality',same,flush=True)
 (O/(n+'-control-equality.json')).write_text(json.dumps(dict(text_relocations_equal=same)))
 if same:
  candidate=(T/'effective110/lift_overlay.c') if n=='lift_overlay' else R/'runtime/switch/source'/(n+'.c')
  run([cc,'-I'+str(R/'runtime/switch/source'),'-I'+str(P),*f,*(['-DLIFT_HLE_OBSERVER=1'] if n=='lift_dispatch' else []),'-c',candidate,'-o',O/(n+'.o')],n+'-candidate')
recipe=json.loads(Path('/home/icasula/e2-t1257-profiler107/out/t1257/recipe.json').read_text());af=recipe['compile_adapter'];af=['-I'+str(P)]+af[1:af.index('-c')]
core=['-O2','-g','-Wall','-Wextra','-Werror','-DPF_DEPTH=512','-DPF_RECORDS=8192','-I'+str(P),'-march=armv8-a','-mtp=soft','-fPIE','-D__SWITCH__']
lib=O/'library';lib.mkdir(exist_ok=True)
for n in ['profiler.c','capture.c','switch_capture.c','bridge.S']:
 flags=af if n=='switch_capture.c' else core
 run([cc,*flags,'-c',P/n,'-o',lib/(n+'.o')],n+'-switch')
run([cc.replace('gcc','ar'),'rcs',O/'libguest_profiler_switch.a',*[lib/(n+'.o') for n in ['profiler.c','capture.c','switch_capture.c','bridge.S']]],'archive')
(O/'switch-commands.json').write_text(json.dumps(commands,indent=2))

# Rebuild both changed profiler control units against their original header.
control=O/'control';control.mkdir(exist_ok=True)
for n in ['profiler.c','profiler.h','switch_capture.c','capture.h']:
 (control/n).write_bytes(subprocess.check_output(['git','-C',str(R),'show','1ae145519:runtime/switch/profiler/'+n]))
for n,flags in [('profiler.c',core),('switch_capture.c',af)]:
 run([cc,'-I'+str(control),*flags,'-c',control/n,'-o',control/(n+'.o')],n+'-control')
 ref=Path('/home/icasula/e1-t1281-transfer/out/t1281/library')/(n+'.o')
 assert dis(ref)==dis(control/(n+'.o')),n+' effective 110 control mismatch'
 print(n,'110 control text and relocations PASS',flush=True)
(O/'switch-commands.json').write_text(json.dumps(commands,indent=2))

assert dis(lib/'bridge.S.o')==dis(Path('/home/icasula/e1-t1281-transfer/out/t1281/library/bridge.S.o'))
print('bridge-110-control PASS',flush=True)
