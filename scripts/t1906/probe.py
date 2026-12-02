"""Read-only Thor access/identity gate. Does not launch or sample a guest."""
import argparse, datetime, hashlib, json, pathlib, subprocess
p=argparse.ArgumentParser(); p.add_argument('--root',type=pathlib.Path,required=True); p.add_argument('--out',type=pathlib.Path,required=True); a=p.parse_args()
adb=pathlib.Path('C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe')
def call(args):
 r=subprocess.run([str(adb),*args],capture_output=True,text=True,timeout=30)
 return dict(args=args,rc=r.returncode,stdout=r.stdout,stderr=r.stderr)
commands=[['devices','-l'],['-s','ff1a3e43','shell','uname -a; ps -A | grep lift-host; ls /data/local/tmp; ls /data/local/tmp/me1-bank/lift-host*; find /data/local/tmp -maxdepth 2 -type f -name "*133*"; sha256sum /data/local/tmp/me1-bank/lift-host-t1178-case-control /data/local/tmp/me1-bank/guest_image.bin']]
paths=['out/t1178-hle-thor-series04/preregistration.json','out/t1178-hle-thor-series04/sources/run.py','out/t1178-hle-thor-series04/sources/build_thor.py','out/night-20261201/cpu-active-recipe.json','out/133-savedata-names-prepared/receipt.json','tools/send_pad_input.py']
pins={n:hashlib.sha256((a.root/n).read_bytes()).hexdigest() for n in paths}
pr=json.loads((a.root/paths[0]).read_text())
report=dict(task='T1906',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='BLOCKED_IDENTITY_AND_INPUT',read_only=True,commands=[call(c) for c in commands],pins=pins,historical_control=pr['variants']['control'],historical_environment=pr['environment'],scope133={k:'NOT_TESTED_IDENTITY_GATE_BLOCKED' for k in ['boot','menu','load','Normandy']},blockers=['No certified Thor adaptation of current133 located in deployed bank; historical T1178 control is explicitly84, not133. Filename search alone does not establish identity of all device files.','Located input writer tools/send_pad_input.py requires QEMU GDB stub; existing native Thor runner has no such endpoint or input injection step. Android input is not evidence of guest input.'],next_required='Provide existing current133 native adaptation manifest/binary and established native guest input path; no new bank constructed.',launches=0,sampling=False,comparisons=False)
observed=report['commands'][1]['stdout']; report['historical_remote_hash_matches']=pr['variants']['control']['sha256'] in observed
assert report['commands'][0]['rc']==0 and 'AYN_Thor' in report['commands'][0]['stdout']
assert report['historical_remote_hash_matches']
a.out.mkdir(parents=True,exist_ok=True); (a.out/'scope.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'], 'historical remote hash verified;133 not launched')
