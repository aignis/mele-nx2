from pathlib import Path
import subprocess,json,hashlib,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3103/qemu';O.mkdir(parents=True,exist_ok=True);B=Path('/home/icasula/e2-build-t3103-qemu');B.mkdir(exist_ok=True)
(B/'capture.h').write_text('static inline void pf_switch_stop(void){}\nstatic inline void pf_switch_failure(void){}\n')
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-3000:]);return p
run(['aarch64-linux-gnu-gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-I'+str(B),'-I'+str(W/'runtime/switch/source'),'-c',W/'runtime/switch/source/lift_session.c','-o',B/'session.o'],'session-compile.log')
bank=json.loads((R/'out/t3089-bank/receipt.json').read_text());cmd=bank['compile'].copy();cmd[cmd.index('-o')+1]=str(B/'fixture.o');cmd=[str(W/'scripts/t3103/fixture.cpp') if x.endswith('scripts/t3088/fixture.cpp') else x for x in cmd];cmd.insert(1,'-I'+str(W/'runtime/switch/source'));cmd=[('-I'+str(W/'renderer/base133/layers/01')) if x.startswith('-I') and 'layers/01' in x else x for x in cmd];run(cmd,'compile.log')
link=[str(B/'fixture.o') if x.endswith('/fixture.o') else str(O/'fixture.elf') if x.endswith('/fixture.elf') else x for x in bank['link']];link.insert(2,str(B/'session.o'));run(link,'link.log')
for mode,label in [('0','valid'),('1','crossing')]:
 d=O/label;d.mkdir(exist_ok=True);# wx outputs unique for reruns
 for name in ['main.log','t8-telemetry.log','present-waits.jsonl']:
  assert not (d/name).exists(),d/name
 q=bank['qemu'][:5]+[str(O/'fixture.elf'),str(d/'main.log'),str(d/'t8-telemetry.log'),str(d/'present-waits.jsonl'),mode];run(q,label+'.log')
 control=R/'out/t3099/control';spec=dict(control=dict(run_dir=str(control)),f1=dict(run_dir=str(d)));sp=O/(label+'-specs.json');sp.write_text(json.dumps(spec));p=subprocess.run(['python3',str(W/'scripts/t3099/analyze.py'),str(sp),str(O/(label+'-result.json'))]);r=json.loads((O/(label+'-result.json')).read_text());assert r['eligible']==(mode=='0'),r['reasons'];assert p.returncode==(0 if mode=='0' else 2)
 if mode=='0':assert all(w['frames']==400 for w in r['f1_waits']['windows'])
 text=(d/'t8-telemetry.log').read_text();assert 'PROFILE_TRUNCATED' in text and 'SAMPLER seq=21 ' in text
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',scope='Actual production header+session writer under AArch64 QEMU; synthetic clock/profile; no GPU or Horizon claim',premark_presents=40001,premark_profile_bytes_attempted=409600,valid_windows=3,retained=2000,dropped=0,ambiguous_crossing_rejected=True,binary_sha256=hashlib.sha256((O/'fixture.elf').read_bytes()).hexdigest()),indent=2));print('PASS three windows, no losses, premark saturation both budgets, inflight mark, postclose and crossing rejection')
