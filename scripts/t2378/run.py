"""Run only after E1 explicitly releases Thor: python scripts/t2378/run.py --thor-released.
Uses existing Thor ADB transport/serial and bounded launch, no game or SD access.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,re,subprocess,shlex,uuid
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2378'
ADB='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';SERIAL='ff1a3e43'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def call(args,timeout=120):
 p=subprocess.run([ADB,'-s',SERIAL,*args],capture_output=True,text=True,timeout=timeout)
 with (O/'adb.jsonl').open('a') as f:f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),args=args,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
 assert p.returncode==0,(args,p.returncode,p.stderr)
 return p.stdout.strip()
def shell(s,timeout=120):return call(['shell',s],timeout)
def analyze(root,m):
 rows=[]
 for mode in ['control','relaxed']:
  for n in range(1,m['rounds_per_variant']+1):
   log=root/f'{mode}-{n}.log';rc=root/f'{mode}-{n}.rc'
   if not log.exists() or not rc.exists():break
   text=log.read_text(errors='replace');main=re.search(r'MINI_NATIVE_MAIN tid=(\d+) enabled=1',text)
   tids=sorted(set(re.findall(r'MINI_NATIVE_MARK tid=(\d+)',text)))
   ok=rc.read_text().strip()=='0' and main and len(tids)==2 and main.group(1) in tids and 'WORKER native begin' in text and 'LIFT_NATIVE_START' in text and 'PASS iterations=200000 failures=0 slot_reused=200000' in text
   rows.append(dict(mode=mode,round=n,status='PASS' if ok else 'FAIL',main_tid=main.group(1) if main else None,tids=tids,returncode=rc.read_text().strip(),completed_iterations=200000 if ok else None,log_sha256=sha(log)))
 counts={mode:sum(x['status']=='PASS' for x in rows if x['mode']==mode) for mode in ['control','relaxed']}
 return dict(task='T2378',status='PASS_NATIVE_SYNTHETIC_STRESS' if all(n==m['rounds_per_variant'] for n in counts.values()) else 'FAIL_OR_INCOMPLETE',passed_rounds=counts,verified_iterations={k:v*200000 for k,v in counts.items()},rows=rows,limits=m['limits'])
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--thor-released',action='store_true',required=True);a=p.parse_args()
 m=json.loads((O/'package.json').read_text());assert m['status']=='PREPARED_NOT_RUN_WAIT_E1_RELEASE'
 assert not (O/'launched.json').exists(),'Collect original run instead of repeating'
 assert shell('uname -m')=='aarch64'
 # Fail closed on existing game/capture processes. Explicit release is required as well.
 processes=shell('ps -A -o PID,NAME,ARGS')
 assert not re.search(r'lift-host|semantic-reader|pad-input|pad-absent|simpleperf|perf record',processes),'Thor still occupied'
 assert shell('command -v timeout')
 remote='/data/local/tmp/me1-t2378-'+uuid.uuid4().hex
 shell('mkdir '+remote)
 for mode in ['control','relaxed']:
  shell('mkdir '+remote+'/'+mode)
  for name in ['mini-publish-relaxed-host','lift/guest_image.bin']:
   local=O/mode/name;assert sha(local)==m['variants'][mode]['artifacts'][name]
   target=remote+'/'+mode+'/'+Path(name).name
   call(['push',str(local),target]);assert shell('sha256sum '+target).split()[0]==sha(local)
  shell('chmod 755 '+remote+'/'+mode+'/mini-publish-relaxed-host')
 script='#!/system/bin/sh\ncd '+remote+' || exit 1\nuname -a > platform.txt\ncat /proc/cpuinfo > cpuinfo.txt\n'
 script+='for mode in control relaxed; do\n i=1\n while [ "$i" -le '+str(m['rounds_per_variant'])+' ]; do\n'
 script+='  env -i PATH=/system/bin:/system/xbin ME1_NATIVE_THREADS=1 timeout -s KILL 60 ./$mode/mini-publish-relaxed-host ./$mode/guest_image.bin > $mode-$i.log 2>&1\n  rc=$?; echo "$rc" > $mode-$i.rc\n  [ "$rc" -eq 0 ] || exit 2\n  grep -q "PASS iterations=200000 failures=0 slot_reused=200000" $mode-$i.log || exit 3\n  grep -q "MINI_NATIVE_MAIN tid=.* enabled=1" $mode-$i.log || exit 4\n  grep -q "LIFT_NATIVE_START" $mode-$i.log || exit 5\n  [ "$(sed -n \'s/.*MINI_NATIVE_MARK tid=\\([0-9]*\\).*/\\1/p\' $mode-$i.log | sort -u | wc -l)" -eq 2 ] || exit 6\n  i=$((i+1))\n done\ndone\necho complete > complete\n'
 launch=O/'run.sh';launch.write_bytes(script.encode());call(['push',str(launch),remote+'/run.sh'])
 (O/'launched.json').write_text(json.dumps(dict(remote=remote,package_sha256=sha(O/'package.json'),runner_sha256=sha(launch),release_confirmed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2)+'\n')
 try:shell('sh '+remote+'/run.sh',timeout=12300)
 finally:
  call(['pull',remote,str(O/'collected')],timeout=300)
  result=analyze(O/'collected',m);result['remote']=remote;result['package_sha256']=sha(O/'package.json')
  (O/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],result['passed_rounds'])
if __name__=='__main__':main()
