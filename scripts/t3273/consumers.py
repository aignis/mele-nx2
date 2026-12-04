"""Identify inherited weak Snapshots definitions that cannot use the old layout."""
from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3273';archive=R/'out/t3216/libvideocore-t3216.a'
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
s=subprocess.check_output([nm,'-A','-S','--defined-only',str(archive)],text=True)
lines=[l for l in s.splitlines()if '_ZN2T87Profile9snapshotsE' in l]
new=subprocess.check_output([nm,'-S','--defined-only',str(O/'build/backend.o')],text=True)
new=[l for l in new.splitlines()if '_ZN2T87Profile9snapshotsE' in l]
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';obj=(O/'build/backend.o').read_bytes();assert subprocess.check_output([ar,'p',str(O/'build/libt3273-changed.a'),'backend.o'])==obj
(O/'layout-evidence.json').write_text(json.dumps(dict(inherited_archive=str(archive),inherited_archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),inherited_symbols=lines,new_symbols=new,changed_archive_member_matches=True,required='Rebuild every inherited member listed here with the new Snapshots layout before composing an NRO.'),indent=2));print('\n'.join(lines+new))
