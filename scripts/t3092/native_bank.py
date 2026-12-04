from pathlib import Path
import hashlib
import json
import subprocess

R=Path('V:/masseffect/me1-sw2');O=R/'out/t3092/bank'
A=['C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
remote='/data/local/tmp/me1-t3092-bank'
def call(args,timeout=90):
    p=subprocess.run(A+args,capture_output=True,text=True,timeout=timeout)
    assert p.returncode==0,(args,p.returncode,p.stdout,p.stderr)
    return p.stdout
shell=lambda s:call(['shell',s])
assert not (O/'native-started.json').exists()
shell('mkdir -p '+remote)
call(['push',str(O/'bank'),remote+'/bank'])
digest=hashlib.sha256((O/'bank').read_bytes()).hexdigest()
assert shell('sha256sum '+remote+'/bank').split()[0]==digest
shell('chmod 755 '+remote+'/bank')
pid=int(shell('cd '+remote+'; ./bank sample > bank.log 2>&1 & echo $!'))
(O/'native-started.json').write_text(json.dumps(dict(pid=pid,remote=remote,sha256=digest)))
cmd=f'simpleperf record -e cpu-clock:u -f 99 -t {pid} --duration 60 --call-graph dwarf,1024 --no-unwind -o {remote}/raw.perf'
p=subprocess.run(A+['shell',cmd],capture_output=True,text=True,timeout=90)
(O/'native-record.stdout').write_text(p.stdout);(O/'native-record.stderr').write_text(p.stderr)
assert p.returncode==0,p.stderr
call(['pull',remote+'/raw.perf',str(O/'raw.perf')])
with (O/'raw.dump').open('w') as f:
    p=subprocess.run(A+['shell','simpleperf dump -i '+remote+'/raw.perf'],stdout=f,stderr=subprocess.PIPE,text=True,timeout=90)
assert p.returncode==0,p.stderr
call(['pull',remote+'/bank.log',str(O/'native.log')])
print('NATIVE_BANK_RECORDED',pid,flush=True)
