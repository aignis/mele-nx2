"""Invoke from Windows PowerShell through wsl -d Ubuntu -- python3.
--adb is an existing adb.exe under /mnt/c; --out also lives under /mnt/c.
No installation, device discovery, dump transfer, or affinity override.
"""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--adb',required=True,type=Path);p.add_argument('--serial',required=True);p.add_argument('--out',required=True,type=Path);p.add_argument('--plan',action='store_true');a=p.parse_args()
assert a.adb.is_absolute() and str(a.adb).startswith('/mnt/') and a.adb.suffix.lower()=='.exe'
assert str(a.out).startswith('/mnt/') and a.out.is_absolute() and not a.out.exists()
if not a.plan:assert a.adb.is_file(),'Supply existing portable adb.exe; no tools are installed'
subprocess.run([sys.executable,str(ROOT/'tests/t935/prepare.py')],check=True)
c=json.loads((ROOT/'out/t935/thor.json').read_text());c.update(adb=str(a.adb),serial=a.serial)
a.out.parent.mkdir(parents=True,exist_ok=True);cfg=a.out.parent/(a.out.name+'-config.json');assert not cfg.exists();cfg.write_text(json.dumps(c,indent=2)+'\n')
cmd=[sys.executable,str(ROOT/'tests/thor/adb72.py'),'--config',str(cfg),'--out',str(a.out)]
if a.plan:cmd.append('--plan')
subprocess.run(cmd,check=True)
