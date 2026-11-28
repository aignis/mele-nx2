from pathlib import Path
import os,sys,subprocess,json,hashlib
r=Path(__file__).resolve().parents[2];exe=r/'out/t73/pc-current/replay';o=r/'out/t73/replays';o.mkdir(parents=True,exist_ok=True)
manifest=Path('/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
case=sys.argv[1];d=o/case;d.mkdir(exist_ok=False);(d/'userdata').mkdir()
env=os.environ.copy()
for key in list(env):
 if key.startswith(('ME1_','T8_','T235_','T413_','LP_','VK_')) or key=='LD_PRELOAD':env.pop(key)
env.update(VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',ME1_FPS_HUD='0',ME1_T8_CACHE_DIR=str(d/'cache'),XDG_DATA_HOME=str(d/'userdata'))
if case.startswith('hit'):env['ME1_T8_SHADER_PACKAGE']=str(o/('package-explicit' if 'explicit' in case else 'package-valid'))
elif case.startswith('reject'):env['ME1_T8_SHADER_PACKAGE']=str(o/('package-explicit-reject' if 'explicit' in case else 'package-reject'))
else:env['ME1_T8_SHADER_PACKAGE']=str(o/'absent')
command=[str(exe),str(manifest),'0x56420000']
if len(sys.argv)>2 and sys.argv[2]=='gdb':command=['gdb','-batch','-ex','handle SIGSEGV stop print nopass','-ex','run','-ex','thread apply all bt','--args',*command]
with (d/'run.log').open('w') as f:p=subprocess.run(['xvfb-run','-a','-s','-screen 0 1920x1080x24',*command],cwd=d,env=env,stdout=f,stderr=f,timeout=600)
log=(d/'run.log').read_text(errors='replace')
result=dict(case=case,debugger=len(sys.argv)>2,rc=p.returncode,binary=str(exe),binary_sha256=sha(exe),manifest_sha256=sha(manifest),translations=log.count('T235_TRANSLATE'),reuse=log.count('T235_SPECIALIZATION exact_hit'),package_events=[x for x in log.splitlines() if 'T235_PACKAGE' in x],images={x.name:dict(bytes=x.stat().st_size,sha256=sha(x)) for x in sorted(d.glob('*.rgba'))})
(d/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert p.returncode==0
