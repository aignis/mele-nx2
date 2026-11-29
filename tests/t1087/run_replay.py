from pathlib import Path
import argparse,subprocess,shutil,json,hashlib
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1087')
p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--coverage',action='store_true');a=p.parse_args();assert a.attempt.replace('-','').isalnum();O=W/a.attempt;O.mkdir(exist_ok=False)
manifest=json.loads(Path('/home/icasula/e1-t969-thor-elf/out/t969/manifest.json').read_text());src=Path(manifest['image'])
with src.open('rb') as f:f.seek(0x1d3d000);(O/'tables.bin').write_bytes(f.read(8192))
name='replay-coverage' if a.coverage else 'replay';shutil.copyfile(R/'out/replay'/name,O/name)
for f in (W/'capture02/device').glob('t1087-*.bin'):shutil.copyfile(f,O/f.name)
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43'];remote='/data/local/tmp/me1-bank/t1087-'+a.attempt
subprocess.run(adb+['shell','mkdir '+remote],check=True);win=subprocess.check_output(['wslpath','-w',str(O)],text=True).strip();subprocess.run(adb+['push',win+'/.',remote],check=True,stdout=subprocess.DEVNULL)
args=[]
for f in sorted(O.glob('*-0.bin')):args.extend([f.name,f.name[:-5]+'1.bin'])
command='cd '+remote+' && chmod 755 '+name+' && ./'+name+' tables.bin '+' '.join(args);(O/'command.txt').write_text(command)
v=subprocess.run(adb+['shell',command],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120);(O/'thor.log').write_text(v.stdout);(O/'receipt.json').write_text(json.dumps(dict(returncode=v.returncode,binary_sha256=hashlib.sha256((O/name).read_bytes()).hexdigest()),indent=2));print(v.returncode,v.stdout,flush=True)
assert v.returncode==0,'replay rejected'
