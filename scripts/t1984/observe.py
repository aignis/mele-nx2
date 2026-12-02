from pathlib import Path
import subprocess,re,json,hashlib,datetime,sys
R=Path('V:/masseffect/me1-sw2');O=R/'out/t1984-witness-v2';adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';remote=(O/'game-attempt.launched').read_text().strip();name=sys.argv[1];label=sys.argv[2];assert name.replace('-','').isalnum() and label.replace('-','').isalnum()
assert not (O/(label+'.json')).exists()
def call(args):return subprocess.run([adb,'-s','ff1a3e43',*args],capture_output=True,text=True,timeout=60,encoding='utf-8',errors='strict')
p=call(['shell','head -n 20 '+remote+'/startup.log']);base=re.search(r'HOST_ARENA_MAP rc=0 base=(0x[0-9a-f]+)',p.stdout).group(1);pid=call(['shell','cat '+remote+'/guest.pid']).stdout.strip();assert pid.isdigit()
p=call(['push',str(O/name),remote+'/'+name]);assert p.returncode==0,p.stderr
p=call(['shell','chmod 755 '+remote+'/'+name+'; sha256sum '+remote+'/'+name]);expected=hashlib.sha256((O/name).read_bytes()).hexdigest();assert p.stdout.split()[0]==expected
p=call(['shell',remote+'/'+name+' '+pid+' '+base]);record=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),pid=pid,base=base,binary_sha256=expected,rc=p.returncode,stdout=p.stdout,stderr=p.stderr)
(O/(label+'.json')).write_text(json.dumps(record,ensure_ascii=True,indent=2)+'\n');print(json.dumps(record,ensure_ascii=True))
