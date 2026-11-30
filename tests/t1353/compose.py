"""Compile only the fatal delta; never modify or link the original 116 archive.
Run: python3 tests/t1353/compose.py NEW_OUTPUT
Joint composition: overlay NEW_OUTPUT/source/{blackbox116.h,vk_scheduler.cpp,
vk_master_semaphore.cpp} onto E3's source snapshot before building its objects.
Use this receipt's two objects only if E3's VA header is unchanged; otherwise
rebuild both with E3's final VA header. Replace members by name in a COPY of the
T1354 archive, together with E3's delta, then run the established link/check_nro.
The .status sidecar shares the blackbox session path and must be collected.
"""
import argparse,hashlib,json,shutil,subprocess,difflib
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/mnt/v/masseffect/me1-sw2/out/t1354-candidate116-va-final')
NAMES=['blackbox116.h','vk_scheduler.cpp','vk_master_semaphore.cpp']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
archive=BASE/'libshadps4_videocore_sw2.a';original=sha(archive)
assert original=='d6c7e8621918b0e9bbd18fcd75ca301d1f0d451275adb9eb3f210aaf27208ee3'
shutil.copytree(BASE/'source',out/'source')
delta=[]
for name in NAMES:
 old=(BASE/'source'/name).read_text();new=(HERE/'source'/name).read_text()
 delta.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
 shutil.copy2(HERE/'source'/name,out/'source'/name)
(out/'fatal-delta.patch').write_text(''.join(delta))
rows=json.loads((BASE/'native-receipt.json').read_text())['objects'];built=[]
for row in rows:
 member=row['member']
 if not any(n in member for n in NAMES[1:]):continue
 cmd=row['command'].copy();cmd.insert(1,'-I'+str(out/'source'))
 cmd[cmd.index('-c')+1]=str(out/'source'/Path(cmd[cmd.index('-c')+1]).name)
 cmd[cmd.index('-o')+1]=str(out/member);cmd[cmd.index('-MF')+1]=str(out/(member+'.d'))
 (out/(member+'.command.json')).write_text(json.dumps(cmd,indent=2))
 with (out/(member+'.log')).open('w') as f:q=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=180)
 assert q.returncode==0,(member,q.returncode)
 deps=(out/(member+'.d')).read_text();assert str(out/'source/blackbox116.h') in deps
 built.append(dict(member=member,sha256=sha(out/member),command=cmd))
 print(member,'PASS',flush=True)
assert len(built)==2 and sha(archive)==original
receipt=dict(task='T1353 (volcado fatal concurrente)',base_archive_sha256=original,original_preserved=True,
 sources=[dict(name=n,base_sha256=sha(BASE/'source'/n),sha256=sha(HERE/'source'/n)) for n in NAMES],objects=built,
 joint_recipe=__doc__,va_baseline='out/t1356 preserved; no guard comparison performed')
(out/'compose-recipe.json').write_text(json.dumps(receipt,indent=2))
