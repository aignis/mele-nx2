"""121 over 119: overlay admission and coordinated fatal exit capture.
Rebuild ALL 119 native members (header consumers included), exit_hooks (buffer.cpp includes t8_oom_diag).
Replace those archive members in a COPY of 119; t196 is included by t8, never separate.
Keep 119 driver, runtime and configuration. Clean link integration/me1, check_nro,
review and incremental ISA are required before uploading. This script does not link/upload.
E3: include t514_budget_snapshot.h, call t514_budget_snapshot(1,sizeof(s),&s).
All fields are one coherent locked sample, including reservations inside the driver;
HOST_VISIBLE is a subset of total, not an additional pool. No VMA query is performed.
E2: retain --wrap=abort,--wrap=_Z16assert_fail_implv,--wrap=_Z16unreachable_implv,--wrap=__assert_func.
"""
import argparse,hashlib,json,shutil,subprocess,difflib
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/mnt/v/masseffect/me1-sw2/out/t1373-compose119/candidate-inputs')
EXIT=HERE.parent/'t1353/source'
TREE=Path('/home/icasula/e2-t72-all-in-one/out/t72/library/tree')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();o=a.output.resolve();o.mkdir(parents=True,exist_ok=False)
source=o/'source';source.mkdir()
rows=json.loads((BASE/'native-receipt.json').read_text())['objects']
# Resolve root diagnostic headers in the same include order as the 119 compiler.
for row in rows:
 for arg in row['command']:
  if arg.startswith('-I'):
   root=Path(arg[2:])
   for pattern in ['t*.h','lift*.h','ounce*.h']:
    for h in root.glob(pattern):
     if not (source/h.name).exists():shutil.copy2(h,source/h.name)
for h in (BASE/'source').iterdir():
 if h.is_file():shutil.copy2(h,source/h.name)
for h in EXIT.iterdir():
 if h.is_file():shutil.copy2(h,source/h.name)
for h in (HERE/'source').iterdir():shutil.copy2(h,source/h.name)
prototype=next(r for r in rows if r['member'].endswith('buffer.cpp.o'))
for name in ['exit_hooks.cpp']:
 row=dict(prototype);row['command']=prototype['command'].copy();row['member']=name+'.o';row['command'][row['command'].index('-c')+1]=name;rows.append(row)
built=[]
for row in rows:
 cmd=row['command'].copy();cmd.insert(1,'-I'+str(source));name=Path(cmd[cmd.index('-c')+1]).name

 for i,arg in enumerate(cmd[:-1]):
  if arg=='-include' and (source/Path(cmd[i+1]).name).exists():cmd[i+1]=str(source/Path(cmd[i+1]).name)
 cmd[cmd.index('-c')+1]=str(source/name);member=row['member'];cmd[cmd.index('-o')+1]=str(o/member);cmd[cmd.index('-MF')+1]=str(o/(member+'.d'))
 (o/(member+'.command.json')).write_text(json.dumps(cmd,indent=2))
 with (o/(member+'.log')).open('w') as f:result=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=240)
 if result.returncode:raise RuntimeError(str(o/(member+'.log')))
 deps=(o/(member+'.d')).read_text()
 assert str(TREE/'t514_budget.h') not in deps and str(TREE/'t198_prealloc_drain.h') not in deps
 built.append(dict(member=member,sha256=sha(o/member),command=cmd))
 print(member,'PASS',flush=True)
patch=[]
for h in (HERE/'source').iterdir():
 old=(BASE/'source'/h.name) if (BASE/'source'/h.name).exists() else TREE/h.name
 patch+=list(difflib.unified_diff(old.read_text().splitlines(True) if old.exists() else [],h.read_text().splitlines(True),fromfile='a/'+h.name,tofile='b/'+h.name))
(o/'admission.patch').write_text(''.join(patch))
receipt=dict(build=121,base=119,base_archive_sha256=sha(BASE/'libshadps4_videocore_sw2.a'),objects=built,sources=[dict(name=str(h.relative_to(source)),sha256=sha(h)) for h in sorted(source.rglob('*')) if h.is_file()],recipe=__doc__,link_flags=['-Wl,--wrap=abort,--wrap=_Z16assert_fail_implv,--wrap=_Z16unreachable_implv,--wrap=__assert_func'])
(o/'receipt.json').write_text(json.dumps(receipt,indent=2))
