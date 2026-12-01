"""Verify bank capture identity and live HUD evidence, then seal its archive."""
from pathlib import Path
import subprocess as sp,json,hashlib,zipfile,datetime
B=Path('/tmp/me1-build/t1669');O=Path('/mnt/v/masseffect/me1-sw2/out/profile-lifecycle-functional-bank');C='1e20cfd002db165c4b6f7c1eca14b74623b7e0ea'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(p):return sp.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',C+':'+p])
if not (B/'results.json').exists():
 B.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(O/'bank-capture.zip') as z:
  assert all((B/n).resolve().is_relative_to(B.resolve()) for n in z.namelist())
  z.extractall(B)
rows=json.loads((B/'results.json').read_text());selection=json.loads((B/'selection.json').read_text());identity=[]
for f in (B/'src').rglob('*'):
 if f.is_file():
  rel=f.relative_to(B/'src').as_posix();actual=sha(f.read_bytes());expected=sha(blob(rel));assert actual==expected,rel;identity.append(dict(path=rel,sha256=actual,blob_match=True))
recovered=O.parent/'profile-lifecycle-fix/recovered/guest_context.c';assert (B/'guest_context.c').read_bytes()==recovered.read_bytes()
assert sha(recovered.read_bytes())=='c4e3ef320962f435fc2cfbeada3fdf5f78c0d874c32a2baabf49342867713c8c'
commands=json.loads((B/'commands.json').read_text());objects=[]
for cmd in commands:
 if '-c' in cmd:
  src=Path(cmd[cmd.index('-c')+1]);obj=Path(cmd[cmd.index('-o')+1]);objects.append(dict(source=str(src),source_sha256=sha(src.read_bytes()),object=str(obj),object_sha256=sha(obj.read_bytes()),command=cmd))
for row in rows:
 mode=row['mode'];text=(B/('run-'+str(mode)+'.log')).read_text();f=row['footer']
 assert 'PF ARMED NONE mark=WAIT' in text
 if mode==1:
  assert 'PF RUN NONE mark=ACCEPT' in text and 'PF DONE NONE mark=ACCEPT' in text
  assert 'kind=2' in text and 'generation=2' in text
  assert f['lost']==0 and f['marker']==1 and f['mark_rejected']>=2
 elif mode in (2,6):assert 'PF PART FATAL' in text and 'profiler.first_fatal' in text
 else:assert 'PF FAIL START' in text and 'kind=3' in text and f['owner']==0 and f['ticks']==0
 assert ('guest-functions.bin' in [p.name for p in (B/row['directory']).iterdir()])==(mode==1)
selection.update(source_identity=identity,objects=objects,recovered_context=dict(path=str(recovered),sha256=sha(recovered.read_bytes()),status='inherited source verified against effective-sources.json; not a new Switch object'),compilers={c:sp.check_output([c,'--version']).decode().splitlines()[0] for c in ('gcc','g++')})
(B/'selection.json').write_text(json.dumps(selection,indent=2))
recipe=O.parent/'profile-lifecycle-fix/compose-recipe.json'
(B/'compose-comparison.json').write_text(json.dumps(dict(path=str(recipe),exists=recipe.exists(),status='PENDING_RECIPE_COMPARISON',selection_commit=C),indent=2))
for n in ('t1662-build-receipt.json','t1662-checks.json','functional-bank-recipe.txt'):(B/n).write_bytes((O.parent/'profile-lifecycle-fix'/n).read_bytes())
# Preserve source-level evidence of exact extraction and all generated test inputs.
with zipfile.ZipFile(O/'bank-capture.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in B.rglob('*'):
  if f.is_file():z.write(f,str(f.relative_to(B)))
f=O/'bank-capture.zip';index=dict(task='T1669',milestone=13,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='PASS_HOST_INTEGRATED_PROVISIONAL_SELECTION',commit=C,archive=f.name,sha256=sha(f.read_bytes()),bytes=f.stat().st_size,results=rows,committed_source_files=len(identity),new_host_objects=len(objects),recipe_comparison='PENDING',limits=['accelerated synthetic 45 s clock','native logical guest hooks replace ARM assembly bridge','Vulkan, Horizon sensors and driver reads explicitly mocked','session path supplied by host test directory; production writer/seal bodies used verbatim','consumer tested at T351::Create boundary; full buffer_cache and GPU not executed','no physical SD, GSV, PF_DRIVER, game or controller claim'])
(O/'index.json').write_text(json.dumps(index,indent=2));print(json.dumps(dict(status=index['status'],modes=len(rows),source_files=len(identity),host_objects=len(objects),archive_bytes=f.stat().st_size)))
