from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[2];O=R/'out/t1452';O.mkdir(parents=True,exist_ok=True)
commands=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-runtime/evidence/compile-commands.json').read_text())
c=next(x for x in commands if x[x.index('-o')+1].endswith('/lift_terminal_record.o'))
c=[x.replace('/home/icasula/e1-t1446-terminal-runtime',str(R)) for x in c]
c[c.index('-o')+1]=str(O/'lift_terminal_record.o')
if '-MF' in c:c[c.index('-MF')+1]=str(O/'lift_terminal_record.o.d')
c.insert(1,'-fstack-usage')
p=subprocess.run(c,capture_output=True,text=True,cwd=R);(O/'native.log').write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr
(O/'compile-command.json').write_text(json.dumps(c,indent=2)+'\n');print('Switch changed object PASS')
