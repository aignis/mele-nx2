"""One bounded Thor startup, no sampling or historical A/B policy."""
from pathlib import Path
import subprocess,json,hashlib,time,shlex
R=Path('V:/masseffect/me1-sw2');O=R/'out/t1931-thor133';adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';serial='ff1a3e43'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def call(args):
 p=subprocess.run([adb,'-s',serial,*args],capture_output=True,text=True,timeout=90)
 with (O/'adb.jsonl').open('a') as f:f.write(json.dumps({'args':args,'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr})+'\n')
 assert p.returncode==0,(args,p.stderr)
 return p.stdout.strip()
def shell(s):return call(['shell',s])
m=json.loads((O/'manifest.json').read_text());assert m['status']=='LINKED'
exe=O/'lift-host-thor133';assert sha(exe)==m['binary']['sha256']
assert not shell('ps -A | grep -E "lift-host|pad-input|pad-absent" || true')
image=R/'out/lift/guest_image.bin';image_sha=sha(image);remote_image='/data/local/tmp/me1-bank/guest_image.bin'
assert shell('sha256sum '+remote_image).split()[0]==image_sha
report={'task':'T1931','serial':serial,'binary_sha256':sha(exe),'manifest_sha256':sha(O/'manifest.json'),'guest_image':{'local':str(image),'remote':remote_image,'sha256':image_sha},'device':shell('uname -a; getconf PAGESIZE; df -k /data/local/tmp'),'scope':{'boot_probe_only':True,'sampling':False,'comparisons':False,'renderer':False,'save_load':False}}
remote='/data/local/tmp/me1-t1931-'+str(int(time.time()));shell('mkdir '+remote);call(['push',str(exe),remote+'/lift-host-thor133']);shell('chmod 755 '+remote+'/lift-host-thor133');assert shell('sha256sum '+remote+'/lift-host-thor133').split()[0]==sha(exe)
env={'ME1_ENTRY':'0x80','ME1_GUEST_IMAGE':remote_image,'ME1_NATIVE_THREADS':'1','ME1_YIELD_QUOTA':'4096','ME1_HLE_LIMIT':'0','ME1_STOP_AT_PLACEHOLDER':'1','ME1_HEAP_ALLOC':'1','ME1_RENDER_STATS':'0','ME1_PAD_SCRIPT':'0.3-0.8:0x4010+1.2-1.7:0x2040'}
script='''#!/system/bin/sh
cd DIR || exit 1
exec > runner.log 2>&1
echo $$ > runner.pid
env -i PATH=/system/bin:/system/xbin ENV DIR/lift-host-thor133 > startup.log 2>&1 &
guest_pid=$!
echo "$guest_pid" > guest.pid
( sleep 45; if kill -0 "$guest_pid" 2>/dev/null; then echo watchdog_timeout > stop-reason; kill -KILL "$guest_pid"; fi ) &
watchdog=$!
wait "$guest_pid"
rc=$?
echo "$rc" > returncode
kill "$watchdog" 2>/dev/null
test -f stop-reason || echo exited > stop-reason
touch runner.complete
'''.replace('DIR',remote).replace('ENV',' '.join(k+'='+shlex.quote(v) for k,v in env.items()))
local=O/'run.sh';local.write_bytes(script.encode());call(['push',str(local),remote+'/run.sh']);shell('sh '+remote+'/run.sh')
d=O/'device';d.mkdir(exist_ok=True)
for name in ['startup.log','runner.log','runner.pid','guest.pid','returncode','stop-reason','runner.complete','run.sh']:call(['pull',remote+'/'+name,str(d/name)])
d=O/'device';log=(d/'startup.log').read_text(errors='replace');assert (d/'runner.complete').exists()
report.update(remote=remote,environment=env,returncode=(d/'returncode').read_text().strip(),stop_reason=(d/'stop-reason').read_text().strip(),startup_log_sha256=sha(d/'startup.log'),milestones={s:s in log for s in ['HOST_LINK_OK','HOST_ARENA_MAP rc=0','HOST_IMAGE_LOAD','HOST_PATCH_IMPORTS rc=0','HOST_ENTRY _fn_0x80','PAD_SCRIPT first_read','HOST_ENTRY_DONE','HOST_BLOCK_FAULT','T1931_SAVE_UNAVAILABLE']},claims={'menu':False,'load':False,'Normandy':False,'physical_equivalence':False})
(O/'startup-proof.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report['milestones']),report['returncode'],report['stop_reason'])
