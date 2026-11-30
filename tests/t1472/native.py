from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1472/native';O.mkdir(exist_ok=True,parents=True)
base=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed/candidate-inputs')
cmds=json.loads((base/'runtime/evidence/compile-commands.json').read_text())
cmds.append(json.loads((base/'runtime-fixed/evidence/compile-command.json').read_text()))
used=[]
for name in ['lift_terminal_record','lift_dispatch']:
 c=next(x for x in reversed(cmds) if x[x.index('-o')+1].endswith('/'+name+'.o'))
 c=[x.replace('/home/icasula/e1-t1446-terminal-runtime',str(R)).replace('/home/icasula/e1-t1452-heartbeat-capacity',str(R)) for x in c]
 c[c.index('-o')+1]=str(O/(name+'.o'));c[c.index('-c')+1]=str(R/'runtime/switch/source'/ (name+'.c'))
 if '-MF' in c:c[c.index('-MF')+1]=str(O/(name+'.d'))
 if '-fstack-usage' not in c:c.insert(1,'-fstack-usage')
 p=subprocess.run(c,capture_output=True,text=True,cwd=R);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 used.append(c)
 tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
 (O/(name+'.dis')).write_text(subprocess.check_output([tool,'-d',str(O/(name+'.o'))],text=True))
 print(name,'Switch compiled',flush=True)
(O/'commands.json').write_text(json.dumps(used,indent=2)+'\n')
# Preserve source equivalence of the existing 124 baseline before edits.
for name,folder in [('lift_terminal_record.c','runtime-fixed'),('lift_terminal_runtime.h','runtime-fixed'),('lift_dispatch.c','runtime')]:
 before=subprocess.check_output(['git','-C',str(R),'show','864bb3556:runtime/switch/source/'+name])
 assert hashlib.sha256(before).digest()==hashlib.sha256((base/folder/'source'/name).read_bytes()).digest(),name
print('124 source baseline exact PASS')
