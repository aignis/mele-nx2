"""Bind exact F4 native symbols/map; guest addresses are never used as native IPs."""
from pathlib import Path
import hashlib,json,subprocess
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2544-thor-selfcpu');R=Path('V:/masseffect/me1-sw2');M=W/'metadata/tasks/T2544';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'thor-manifest.json').read_text());exe=Path(m['binary']['path'].replace('/mnt/v/','V:/'));assert sha(exe)==m['binary']['sha256']
mp=exe.with_suffix('.map');r=dict(task='T2544',native_elf=dict(path=str(exe),sha256=sha(exe)),native_map=dict(path=str(mp),sha256=sha(mp)),manifest_sha256=sha(O/'thor-manifest.json'),retained_inputs=len(m['retained_inputs']),scope='Native ELF PC sampling, not guest address sampling; static ELF native symbols only; exact F4 corpus and map; inherited provenance limits retained')
cmd=['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm','-n','-S','--defined-only',str(exe).replace('V:\\','/mnt/v/').replace('\\','/')]
p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr;(O/'native-symbols.txt').write_text(p.stdout);r['symbol_table_sha256']=sha(O/'native-symbols.txt');(M/'identity.json').write_text(json.dumps(r,indent=2)+'\n');print(r['native_elf'])
