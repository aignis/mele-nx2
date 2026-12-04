from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3280';O=R/'out/t3290';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
h=json.loads((C/'handoff.json').read_text());archive=Path(h['archive']['archive']);assert sha(archive)==h['archive']['archive_sha256']
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
for row in h['objects']:
 assert sha(row['path'])==row['sha256'];assert sha(row['receipt'])==row['receipt_sha256']
 if row['member'].endswith('.cpp.o'):assert hashlib.sha256(subprocess.check_output([ar,'p',str(archive),row['member']])).hexdigest()==row['sha256']
lines=[l for l in subprocess.check_output([nm,'-A','-S','--defined-only',str(archive)],text=True).splitlines() if '_ZN2T87Profile9snapshotsE' in l]
assert len(lines)==3,lines
assert all(int(l.split()[1],16)==0x480 for l in lines),lines
elflines=[l for l in subprocess.check_output([nm,'-S','--defined-only',str(C/'switch-nx2.elf')],text=True).splitlines() if '_ZN2T87Profile9snapshotsE' in l]
assert len(elflines)==1 and int(elflines[0].split()[1],16)==0x480,elflines
result=dict(status='PASS_SELECTED_OBJECT_HASHES_AND_THREE_NEW_LAYOUT_CONSUMERS',handoff_sha256=sha(C/'handoff.json'),review_handoff_sha256=sha(C/'review-handoff.json'),layout_gate_sha256=sha(C/'layout-gate.json'),archive_sha256=sha(archive),archive_snapshot_symbols=lines,linked_snapshot_symbols=elflines,objects=h['objects'])
(O/'selection.json').write_text(json.dumps(result,indent=2));print(result['status'])
