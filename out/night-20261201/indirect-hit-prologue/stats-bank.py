from pathlib import Path
import subprocess,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-hit-prologue';Q=R/'out/night-20261201/quota-native';B=R/'out/night-20261201/indirect-counter';H=Path('/home/icasula/e1-t1446-terminal-runtime/runtime/bare');S=H.parent/'switch/source';T=Path('/tmp/me1-build/t1865')
j=json.loads((O/'bank-results.json').read_text());base=['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-pthread','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_INDIRECT_CACHE','-DLIFT_INDIRECT_PACKED_CACHE=1','-DLIFT_INDIRECT_STATS','-I'+str(S),'-I'+str(H),'-I'+str(O),'-I'+str(Q),'-I'+str(R/'out/night-20261201/immutable-fastpath')]
for mode in ['OFF','ON']:
 n='stats-'+mode;commands=[('build-'+n,[*base,'-DLIFT_INDIRECT_HIT_PROLOGUE='+str(int(mode=='ON')),Q/'candidate.c',H/'guest_context.c',Q/'context.S',B/'cache-fixture.S',O/'candidate.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',T/n]),(n,['qemu-aarch64-static','-cpu','max',T/n])]
 for name,cmd in commands:
  cmd=list(map(str,cmd));p=subprocess.run(cmd,capture_output=True,text=True,cwd=T,timeout=90);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-1000:]);j['tests'].append({'name':name,'rc':p.returncode,'command':cmd,'expected':0});print(name,'PASS',flush=True)
(O/'bank-results.json').write_text(json.dumps(j,indent=2)+'\n')
