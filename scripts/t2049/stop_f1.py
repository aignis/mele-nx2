"""Stop only this package's verified process and preserve bounded diagnostics."""
from pathlib import Path
import subprocess,sys,json,time,hashlib,gzip
R=Path('V:/masseffect/me1-sw2');O=R/'out'/sys.argv[1];remote=(O/'game-attempt.launched').read_text().strip();adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
def call(args,timeout=60):
 p=subprocess.run([adb,'-s','ff1a3e43',*args],capture_output=True,timeout=timeout);assert p.returncode==0,(args,p.stderr);return p.stdout
shell=lambda s:call(['shell',s]).decode()
pid=int(shell('cat '+remote+'/guest.pid'));m=json.loads((O/'manifest.json').read_text());exe=remote+'/'+Path(m['binary']['path']).name
assert shell('sha256sum '+exe).split()[0]==m['binary']['sha256']
if '--collect' not in sys.argv:
 assert shell('readlink /proc/'+str(pid)+'/exe').strip()==exe
 if (O/'pipeline-measured').exists():
  try:
   helper=R/'out/t2049-thor-f1-profile/wait-capture';expected=json.loads((R/'out/t2049-thor-f1-profile/capture-test.json').read_text())['aarch64_sha256'];assert hashlib.sha256(helper.read_bytes()).hexdigest()==expected
   call(['push',str(helper),remote+'/wait-capture']);shell('chmod 755 '+remote+'/wait-capture');assert shell('sha256sum '+remote+'/wait-capture').split()[0]==expected
   draw=json.loads((O/'top20.json').read_text())['draw-submit']['tid'];flip=json.loads((O/'symbols.json').read_text())['vo_flips']
   tsv=shell(remote+'/wait-capture '+str(pid)+' '+str(draw)+' '+hex(flip)+' 15');(O/'wait-capture.tsv').write_text(tsv)
  except Exception as e:(O/'wait-capture-error.json').write_text(json.dumps(dict(error=str(e))))
 shell('kill -INT '+str(pid))
for i in range(10):
 if shell('test -e '+remote+'/runner.complete && echo done || true').strip():break
 time.sleep(1)
else:raise RuntimeError('runner did not finish')
for n in ['returncode','stop-reason','runner.log','t1984-state.jsonl','start-utc','end-utc']:
 p=call(['shell','if test -f '+remote+'/'+n+'; then cat '+remote+'/'+n+'; fi']);(O/n).write_bytes(p)
loghash=shell('sha256sum '+remote+'/startup.log').split()[0]
with (O/'startup.log.gz').open('wb') as f:
 p=subprocess.run([adb,'-s','ff1a3e43','exec-out','gzip -c '+remote+'/startup.log'],stdout=f,stderr=subprocess.PIPE,timeout=120);assert p.returncode==0,p.stderr
h=hashlib.sha256()
with gzip.open(O/'startup.log.gz','rb') as f:
 for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
assert h.hexdigest()==loghash
(O/'stop.json').write_text(json.dumps(dict(pid=pid,exe=exe,remote=remote,log_sha256=loghash,verified=True,method='SIGINT',returncode=(O/'returncode').read_text().strip()),indent=2)+'\n');print('STOPPED_VERIFIED')
