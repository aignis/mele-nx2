"""Prepare serial OFF/ON/OFF, three 60s windows per leg, no concurrent guests."""
from pathlib import Path
import json,shutil,hashlib,subprocess
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2819';src=R/'out/t2814/profile'
on=O/'on';syms={l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm',(on/'thor.elf').as_posix().replace('V:/','/mnt/v/')],text=True).splitlines() if len(l.split())==3}
(on/'symbols.json').write_text(json.dumps({k:syms[k] for k in ['g_threads','vo_flips','t2819_rows','t2819_overflow','t2819_completed','t2819_frequency']}))
old=json.loads((src/'thor-manifest.json').read_text())['binary']['sha256']
for i,mode in enumerate(['off','on','off']):
 d=O/('run-a1-'+str(i)+'-'+mode);d.mkdir(exist_ok=True)
 control=on if mode=='on' else R/'out/t2814/control'
 for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py']:shutil.copyfile(src/n,d/n)
 # Stabilization-start can contain a transient /proc thread that exits mid-read.
 # Window identities already require equality at both measured boundaries.
 t=(d/'analyze.py').read_text().replace('identity=identities(records[0])',"identity=identities(d['window-1-start'])")
 (d/'analyze.py').write_text(t)
 for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(control/n,d/n)
 h=json.loads((d/'thor-manifest.json').read_text())['binary']['sha256']
 for n in ['launch.py','run.py','collect.py','measure.py']:
  t=(src/n).read_text().replace('t2814/profile','t2819/'+d.name).replace(old,h)
  t=t.replace("lift-host|pad-input|pad-absent","thor.elf|lift-host|pad-input|pad-absent|simpleperf")
  if n=='launch.py':t=t.replace("env['ME1_GFX_DIAG']='0'","env['ME1_BRIDGE_DIAG']='"+('1' if mode=='on' else '0')+"';env['ME1_GFX_DIAG']='0'")
  (d/n).write_text(t)
 t=(W/'scripts/t2819/capture.py').read_text().replace('RUN_DIRECTORY',d.as_posix());(d/'capture.py').write_text(t)
print('PREPARED_SERIAL_3_LEGS')
