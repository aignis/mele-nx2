"""Read-only final visual binding; never builds or runs the candidate."""
from pathlib import Path
import subprocess,json,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3291';O.mkdir(exist_ok=True)
def path(p):return Path(p.replace('/mnt/v/','V:/'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(c,p):return subprocess.check_output(['git','show',c+':'+p],stderr=subprocess.DEVNULL)
h=json.loads((R/'out/t3280/review-handoff.json').read_text());nro=path(h['nro']);expected='1a6e749b8c33ade1dce1d01306f27f3b1742c0f0239684cd18e59464abd6da35';assert sha(nro)==expected
selection=json.loads(path(h['selection']).read_text());handoff=json.loads(path(h['objects']).read_text());bank=json.loads(path(h['bank']).read_text());c=bank['commit'];checks=[]
for row in handoff['objects']:
 assert sha(path(row['path']))==row['sha256'];assert sha(path(row['receipt']))==row['receipt_sha256'];rec=json.loads(path(row['receipt']).read_text())
 selected=next((x for x in selection['objects'] if x['member']==row['member']),None)
 if selected:assert selected['sha256']==row['sha256']
 else:
  data=subprocess.check_output(['wsl','-d','Ubuntu','--','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',selection['archive']['archive'],row['member']]);assert hashlib.sha256(data).hexdigest()==row['sha256']
 for unit in rec['sources']:
  actual=hashlib.sha256(blob(c,unit['git_path'])).hexdigest();assert actual==unit['sha256_after']==unit['git_blob_sha256']
 checks.append(dict(member=row['member'],sha256=row['sha256'],receipt=row['receipt'],receipt_sha256=row['receipt_sha256']))
# Bind the selected HUD rasterizer and closure/timer inputs, including inherited objects.
inputs=[]
for row in selection['objects']+[selection['archive']['backend']]:
 if row['member']not in ['backend.cpp.o','lift_overlay.o','lift_capture_exit.o','lift_off_bench.o','lift_autobench.o','lift_session.o']:continue
 rec=json.loads(path(row['receipt']).read_text());assert sha(path(row['receipt']))==row['receipt_sha256'];assert sha(path(row['path']))==row['sha256']
 for u in rec['sources']+rec['headers']:
  gp=u.get('git_path','')
  if gp.endswith(('t8_fps_hud.h','lift_overlay.c','lift_capture_exit.c','lift_capture_exit.h','lift_off_bench.c','lift_off_bench.h','lift_autobench.c','lift_autobench.h','lift_session.c','lift_overlay.h')):
   assert hashlib.sha256(blob(c,gp)).hexdigest()==u['sha256_after'];inputs.append(dict(member=row['member'],path=gp,sha256=u['sha256_after']))
images=[]
for image in bank['images']:
 assert sha(path(image['path']))==image['sha256'];images.append(image)
# Existing bank generator and fixture prove the simulated monotonic-time gates.
fixture=blob(c,'scripts/t3261/fixture.c').decode('utf-8-sig');driver=(R/'out/t3280/bank/driver.py').read_text();assert '201999' in fixture and '202000' in fixture;assert 'hud.Presented(bank_visual_now_ns())' in driver
logs=[]
for case in ['normal','fail']:
 p=R/'out/t3280/bank'/(c[:12]+'-'+case)/'bank.log';text=p.read_text();assert 'LAUNCHER_CALLBACK' in text and 'original 100s deadline' in text and 'DRAW progress menu=0' in text;logs.append(dict(path=str(p),sha256=sha(p)))
assert sha(nro)==expected
result=dict(task='T3291',status='PASS_FINAL_OBJECT_SOURCE_IMAGE_BINDING',nro=str(nro),nro_sha256=expected,selection_sha256=sha(path(h['selection'])),bank_commit=c,objects=checks,selected_inputs=inputs,images=images,logs=logs,dwell='Existing QEMU bank uses synthetic monotonic time: final rasterizer Presented ack, exit denied at 1999ms and accepted at 2000ms. No wall-time/physical display dwell measured.',legibility='Pending manual inspection of final PNGs',limits='Source-equivalent Linux ARM64 bank; Switch NRO/objects not executed. Candidate unmodified and no recompilation performed.')
(O/'receipt.json').write_text(json.dumps(result,indent=2));print('PASS read-only binding; synthetic-time dwell only')
