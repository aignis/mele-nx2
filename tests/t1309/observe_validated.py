#!/usr/bin/env python3
"""Read-only live evidence mirror; no GPU access and no end-of-movie inference."""
import argparse,json,os,shutil,subprocess,sys,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('mirror',type=Path);p.add_argument('--once',action='store_true');a=p.parse_args()
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
a.mirror.mkdir(parents=True,exist_ok=True)
while True:
 for source in [a.run/n for n in ['qemu.log','upstream.log','command.json','runner-source.py','heartbeat.json','result.json','runner-error.json','vk_layer_settings.txt']]+list(a.run.glob('present-*.json')):
  if source.exists():
   tmp=a.mirror/(source.name+'.tmp');shutil.copyfile(source,tmp);os.replace(tmp,a.mirror/source.name)
 if (a.mirror/'qemu.log').exists():
  subprocess.run([sys.executable,str(Path(__file__).with_name('validation_summary.py')),str(a.mirror)],check=True,stdout=subprocess.DEVNULL)
 (a.mirror/'observer.json').write_text(json.dumps(dict(boot_id=boot,utc=time.time(),pid=os.getpid(),source=str(a.run),pixels_mirrored=False),indent=2))
 if a.once or (a.mirror/'result.json').exists():break
 time.sleep(60)
