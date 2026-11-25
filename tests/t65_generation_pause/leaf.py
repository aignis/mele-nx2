from pathlib import Path
import subprocess,json,os,re,hashlib,sys
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=False);rows=[];imports='/home/icasula/e1-t40-game/artifacts/out/codex-imports/final';env={**os.environ,'DEVKITPRO':'/opt/devkitpro','PATH':'/opt/devkitpro/devkitA64/bin:'+os.environ['PATH']}
for target in ['host','switch']:
 work=out/('build-runtime-lift' if target=='switch' else 'host');work.mkdir()
 names=['lift_generation_pause','lift_sync','lift_dispatch','lift_threads','sw_libc_shims',('runtime_lift' if target=='switch' else 'main')]
 if target=='host':cmd=['make','-B','-C',str(r/'runtime/host'),'BUILD='+str(work),'GUEST_GENERATION_PAUSE=1','ARTIFACT_ROOT=/home/icasula/e1-t40-game/artifacts',*[str(work/(n+'.o')) for n in names]]
 else:cmd=['make','-B','-f',str(r/'runtime/switch/Makefile.runtime-lift'),'TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'DEPSDIR='+str(work),'GUEST_GENERATION_PAUSE=1','ME1_NATIVE_2CORE=1','INCLUDE=-I'+imports+' -I/opt/devkitpro/libnx/include -I/opt/devkitpro/libounce/include -I/opt/devkitpro/portlibs/switch2/include',*[n+'.o' for n in names]]
 p=subprocess.run(cmd,cwd=work,env=env,capture_output=True,text=True,timeout=120);(out/(target+'.log')).write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr[-4000:]
 objects=[]
 for n in names:
  obj=work/(n+'.o');dis=subprocess.check_output([('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-' if target=='switch' else 'aarch64-linux-gnu-')+'objdump','-d',str(obj)],text=True);(work/(n+'.dis')).write_text(dis)
  forbidden={k:len(re.findall(r'\b'+k+r'\b',dis,re.I)) for k in ['axflag','xaflag','gcspr_el0','tpidr2_el0']}
  if target=='switch':forbidden['cntvct_el0']=len(re.findall(r'\bcntvct_el0\b',dis,re.I));forbidden['mrs_tpidr_el0']=len(re.findall(r'\bmrs\s+[^,]+,\s*tpidr_el0\b',dis,re.I))
  assert not any(forbidden.values()),(n,forbidden)
  objects.append(dict(name=n,sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),forbidden=forbidden))
 rows.append(dict(target=target,command=cmd,rc=p.returncode,objects=objects));(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(target,'leaf objects',len(objects),'PASS',flush=True)
