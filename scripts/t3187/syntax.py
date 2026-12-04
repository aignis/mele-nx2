from pathlib import Path
import subprocess,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3187-build';S=Path('/tmp/me1-build/t3187-switch/source');results=[]
for name in ['lift_nro_io','lift_equeue']:
 d=json.loads((R/('out/t2309-f3/'+name+'.o.receipt.json')).read_text());cmd=[s.replace('/mnt/v/masseffect/me1-sw2/out/t2309-f3/source',str(S))for s in d['command']]
 for flag in ['-o','-MF']:
  if flag in cmd:i=cmd.index(flag);del cmd[i:i+2]
 cmd=[x for x in cmd if x not in ['-MD','-MMD','-MP']];cmd[cmd.index('-c')]='-fsyntax-only';cmd[cmd.index('-fsyntax-only')+1]=str(S/'runtime/switch/source'/(name+'.c'));p=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'-syntax.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:];results.append(dict(unit=name,status='PASS_SWITCH_SYNTAX',command=cmd))
(O/'additional-syntax.json').write_text(json.dumps(results,indent=2));print('PASS Switch IO/event syntax; source hooks must port onto final writer fixes')
