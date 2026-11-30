from pathlib import Path
import argparse,subprocess,hashlib,json,os,time,shutil
p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--thor',action='store_true');p.add_argument('--timing',action='store_true');p.add_argument('--aa',action='store_true');p.add_argument('--gate',action='store_true');a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False);b=a.build.resolve();elf=b/'replay.elf';sha=hashlib.sha256(elf.read_bytes()).hexdigest();rows=[]
if a.thor:
 adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
 def call(args):return subprocess.check_output(adb+args,text=True,timeout=30).strip()
 pre=call(['shell','ps -A; getprop ro.product.model; uname -a; cat /proc/cpuinfo; cat /sys/class/power_supply/battery/temp'])
 (O/'preflight.log').write_text(pre)
 assert not any('lift-host' in l or 't1192-replay' in l for l in pre.splitlines())
 remote='/data/local/tmp/me1-bank/t1192-'+O.name
 call(['shell','mkdir '+remote]);shutil.copyfile(elf,O/'t1192-replay')
 transfer=Path('/mnt/v/masseffect/me1-sw2/out/t1192/transfers')/O.name;transfer.mkdir(parents=True,exist_ok=False);shutil.copyfile(elf,transfer/'t1192-replay');win='V:/masseffect/me1-sw2/out/t1192/transfers/'+O.name+'/t1192-replay';call(['push',win,remote+'/t1192-replay']);call(['shell','chmod 755 '+remote+'/t1192-replay'])
 assert call(['shell','sha256sum '+remote+'/t1192-replay']).split()[0]==sha
for mode,enabled,disable in [(0,1,False),(1,1,False),(2,1,False),(2,1,True),(0,0,False)]:
 name='mode%d-enabled%d%s'%(mode,enabled,'-no-rcpc' if disable else '')
 args=[str(mode),str(enabled)]+([('gate' if a.gate else 'aa' if a.aa else 'timing')] if a.timing and mode==0 and enabled else [])
 if a.thor:cmd=adb+['shell',('T1190_DISABLE_RCPC=1 ' if disable else '')+remote+'/t1192-replay '+' '.join(args)]
 else:cmd=['/usr/bin/qemu-aarch64-static','-cpu','max',str(elf),*args]
 env=dict(os.environ)
 if disable:env['T1190_DISABLE_RCPC']='1'
 start=time.time();v=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=240,env=env);(O/(name+'.log')).write_text(v.stdout);assert v.returncode==0,v.stdout
 assert 'PASS cases=8192 exact_production_cases=8192' in v.stdout,v.stdout
 if enabled:assert 'instructions=110/110' in v.stdout
 if disable:assert 'rcpc=0' in v.stdout
 rows.append(dict(name=name,command=cmd,returncode=v.returncode,seconds=time.time()-start));print(name,'PASS',flush=True)
(O/'result.json').write_text(json.dumps(dict(status='PASS',platform='Thor' if a.thor else 'QEMU',elf_sha256=sha,runs=rows,limits=['Synthetic bounded states,not captured guest inputs.','Inline ARM64 accesses and reference assembly are opaque to sanitizers.','No race freedom or unaligned non-tearing claim.','Local timer overhead is included;no game or FPS inference.']),indent=2))
