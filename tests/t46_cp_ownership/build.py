#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,sys,os,subprocess,shutil,hashlib,threading
project=Path(__file__).resolve().parents[2]
root=Path(sys.argv[1]).resolve();resume='--resume' in sys.argv;assert root.is_relative_to(Path('/home/icasula')) and (not root.exists() or resume);root.mkdir(exist_ok=resume)
old=Path('/home/icasula/e3-t37-readback-20261125b');up=Path('/home/icasula/e3-t5-f952-20261123/upstream');build=up.parent/'build'
env=dict(os.environ,T8_OVERLAY_ROOT=str(root),TMPDIR=str(root),T8_DRAIN_OVERLAY_INPUT=str(project/'scripts/t8_drain_overlay.py'),T8_DRAIN_LIBRARY='/home/icasula/e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a')
cached=json.loads((root/'commands.json').read_text()) if resume else []
initial={}
for row in cached:
 c=row['command']
 if row['exit']==0 and '-c' in c and '-o' in c:
  src=Path(c[c.index('-c')+1]);obj=Path(c[c.index('-o')+1])
  if src.exists() and obj.exists() and src.stat().st_mtime_ns<=obj.stat().st_mtime_ns:initial[str(src)]=hashlib.sha256(src.read_bytes()).hexdigest()
def headers():
 return hashlib.sha256(b''.join(str(p.relative_to(root/'pc-inc')).encode()+p.read_bytes() for p in sorted((root/'pc-inc').rglob('*')) if p.is_file())).hexdigest()
