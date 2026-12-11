"""WSL: python3 scripts/t3101/test.py; reuses frozen T3089 toolchain and T3099 telemetry bank."""
from pathlib import Path
import subprocess,json,hashlib,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3101';O.mkdir(exist_ok=True);B=Path('/home/icasula/e2-build-t3101');B.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
producer=json.loads((R/'out/t3089-build/handoff.json').read_text())['source_commit'];header='renderer/base133/layers/01/t3059_present.h';blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',producer+':'+header]);assert (W/header).read_bytes().replace(b'\r\n',b'\n')==blob;(B/'t3059_present.h').write_bytes(blob)
bank=json.loads((R/'out/t3089-bank/receipt.json').read_text());cmd=bank['compile'].copy();cmd[cmd.index('-o')+1]=str(B/'fixture.o');cmd=[str(W/'scripts/t3101/fixture.cpp') if x.endswith('scripts/t3088/fixture.cpp') else '-I'+str(B) if x.startswith('-I') and 'layers/01' in x else x for x in cmd]
def run(cmd,name):
 p=subprocess.run(cmd,capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr);return p
run(cmd,'compile.log');link=[str(B/'fixture.o') if x.endswith('/fixture.o') else str(O/'fixture.elf') if x.endswith('/fixture.elf') else x for x in bank['link']];run(link,'link.log');qemu=bank['qemu'][:5]+[str(O/'fixture.elf'),str(O/'present-waits.jsonl')];run(qemu,'qemu.log')
specs={}
for label in ('control','f1'):
 target=O/label;target.mkdir(exist_ok=True);text=(R/'out/t3099'/label/'t8-telemetry.log').read_text()
 if label=='f1':
  text=re.sub(r'present_bridge_valid=1','present_bridge_valid=0',text)
  text=re.sub(r'(present_before=|present_after=|frames=)(\d+)',lambda m:m[1]+str(int(m[2])+40001),text)
  # The actual saturated production trace, not a hand-edited footer.
  (target/'present-waits.jsonl').write_bytes((O/'present-waits.jsonl').read_bytes())
 (target/'t8-telemetry.log').write_text(text);specs[label]=dict(run_dir=str(target))
sp=O/'specs.json';sp.write_text(json.dumps(specs,indent=2));p=subprocess.run(['python3',str(W/'scripts/t3099/analyze.py'),str(sp),str(O/'result.json')]);r=json.loads((O/'result.json').read_text());assert p.returncode==2 and not r['eligible'];assert all(t['eligible'] for t in r['telemetry'].values()) and not r['f1_waits']['eligible']
# Direct trace reader also rejects actual loss, independent of boundary rejection.
import importlib.util
s=importlib.util.spec_from_file_location('reader',W/'scripts/t3088/analyze.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
try:m.invocation(O/'present-waits.jsonl')
except ValueError as e:assert str(e)=='trace losses'
else:raise AssertionError('loss accepted')
footer=json.loads((O/'present-waits.jsonl').read_text().splitlines()[-1]);assert footer['retained']==40000 and footer['dropped']==2101
receipt=dict(status='PASS_REPRODUCED_WINDOW_INVALIDATION',producer_commit=producer,header_sha256=sha(B/'t3059_present.h'),capacity=40000,consumption='Every End of lift_vc_present from backend initialization Start; menus/loading and failures also consume; no marker reset or config gate.',first_drop_invocation=40001,boundary_at_capacity=True,boundary_after_first_drop=False,footer=footer,post_exhaustion_mark='Synthetic persisted marker after invocation40001; telemetry #834 windows remain valid, all wait windows rejected',wait_reasons=r['f1_waits']['reasons'],compile=cmd,link=link,qemu=qemu,binary_sha256=sha(O/'fixture.elf'),minimum_proposal='Do not upload unchanged for a potentially saturated run. Arm/reset recording at persisted marker (under mutex at idle boundary), preserve exact mapping, and ensure bounded capture through final95s boundary with headroom; close before later overflow. Recompile backend, test arm/active/drops/closure and recompose/review/ISA. Increasing capacity alone does not bound unknown pre-marker delay.',limits='QEMU real frozen header with synthetic clock; no physical FPS or delay measurement')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print('PASS: 40000 retained; first drop40001; post-exhaustion marker invalidates all wait windows; #834 telemetry stays eligible')
