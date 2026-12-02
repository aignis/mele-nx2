"""Bounded hash-gated Thor run, with no synthetic controller input or dialog response."""
from pathlib import Path
import json,hashlib,subprocess,sys,shlex,time,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t1938-thor-savedata';adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';serial='ff1a3e43'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def call(args):
 p=subprocess.run([adb,'-s',serial,*args],capture_output=True,text=True,timeout=90)
 with (O/'adb.jsonl').open('a') as f:f.write(json.dumps({'args':args,'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr})+'\n')
 assert p.returncode==0,(args,p.stderr)
 return p.stdout.strip()
def shell(s):return call(['shell',s])
m=json.loads((O/'manifest.json').read_text());assert m['task']=='T1938' and m['status']=='LINKED_NOT_RUN';exe=O/Path(m['binary']['path']).name;assert sha(exe)==m['binary']['sha256']
shutil.copyfile(O/'manifest.json',O/'launch-manifest.json')
assert not shell('ps -A | grep -E "lift-host|pad-input|pad-absent" || true')
prior=json.loads((R/'out/t1931-thor133/startup-proof.json').read_text());image=R/'out/lift/guest_image.bin';assert sha(image)==prior['guest_image']['sha256'];assert shell('sha256sum '+prior['guest_image']['remote']).split()[0]==sha(image)
(O/'device-capabilities.txt').write_text(shell('getprop ro.product.model; getprop ro.soc.model; getprop ro.product.cpu.abilist; cat /proc/cpuinfo; ls /data/tombstones 2>&1 || true'))
remote='/data/local/tmp/me1-t1938-'+__import__('uuid').uuid4().hex;shell('mkdir '+remote);target=remote+'/'+exe.name;call(['push',str(exe),target]);shell('chmod 755 '+target);assert shell('sha256sum '+target).split()[0]==sha(exe)
env=dict(prior['environment']);env.pop('ME1_PAD_SCRIPT',None);env.pop('ME1_SAMPLE_MS',None);env['ME1_T1938_RUN_ROOT']=remote;command='env -i PATH=/system/bin:/system/xbin '+' '.join(k+'='+shlex.quote(v) for k,v in env.items())+' '+target
script='''#!/system/bin/sh
cd DIR || exit 1
exec > runner.log 2>&1
echo $$ > runner.pid
COMMAND > startup.log 2>&1 &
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
'''.replace('DIR',remote).replace('COMMAND',command)
local=O/'run.sh';local.write_bytes(script.encode());call(['push',str(local),remote+'/run.sh']);shell('sh '+remote+'/run.sh');d=O/'device';d.mkdir(exist_ok=True)
for name in ['startup.log','runner.log','runner.pid','guest.pid','returncode','stop-reason','runner.complete']:call(['pull',remote+'/'+name,str(d/name)])
log=(d/'startup.log').read_text(errors='replace');assert (d/'runner.complete').exists()
p={'task':'T1938','serial':serial,'binary_sha256':sha(exe),'launch_manifest_sha256':sha(O/'launch-manifest.json'),'environment':env,'guest_image':prior['guest_image'],'remote':remote,'returncode':(d/'returncode').read_text().strip(),'stop_reason':(d/'stop-reason').read_text().strip(),'startup_log_sha256':sha(d/'startup.log'),'device_capabilities_sha256':sha(O/'device-capabilities.txt'),'fatal_lines':[l for l in log.splitlines() if l.startswith(('T1935_FATAL','HOST_BLOCK_FAULT'))],'capability_lines':[l for l in log.splitlines() if l.startswith('T1935_CAPS')],'savedata_lines':[l for l in log.splitlines() if l.startswith('T1938_ROOTS') or (l.startswith('T1938_HLE') and 'sceSaveData' in l)],'pad_lines':[l for l in log.splitlines() if l.startswith('T1938_PAD_BUFFER') or (l.startswith('T1938_HLE') and 'scePad' in l)],'claims':{'menu':False,'save_load':False,'Normandy':False},'scope':'45s CPU/HLE run; fresh isolated saves, neutral input, external dialog response only; no sampling or renderer'}
(O/'startup-proof.json').write_text(json.dumps(p,indent=2)+'\n');print(json.dumps(p['fatal_lines']),p['returncode'],p['stop_reason'])
