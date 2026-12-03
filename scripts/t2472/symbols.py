import subprocess,json,pathlib
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2472');N='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm';data={}
for label in ['baseline','candidate']:
 p=str(O/(label+'-lift_threads.o'));lines=subprocess.check_output([N,'-S',p],text=True).splitlines();data[label]={}
 for line in lines:
  x=line.split()
  if len(x)==4 and x[3] in ['sema_changed','sema_cond_ready']:data[label][x[3]]=int(x[1],16)
 data[label]['undefined']=sorted(subprocess.check_output([N,'-u',p],text=True).splitlines())
 data[label]['exports']=sorted(' '.join(x.split()[-2:]) for x in subprocess.check_output([N,'-g','--defined-only',p],text=True).splitlines())
assert data['baseline']['undefined']==data['candidate']['undefined']
assert data['baseline']['exports']==data['candidate']['exports']
delta=sum(data['candidate'][k]-data['baseline'][k] for k in ['sema_changed','sema_cond_ready']);assert delta==4088
(O/'switch-symbols.json').write_text(json.dumps(dict(data=data,added_static_bytes=delta,externally_visible_ABI_unchanged=True),indent=2));print('PASS unchanged exports/undefined; static storage delta',delta)
