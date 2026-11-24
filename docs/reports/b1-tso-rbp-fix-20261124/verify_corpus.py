#!/usr/bin/env python3
"""Full-copy verification; original objects and source/RSP are read-only inputs."""
from pathlib import Path
from collections import Counter
import concurrent.futures,json,hashlib,subprocess,sys,time,shutil,re
repo=Path(__file__).resolve().parents[3]
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
assert str(out.resolve()).startswith(('/home/icasula/','/tmp/'))
src=out/'sources';assert src.is_dir()
commands=[]
def run(cmd,label):
 cmd=list(map(str,cmd));p=subprocess.run(cmd,capture_output=True,text=True);(out/(label+'.log')).write_text(p.stdout+p.stderr);commands.append(dict(label=label,cmd=cmd,rc=p.returncode));assert not p.returncode,(label,p.stderr[-3000:]);return p.stdout
manifest=json.loads((src/'b1-manifest.json').read_text());inventory=json.loads((root/'inventory-paths.json').read_text())
assert manifest['files']==466 and manifest['changed_files']==219 and manifest['barriers']==8486
expected=json.loads((repo/'docs/reports/b1-tso-rbp-fix-20261124/corrected-selection.json').read_text())
expect=Counter((s['file'],s['function'],s['guest_pc'],a['arm']) for s in expected for a in s['arm'] if not a['ordered'])
got=Counter((r['file'],s['function'],s['guest_pc'],s['arm']) for r in manifest['rows'] for s in r['sites'])
assert expect==got,'production selection differs from corrected independent baseline'
FN=re.compile(r'^_fn_(0x[0-9a-f]+):\s*$',re.M)
def functions(text):
 fs=list(FN.finditer(text));return {f[1]:text[f.start():fs[i+1].start() if i+1<len(fs) else len(text)] for i,f in enumerate(fs)}
def hashfile(f):return hashlib.sha256(f.read_bytes()).hexdigest()
changed={r['file'] for r in manifest['rows'] if r['changed']};assert len(changed)==219
unchanged_functions=0
for row in manifest['rows']:
 name=row['file'];before=(root/'sources'/name).read_bytes();after=(src/name).read_bytes()
 if name not in changed:assert before==after
 # Independent preservation check: every original line must appear unchanged,
 # and the only extra lines may be register-free DMBs (no scratch/NZCV writes).
 old=before.splitlines(keepends=True);new=after.splitlines(keepends=True);i=0;added=0
 for line in new:
  if i<len(old) and line==old[i]:i+=1
  else:assert line.strip() in (b'dmb ish',b'dmb ishld'),(name,line);added+=1
 assert i==len(old) and added==row['barriers']
 a,b=functions(before.decode()),functions(after.decode());assert a.keys()==b.keys()
 selected={s['function'] for s in row['sites']}
 for fn in a:
  if fn not in selected:assert a[fn]==b[fn],(name,fn);unchanged_functions+=1
objects=out/'objects';objects.mkdir(exist_ok=False);pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';started=time.monotonic()
def build(it):
 name=it['name']+'.s';target=objects/(it['name']+'.o');original=root/'objects'/target.name
 assert hashfile(original)==it['object_sha256']
 if name not in changed:
  shutil.copy2(original,target);assert target.read_bytes()==original.read_bytes();return dict(file=name,changed=False,sha256=hashfile(target))
 cmd=[pre+'gcc','-O2','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-c',str(src/name),'-o',str(target)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/(it['name']+'-build.log')).write_text(p.stdout+p.stderr);assert not p.returncode,(name,p.stderr)
 return dict(file=name,changed=True,sha256=hashfile(target),cmd=cmd)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:built=list(pool.map(build,inventory))
compile_seconds=time.monotonic()-started
changed_objs=[objects/(Path(name).stem+'.o') for name in sorted(changed)]
run([pre+'ar','rcs',out/'b1-219.a',*changed_objs],'archive')
run(['python3',repo/'scripts/t8b_audit_switch_tls.py',out/'b1-219.a',out/'isa.json','--require-clean'],'isa')
# Independent auditor from 72cbf0d0 with documented negative-displacement predicate correction only.
auditor=repo/'docs/reports/b1-tso-rbp-fix-20261124/independent_audit.py'
for mode in ['structural','cfg']:
 run(['python3',auditor,src,out/(mode+'-audit.json'),*(['--cfg'] if mode=='cfg' else [])],mode+'-audit')
 audit=json.loads((out/(mode+'-audit.json')).read_text());assert audit['files']==466 and audit['unordered_rbp_base']['arm_sites']==0
(out/'candidate-corpus.rsp').write_text(''.join('"'+str(objects/(it['name']+'.o'))+'"\n' for it in inventory))
# Original staged bytes remain unchanged after all builds/audits.
assert all(hashfile(root/'objects'/(it['name']+'.o'))==it['object_sha256'] for it in inventory)
result=dict(files=466,changed_objects=219,identical_objects=247,barriers=8486,functions_unchanged=unchanged_functions,functions_changed=len({(r['file'],s['function']) for r in manifest['rows'] for s in r['sites']}),selection_matches_corrected_independent_baseline=True,only_register_free_insertions=True,compile_seconds=compile_seconds,originals_intact=True,builds=built,commands=commands)
(out/'results.json').write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k not in ['builds','commands']})
