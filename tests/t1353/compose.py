"""Build an independent later-NRO delta; never link, install or change candidate 120.
Overlay the source directory, replace scheduler, semaphore and t8_oom_diag members
in a COPY of the selected archive, add exit_hooks.cpp.o and receipt link_flags.
t196_buffer_diag.cpp is included by t8_oom_diag.cpp, not a separate member.
For a newer source baseline, apply only the allocator hook to its interceptor
and rebuild with its final headers; these objects attest the T1353/T1354 payload.
Run the established clean link, check_nro, review and ISA gates before delivery.
Collect binary, .status and fatal journal together. Require four complete rings
plus state=complete, or explicit error. state=writing without a terminal state
and parser EOF locate interruption; SIGKILL, traps and kernel exits are not hooked.
If all persistence channels fail, no on-disk diagnostic can be guaranteed.
CPU test doubles attest interception and coordination, not physical GPU execution.
"""
import argparse,hashlib,json,shutil,subprocess,difflib
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/mnt/v/masseffect/me1-sw2/out/t1354-candidate116-va-final')
NAMES=['blackbox116.h','vk_scheduler.cpp','vk_master_semaphore.cpp','t8_oom_diag.cpp','t196_buffer_diag.cpp','exit_hooks.cpp']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
archive=BASE/'libshadps4_videocore_sw2.a';original=sha(archive)
assert original=='d6c7e8621918b0e9bbd18fcd75ca301d1f0d451275adb9eb3f210aaf27208ee3'
shutil.copytree(BASE/'source',out/'source')
delta=[]
for name in NAMES:
 old=(BASE/'source'/name).read_text() if (BASE/'source'/name).exists() else '';new=(HERE/'source'/name).read_text()
 delta.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
 shutil.copy2(HERE/'source'/name,out/'source'/name)
(out/'fatal-delta.patch').write_text(''.join(delta))
rows=json.loads((BASE/'native-receipt.json').read_text())['objects'];built=[]
# t8_oom_diag includes the allocator interceptor; compile it with the established target flags.
prototype=next(r for r in rows if r['member']=='src__video_core__buffer_cache__buffer.cpp.o')
for name in ['t8_oom_diag.cpp','exit_hooks.cpp']:
 row=dict(prototype);row['command']=prototype['command'].copy();row['member']=name+'.o'
 row['command'][row['command'].index('-c')+1]=name;rows.append(row)
for row in rows:
 member=row['member']
 if not any(n in member for n in ['vk_scheduler.cpp','vk_master_semaphore.cpp','t8_oom_diag.cpp','exit_hooks.cpp']):continue
 cmd=row['command'].copy();cmd.insert(1,'-I'+str(out/'source'))
 cmd[cmd.index('-c')+1]=str(out/'source'/Path(cmd[cmd.index('-c')+1]).name)
 cmd[cmd.index('-o')+1]=str(out/member);cmd[cmd.index('-MF')+1]=str(out/(member+'.d'))
 (out/(member+'.command.json')).write_text(json.dumps(cmd,indent=2))
 with (out/(member+'.log')).open('w') as f:q=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=180)
 assert q.returncode==0,(member,q.returncode)
 deps=(out/(member+'.d')).read_text();assert str(out/'source/blackbox116.h') in deps
 if member=='t8_oom_diag.cpp.o':assert str(out/'source/t196_buffer_diag.cpp') in deps
 built.append(dict(member=member,sha256=sha(out/member),command=cmd))
 print(member,'PASS',flush=True)
assert len(built)==4 and sha(archive)==original
receipt=dict(task='T1353 (volcado fatal concurrente)',base_archive_sha256=original,original_preserved=True,
 sources=[dict(name=n,base_sha256=sha(BASE/'source'/n) if (BASE/'source'/n).exists() else None,sha256=sha(HERE/'source'/n)) for n in NAMES],objects=built,
 link_flags=['-Wl,--wrap=abort,--wrap=_Z16assert_fail_implv,--wrap=_Z16unreachable_implv,--wrap=__assert_func'],joint_recipe=__doc__,va_baseline='T1353 preserved; rebuild final header consumers for the later NRO; never replace 120' )
(out/'compose-recipe.json').write_text(json.dumps(receipt,indent=2))
