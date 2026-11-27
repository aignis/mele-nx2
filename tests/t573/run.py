#!/usr/bin/env python3
"""PC Vulkan correctness and isolated Switch probe builds (no FTP)."""
from pathlib import Path
import subprocess,os,sys,json,shutil,re,hashlib
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
probe=r/'tools/external-host-probe';commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip()
def execute(command,log,cwd=None,env=None):
    with log.open('w') as f:p=subprocess.run(command,cwd=cwd,env=env,stdout=f,stderr=f,timeout=180)
    assert p.returncode==0,(p.returncode,str(log))
    return log.read_text()
headers='/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include'
c=['gcc','-std=gnu11','-Wall','-Wextra','-Werror','-I'+headers,'-DPROBE_BUILD_ID='+commit,str(probe/'source/main.c'),'-lvulkan','-o',str(out/'probe-pc')]
execute(c,out/'pc-build.log')
layer=Path('/home/icasula/e3-t507-tools/root/usr');assert (layer/'lib/x86_64-linux-gnu/libVkLayer_khronos_validation.so').exists()
e=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH=str(layer/'share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(layer/'lib/x86_64-linux-gnu'))
log=execute([str(out/'probe-pc')],out/'pc.log',env=e)
assert 'RESULT pass=1' in log and 'VUID-' not in log and 'Validation Error' not in log
cases=re.findall(r'CASE id=(\d) writer=(\w+) reader=(\w+) sample=(\d).*mismatches=(\d+)',log)
assert len(cases)==8 and all(x[-1]=='0' for x in cases)
assert {(int(x[0]),int(x[3])) for x in cases}=={(c,s) for c in range(4) for s in range(2)}
summary={'commit':commit,'pc_bytes':16*1024*1024,'cases':cases,'pc_alias_discrimination':'NO' if 'equal=1' in log else 'possible','pc_platform_cache_control':'unsupported; Vulkan maintenance only','switch':{}}
for name,clean in [('switch-vulkan',0),('switch-clean',1)]:
    tree=out/name;shutil.copytree(probe,tree)
    env=dict(os.environ,DEVKITPRO='/opt/devkitpro');env['PATH']='/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:'+env['PATH']
    execute(['make','-B','-j2','PROBE_BUILD_ID='+commit,'DEFINES=-DPROBE_PLATFORM_CLEAN='+str(clean)],out/(name+'.log'),cwd=tree,env=env)
    summary['switch'][name]={'compile':'PASS','physical':'NOT TESTED','sha256':hashlib.sha256((tree/'external-host-probe.nro').read_bytes()).hexdigest()}
(out/'environment.json').write_text(json.dumps({k:e[k] for k in ['VK_DRIVER_FILES','VK_INSTANCE_LAYERS','VK_LAYER_PATH','LD_LIBRARY_PATH']},indent=2))
(out/'result.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
