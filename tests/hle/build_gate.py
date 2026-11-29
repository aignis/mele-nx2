"""Local A/B CPU-HLE functional executables; T984 harness, identical corpus."""
from pathlib import Path
import json, subprocess, hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1173/gate';O.mkdir(parents=True,exist_ok=True)
prior=json.loads(Path('/home/icasula/e1-t984-object-wakes/out/t984/build.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,log,**kw):
 with (O/log).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True,**kw)
cc=prior['compile'];cc=cc[:cc.index('-c')]
cc=[x for x in cc if not x.startswith('-I')]+['-I'+str(R/x) for x in ['runtime/bare','runtime/switch/source','runtime/host/include','out/codex-imports/final','out/pd3-gen','out/lift-gen']]
record={}
for label in ['control','candidate']:
 out=O/label;out.mkdir(exist_ok=True)
 def source(name):
  if label=='candidate':return (R/name).read_text(encoding='utf-8-sig')
  return subprocess.check_output(['git','show','f3d2e32ab:'+name],cwd=R,text=True).lstrip('\ufeff')
 s=source('runtime/bare/libc_shims.c').replace('extern uint8_t guest[];','extern uint8_t *guest;')
 i=s.index('static int64_t sh_call(uint64_t op, uint64_t *block)');j=s.index('\n}',i)+2
 s=s[:i]+'extern int64_t host_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *block){return host_sh_call(op,block); }'+s[j:]
 for patch in ['host_libc_patch.sed','host_io_patch.sed']:
  s=subprocess.run(['sed','-f',str(R/'runtime/host'/patch)],input=s,text=True,capture_output=True,check=True).stdout
 s=s.replace('cntpct_el0','cntvct_el0');(out/'sw_libc_shims.c').write_text(s)
 (out/'lift_dispatch.c').write_text(source('runtime/switch/source/lift_dispatch.c'))
 run(cc+['-c',str(out/'sw_libc_shims.c'),'-o',str(out/'sw_libc_shims.o')],label+'-libc.log')
 run(cc+['-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-DFAST_HLE=1','-c',str(out/'lift_dispatch.c'),'-o',str(out/'lift_dispatch.o')],label+'-dispatch.log')
 cmd=prior['link'].copy();cmd=[str(out/Path(x).name) if Path(x).name in ['lift_dispatch.o','sw_libc_shims.o'] else x for x in cmd]
 cmd=[('-Wl,-Map='+str(out/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd];cmd[cmd.index('-o')+1]=str(out/'lift-host')
 run(cmd,label+'-link.log')
 record[label]=dict(binary=str(out/'lift-host'),sha256=sha(out/'lift-host'),commands=[cc,cmd])
 print(label,'BUILD PASS',flush=True)
(O/'build.json').write_text(json.dumps(dict(status='PASS',scope='CPU HLE, T984 VC mock harness; not native renderer or CPU timing selection',variants=record),indent=2)+'\n')
