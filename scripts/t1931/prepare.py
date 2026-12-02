"""Prepare Linux providers only; corpus selection comes exclusively from T1921."""
from pathlib import Path
import subprocess, json, hashlib, shlex, sys, shutil
R=Path('/mnt/v/masseffect/me1-sw2'); W=Path('/mnt/v/masseffect/wt-e1-native-compose')
S=Path('/home/icasula/e2-t1178-hle-thor'); T=Path('/tmp/me1-build/t1931'); O=R/'out/t1931-thor133'; F=W/'scripts/t1931/frozen'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
T.mkdir(parents=True,exist_ok=True); O.mkdir(parents=True,exist_ok=True); F.mkdir(parents=True,exist_ok=True)
def run(c,**kw): return subprocess.check_output(c, text=True,stderr=subprocess.STDOUT,**kw)
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
inv=R/'out/night-20261201/T1921-Thor133/inputs133.json'; rows=json.loads(inv.read_text()); corpus=[x for x in rows if x['classification'].startswith('CORPUS_')]
assert len(corpus)==466 and len({x['name'] for x in corpus})==466
for x in corpus: assert sha(x['baseline133']['path'])==x['baseline133']['sha256'],x['name']
(O/'corpus.json').write_text(json.dumps(corpus,indent=2)+'\n')
# Independently specified provider roles, never read a historical link command.
names='main lift_sync lift_dispatch lift_videoout lift_equeue lift_pm4_queue lift_dispatch_support lift_cpu_fault lift_placeholders lift_guest_arena lift_hle_platform guest_call guest_context guest_context_asm dispatch_guest sw_trampoline lift_fast_libc bink_yield oodle_hle sw_libc_shims sw_libm_shims sw_heapwatch lift_threads lift_2c0 lift_spin_yield sw_threads_asm sw_gnm_driver lift_hle_io lift_rumble lift_heap lift_heap_core lift_hle_oodle ooz_glue'.split()
cap=T/'capture.py';cap.write_text('import sys,json\nfrom pathlib import Path\nwith Path("/tmp/me1-build/t1931/commands.jsonl").open("a") as f:f.write(json.dumps(sys.argv[1:])+"\\n")\n')
(T/'commands.jsonl').write_text('')
cmd=['make','-B','-f','Makefile','ROOT='+str(S),'ARTIFACT_ROOT='+str(R),'BUILD='+str(T/'providers'),'IO_HLE=1','HEAP=1','OODLE=1','HOST_ROOT=/data/local/tmp/me1-bank/game','CC=python3 '+str(cap)+' aarch64-linux-gnu-gcc','DKA_CXX=python3 '+str(cap)+' /opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++']+[str(T/'providers'/(n+'.o')) for n in names]
p=subprocess.run(cmd,cwd=S/'runtime/host',capture_output=True,text=True);(O/'prepare.log').write_text(p.stdout+p.stderr); assert p.returncode==0,(p.stdout+p.stderr)[-2500:]
commands=[json.loads(l) for l in (T/'commands.jsonl').read_text().splitlines()]
assert len(commands)==len(names),(len(commands),len(names))
# Bind the proven T1926 source rather than the historical Linux IO source.
for c in commands:
 src=Path(c[c.index('-c')+1]); obj=Path(c[c.index('-o')+1])
 if obj.name=='lift_hle_io.o': c[c.index('-c')+1]='/home/icasula/e2-t72-all-in-one/runtime/switch/source/lift_hle_io.c'
 # Pinned Android resource spelling resolver from the already exercised Linux adapter.
 if obj.name=='sw_libc_shims.o':
  text=src.read_text(); prior=(S/'out/t1178/build-case/control/sw_libc_shims.c').read_text(); start=text.index('#define SH_PATH_MAX');end=text.index('/* ---- Fios2 files:',start); a=prior.index('#define SH_PATH_MAX');b=prior.index('/* ---- Fios2 files:',a)
  text=text[:start]+prior[a:b]+text[end:]
  # Isolate all guest savedata paths from the control game and its existing saves.
  text=text.replace('const char *root = host_game_root(ME1_HOST_ROOT);','const char *root = host_game_root(ME1_HOST_ROOT);\n    if (!strncmp(p,"/savedata0",10) && (p[10]==0 || p[10]==\'/\')) { extern const char *t1931_savedata_root(void); root=t1931_savedata_root(); p+=10; }')
  marker='    if (str_pref(name, "sceSaveData")) {'
  inject='    { extern int t1931_save_hle(const char *,const uint64_t *,uint8_t *,uint64_t,uint64_t *); uint64_t sr; if(t1931_save_hle(name,a,guest,GUEST_SIZE,&sr)) return sr; }\n'
  if inject not in text: text=text.replace(marker,inject+marker)
  src.write_text(text)
 # Snapshot every compiled non-system input, then commit before compilation.
 depcmd=c[:]; i=depcmd.index('-c'); depcmd[i]='-MM'; j=depcmd.index('-o'); del depcmd[j:j+2]
 dep=run(depcmd,cwd=S/'runtime/host').replace('\\\n',' ').split(':',1)[1]
 files=[(Path(p) if Path(p).is_absolute() else S/'runtime/host'/p).resolve() for p in shlex.split(dep)]; binds=[]
 for pth in files:
  rel='scripts/t1931/frozen/'+str(pth).lstrip('/'); dest=W/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(pth.read_bytes()); binds.append({'git_path':rel,'local_path':str(pth),'sha256':sha(pth)})
 pth=Path(c[c.index('-c')+1]); c[c.index('-c')+1]=str((pth if pth.is_absolute() else S/'runtime/host'/pth).resolve())
 (O/(obj.stem+'-plan.json')).write_text(json.dumps({'command':c,'inputs':binds,'source':c[c.index('-c')+1]},indent=2)+'\n')
meta={'task':'T1931','source_repo':str(S),'source_commit':run(['git','-C',str(S),'rev-parse','HEAD']).strip(),'tree':run(['git','-C',str(S),'status','--porcelain']),'remote':run(['git','-C',str(S),'ls-remote','origin','refs/heads/e2/t1178-hle-thor']),'corpus_inventory_sha256':sha(inv),'provider_names':names,'make_command':cmd,'disk':run(['df','-h','/','/mnt/c','/mnt/v'])}
(O/'prepare.json').write_text(json.dumps(meta,indent=2)+'\n');print('Prepared',len(commands),'host providers; exact corpus',len(corpus))