initial_headers=headers() if resume else None
commands=[];lock=threading.Lock()
def run(cmd,label,cwd=None,extra=None,expected=0,timeout=600):
 cmd=list(map(str,cmd))
 if resume and '-c' in cmd and '-o' in cmd:
  source=Path(cmd[cmd.index('-c')+1]);obj=Path(cmd[cmd.index('-o')+1])
  previous=next((x for x in cached if x['command']==cmd and x['exit']==0),None)
  if previous and obj.exists() and initial.get(str(source))==hashlib.sha256(source.read_bytes()).hexdigest() and headers()==initial_headers:
   commands.append(dict(previous,cached=True));print(label,'cached',flush=True);return (root/(label+'.log')).read_text()
 e=dict(env);e.update(extra or {});p=subprocess.run(cmd,cwd=cwd,env=e,capture_output=True,text=True,timeout=timeout)
 (root/(label+'.log')).write_text(p.stdout+p.stderr)
 with lock:
  commands.append(dict(label=label,command=cmd,cwd=str(cwd),extra=extra,exit=p.returncode));(root/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 print(label,p.returncode,flush=True);assert p.returncode==expected,(label,(p.stdout+p.stderr)[-2400:]);return p.stdout+p.stderr
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
run(['/usr/bin/python3',project/'scripts/t8_prepare_overlay.py'],'overlay')
inc=root/'pc-inc';shutil.copytree(old/'pc-inc',inc,dirs_exist_ok=resume)
for rel in ['t8_cp_guest_write.h','video_core/amdgpu/pm4_cmds.h','video_core/amdgpu/liverpool.h']:
 (inc/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(root/'include'/rel,inc/rel)
# Keep T37's test-only member entry for its existing bank. No class layout changes.
p=root/'src/video_core/buffer_cache/buffer_cache.cpp';p.write_text(p.read_text()+'\n#ifdef T37_READBACK_TEST\nvoid VideoCore::BufferCache::T37Download(VAddr a,u32 n){auto& b=slot_buffers[FindBuffer(a,n)];DownloadBufferMemory<true>(b,a,n); }\n#endif\n')
prior=json.loads((old/'commands.json').read_text())
compile=next(x['command'] for x in prior if '-c' in x['command'] and x['command'][-1]==str(old/'native/bank.o'))
flags=compile[:compile.index('-c')];flags[1:1]=['-DT46_CP_TEST','-I'+str(inc),'-I'+str(project/'renderer/switch_videocore/abi')]
run([*flags,'-c',project/'tests/t46_cp_ownership/bank.cpp','-o',root/'bank.o'],'bank-compile')
run([*flags,'-c',project/'tests/t46_cp_ownership/hooks.cpp','-o',root/'hooks.o'],'hooks-compile')
variants={}
for mode,defines in [('fixed',[]),('negative',['-DT46_CP_NEGATIVE']),('order-negative',['-DT46_SKIP_COMPLETION_WAIT']),('cache-negative',['-DT46_LATE_INVALIDATION'])]:
 objs={}
 for name,source in [('liverpool',root/'src/video_core/amdgpu/liverpool.cpp'),('buffer',root/'src/video_core/buffer_cache/buffer_cache.cpp')]:
  obj=root/(mode+'-'+name+'.o');run([*flags,*defines,'-c',source,'-o',obj],mode+'-'+name);objs[name]=obj
 link=next(x for x in prior if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(old/'native/fixed-bank'))
 repl={str(old/'native/bank.o'):str(root/'bank.o'),str(old/'native/liverpool.o'):str(objs['liverpool']),str(old/'native/buffer.o'):str(objs['buffer'])}
 cmd=[repl.get(x,x) for x in link['command']];cmd[cmd.index('-o')+1]=str(root/('bank-'+mode));cmd.append(str(root/'hooks.o'));run(cmd,'link-'+mode,cwd=build);variants[mode]=dict(binary=str(root/('bank-'+mode)),objects={k:str(v) for k,v in objs.items()})
results=[]
positive=['eop-cached','eop32','eop64','eop-clock','eop-perf','eos32','eos-gds','occlusion','release32','release64','release-clock','release-perf','release-gds','gfx-write','asc-write','ce-dump','sem-increment','sem-write','sem-wait','read-pointer','host-fill','host-copy']
cases=[('eop-cached','negative','cache-negative',42)]+[(x,'fixed','fixed',0) for x in positive]+[(x,'negative','negative',42) for x in ['eop64','eos32','occlusion','release64','gfx-write','asc-write','ce-dump','sem-increment','sem-wait','read-pointer','host-fill','host-copy']]+[(x,mode,'order-negative' if mode=='gate-negative' else 'fixed',42 if mode=='gate-negative' else 0) for x in ['eop64','eop-irq-only','release64','eos32','occlusion'] for mode in ['gate','gate-negative']]
for kind,mode,binary,expected in cases:
 label=kind+'-'+mode;rd=root/label;rd.mkdir(exist_ok=resume);(rd/'user-data').mkdir(exist_ok=resume)
 log=run(['/usr/bin/xvfb-run','-a','-e',rd/'xvfb.log',variants[binary]['binary'],kind,mode],label,cwd=rd,extra=dict(SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data')),expected=expected,timeout=45)
 results.append(dict(readbacks_mode='Precise' if kind=='eop-cached' else 'default Disabled',case=kind,mode=mode,exit=expected,binary_sha256=sha(Path(variants[binary]['binary'])),final_sha256=sha(rd/'final.bin') if (rd/'final.bin').exists() else None,expected_sha256=sha(rd/'expected.bin') if (rd/'expected.bin').exists() else None))
 (root/'results.json').write_text(json.dumps(results,indent=2)+'\n')
# Existing T37 ownership and content controls with the fixed CP objects.
for label,main,memory,mode in [('t37-control',old/'native/bank.o',old/'native/memory.o','fixed'),('content-control',old/'native/regressions.o',old/'native/control-memory.o',None)]:
 link=next(x for x in prior if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(old/'native/fixed-bank'))
 repl={str(old/'native/bank.o'):str(main),str(old/'native/memory.o'):str(memory),str(old/'native/liverpool.o'):variants['fixed']['objects']['liverpool'],str(old/'native/buffer.o'):variants['fixed']['objects']['buffer']}
 cmd=[repl.get(x,x) for x in link['command']];cmd[cmd.index('-o')+1]=str(root/label);cmd.append(str(root/'hooks.o'));run(cmd,'link-'+label,cwd=build)
 rd=root/(label+'-run');rd.mkdir(exist_ok=resume);(rd/'user-data').mkdir(exist_ok=resume)
 command=['/usr/bin/xvfb-run','-a',root/label]+(['fixed','sync'] if mode else [])
 run(command,label,cwd=rd,extra=dict(SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data')),timeout=180)
(root/'summary.json').write_text(json.dumps(dict(base='93cc3eb6',variants=variants,cases=results,production_runtime_changed=False),indent=2)+'\n');print('T46_COMPLETE',flush=True)
