from pathlib import Path
import hashlib,json,subprocess
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2778';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rows=[]
paths={'CP':dict(root=R/'out/t2760-final',nro='T2760-CP-visible.nro',object=R/'out/t2760-final/inputs/r0v3_capture.o',source='cfaca00b:runtime/switch/source/t2736/capture.cpp',own=b'sdmc:/switch/me1-r0v3.cfg',other=b'calibration.enable'),'calibration':dict(root=R/'out/t2766',nro='T2766-calibration-visible.nro',object=R/'out/t2766/inputs/lift_calibration_switch.o',source='60dce681:runtime/switch/source/lift_calibration_switch.c',own=b'sdmc:/me1/calibration.enable',other=b'me1-r0v3.cfg')}
for name,x in paths.items():
 source=subprocess.check_output(['git','show',x['source']]);assert x['own']in source and x['other']not in source
 ver=json.loads((x['root']/'verification.json').read_text());files=[x['root']/x['nro'],x['root']/'switch-nx2.elf',x['object']];checks=[]
 for f in files:
  b=f.read_bytes();assert x['own']in b and x['other']not in b,(name,str(f));h=sha(f)
  if f.name in ver['artifacts']:assert h==ver['artifacts'][f.name]['sha256']
  checks.append(dict(path=str(f),sha256=h,own_marker_present=True,other_marker_absent=True))
 lines=(x['root']/'switch.map').read_text();assert 'LOAD '+str(x['object']).replace('V:', '/mnt/v').replace('\\','/')in lines
 rows.append(dict(candidate=name,source=x['source'],source_sha256=hashlib.sha256(source).hexdigest(),own_marker=x['own'].decode(),ignored_other_marker=x['other'].decode(),files=checks,map_sha256=sha(x['root']/'switch.map'),reader_object_selected=True))
e=dict(task='T2778',status='PASS_INDEPENDENT_MARKER_READERS',scope='Point check of final NRO/ELF/object bytes, exact producer sources and conserved maps; no bank or repeated full review',candidates=rows,conclusion='Both marker files may coexist. Each independent NRO reads only its own diagnostic marker; no intermediate mutual exclusion/restoration required. Calibration still rejects existing autobench.cfg; preserve that independent condition.',no_NRO_changes=True,no_FTP=True)
(O/'receipt.json').write_text(json.dumps(e,indent=2)+'\n')
p=R/'out/t2760-final/receipt.json';m=json.loads(p.read_text());m['configuration']['activation_steps']=[s.replace('Run CP candidate with calibration.enable/autobench inactive;','Run CP candidate; calibration.enable may coexist;')for s in m['configuration']['activation_steps']];m['configuration']['marker_coexistence']=dict(allowed=True,evidence='out/t2778/receipt.json',sha256=sha(O/'receipt.json'),reason=e['conclusion']);p.write_text(json.dumps(m,indent=2)+'\n')
Path('metadata/tasks/T2775/receipt.json').write_bytes(p.read_bytes());D=Path('metadata/tasks/T2778');D.mkdir(parents=True,exist_ok=True);(D/'receipt.json').write_bytes((O/'receipt.json').read_bytes());print(e['status'])
