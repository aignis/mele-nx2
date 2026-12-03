"""Bounded native launch; requires E2 release. No connection during preparation/help."""
import argparse,importlib.util,json,hashlib,re
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2417/bank');PACKAGE=Path('V:/masseffect/me1-sw2/out/t2401')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--e2-released-t2398',required=True,action='store_true');p.add_argument('--repeats',type=int,default=100);a=p.parse_args();assert 1<=a.repeats<=100
 spec=importlib.util.spec_from_file_location('transport',W/'scripts/t2378/run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);t.O=O
 assert not (O/'launched.json').exists(),'Collect original run instead of relaunching'
 m=json.loads((PACKAGE/'build.json').read_text())
 for row in m['builds']:assert sha(PACKAGE/'arm-package'/row['mode'])==row['binary_sha256']
 assert t.shell('uname -m')=='aarch64'
 assert not re.search(r'lift-host|semantic-reader|pad-input|pad-absent|simpleperf|perf record',t.shell('ps -A -o PID,NAME,ARGS')),'Thor occupied'
 import uuid
 remote='/data/local/tmp/me1-t2401-'+uuid.uuid4().hex;t.shell('mkdir '+remote)
 for row in m['builds']:
  target=remote+'/'+row['mode'];t.call(['push',str(PACKAGE/'arm-package'/row['mode']),target]);assert t.shell('sha256sum '+target).split()[0]==row['binary_sha256'];t.shell('chmod 755 '+target)
 script='#!/system/bin/sh\ncd '+remote+' || exit 1\nuname -a > platform.txt\ncat /proc/cpuinfo > cpuinfo.txt\n'
 # Interleave witness-off/on with identical synchronization; only valid protocol is acceptance evidence.
 script+='for mode in F3_AF relaxed T2390; do\n i=0\n while [ "$i" -lt '+str(a.repeats)+' ]; do\n for witness in 0 1; do\n timeout -s KILL 20 ./$mode 1000 $witness > $mode-$i-$witness.log 2>&1\n rc=$?; echo $rc > $mode-$i-$witness.rc\n [ "$rc" -eq 0 ] || exit 80\n done\n i=$((i+1))\n done\ndone\necho complete > complete\n'
 launch=O/'run.sh';launch.write_bytes(script.encode());t.call(['push',str(launch),remote+'/run.sh']);assert t.shell('sha256sum '+remote+'/run.sh').split()[0]==sha(launch)
 (O/'launched.json').write_text(json.dumps(dict(remote=remote,manifest_sha256=sha(PACKAGE/'build.json'),runner_sha256=sha(launch),e2_release=True,repeats=a.repeats),indent=2))
 try:t.shell('sh '+remote+'/run.sh',timeout=12300)
 finally:t.call(['pull',remote,str(O/'collected')],timeout=300)
 root=O/'collected';rows=[]
 for mode in ['F3_AF','relaxed','T2390']:
  for i in range(a.repeats):
   for witness in [0,1]:
    name=f'{mode}-{i}-{witness}';log=root/(name+'.log');text=log.read_text();tids=re.findall(r'NATIVE_TID role=\w+ tid=(\d+)',text)
    assert (root/(name+'.rc')).read_text().strip()=='0' and len(set(tids))==3 and 'RESULT pass=1' in text and 'INVARIANT_FAIL' not in text
    rows.append(dict(mode=mode,repeat=i,witness=witness,tids=tids,trace_sha256=sha(log),elapsed_ns=int(re.search(r'elapsed_ns=(\d+)',text)[1])))
 (O/'native.json').write_text(json.dumps(dict(status='PASS_NATIVE_PROJECTED_PROTOCOL_ONLY',rows=rows),indent=2))
if __name__=='__main__':main()
