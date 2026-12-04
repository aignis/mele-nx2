from pathlib import Path
import json,shutil,hashlib,subprocess
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3359';A=R/'out/t2555-thor-c-emitter/run-0-off';base=R/'out/t2592-thor-01';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs={n:sha(A/n)for n in ['run.py','launch.py','collect.py','measure.py','analyze.py']}
for i in range(16):
 mode='on' if i%2 else 'off';d=O/('pair-'+str(i)+'-'+mode);d.mkdir(exist_ok=True);rel=d.relative_to(R/'out').as_posix();binary=O/'thor.elf'if mode=='on'else base/'thor.elf';h=sha(binary)
 for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py']:shutil.copyfile(A/n,d/n)
 shutil.copyfile((O if mode=='on'else base)/'thor-manifest.json',d/'thor-manifest.json')
 # Guest-thread layout is frozen, and native mode is the historical Thor control.
 names=['g_threads','vo_flips']+(['coop_wait_enabled','native_enabled','lift_coop_parks','lift_coop_skips','lift_coop_idle','lift_thread_switches']if mode=='on'else [])
 nm=subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm',binary.as_posix().replace('V:','/mnt/v')],text=True)
 symbols={l.split()[-1]:int(l.split()[0],16)for l in nm.splitlines()if len(l.split())==3};(d/'symbols.json').write_text(json.dumps({n:symbols[n]for n in names}))
 for n in ['launch.py','run.py','collect.py','measure.py']:
  s=(A/n).read_text().replace('t2555-thor-c-emitter/run-0-off',rel).replace('38577a8c74ef6613fb7334f01975ecfed63d6e757c387797f0611aafdad52375',h)
  if n=='launch.py':s=s.replace("env['ME1_NATIVE_THREADS']='1';", "env['ME1_NATIVE_THREADS']='1';env['ME1_COOP_SEMA_PARK']='"+str(int(mode=='on'))+"';")
  if n=='measure.py':
   s=s.replace("a=[(syms['vo_flips'],8),(syms['t2548_enabled'],4)]", "a=[(syms['vo_flips'],8)]+[(v,4 if k in ['coop_wait_enabled','native_enabled','lift_thread_switches']else 8)for k,v in syms.items()if k not in ['g_threads','vo_flips']]")
   s=s.replace("assert int.from_bytes(m[syms['t2548_enabled']],'little')==0;", '')
   s=s.replace('rec=dict(label=label,', "extra={k:int.from_bytes(m[v],'little')for k,v in syms.items()if k not in ['g_threads','vo_flips']}\n "+("assert extra['coop_wait_enabled']==1 and extra['native_enabled']==1\n "if mode=='on'else '')+"rec=dict(variant=extra,label=label,")
   s=s.replace('while time.monotonic()<deadline:time.sleep(min(1,deadline-time.monotonic()))', "while time.monotonic()<deadline:\n   text=shell('for p in /sys/devices/system/cpu/cpufreq/policy*; do echo CPU:$p; cat $p/scaling_cur_freq; done; for p in /sys/class/thermal/thermal_zone*; do echo THERMAL:$p; cat $p/temp; done')\n   with (O/'clocks.jsonl').open('a')as f:f.write(json.dumps(dict(monotonic=time.monotonic(),observed=text))+'\\n')\n   time.sleep(min(2,max(0,deadline-time.monotonic())))")
  compile(s,str(d/n),'exec');(d/n).write_text(s)
(O/'thor-template-inputs.json').write_text(json.dumps(dict(templates=inputs,native_mode=1,reason='Preserve actual historical Thor base mode. Cooperative path separately gated in QEMU; native measurement exercises per-ID conditions, not fiber parks.',pairs=8),indent=2));print('PREPARED 8 PAIRS; native_threads=1 unchanged')
