# Reproducible on-device symbolization of previously collected native perf data.
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('attempt');a=p.parse_args()
assert a.attempt.replace('-','').isalnum()
W=Path('/mnt/v/masseffect/me1-sw2/out/t1189')/a.attempt
adb='/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
commands=[]
for label,args in [('self','--sort dso,symbol -n'),('children','--sort dso,symbol --children -n -g --max-stack 16 --percent-limit 1'),('tid','--sort tid -n'),('thread-functions','--sort tid,symbol --children -n'),('samples','SAMPLES')]:
 cmd=('simpleperf report-sample --show-callchain -i ' if label=='samples' else 'simpleperf report -i ')+'/data/local/tmp/me1-bank/t1189-'+a.attempt+'/profile.perf '+('' if label=='samples' else args)
 z=subprocess.run([adb,'-s','ff1a3e43','shell',cmd],capture_output=True,text=True,timeout=90)
 (W/(label+'.txt')).write_text(z.stdout+z.stderr);commands.append(dict(command=cmd,rc=z.returncode))
 assert z.returncode==0,z.stderr
(W/'report-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
print(a.attempt,(W/'device/simpleperf.log').read_text().strip())
