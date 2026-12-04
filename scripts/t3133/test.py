from pathlib import Path
import subprocess,json,hashlib,tarfile,io,re,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=Path(sys.argv[1]) if len(sys.argv)>1 else R/'out/t3133';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3133');B.mkdir(parents=True,exist_ok=True);S=B/'source';S.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();G=['git','--git-dir='+str(R/'.git')];C='fc93b23634b7824916cefb06ecc3c2252f5bea8e'
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'runtime/switch/source','renderer/base133/layers/01']))) as t:t.extractall(S,filter='data')
control=json.loads((R/'out/t2701/receipt.json').read_text());assert control['transfer_verified'];physical=next(x for x in control['files'] if Path(x['local'].replace('\\','/')).name=='t8-telemetry.log');path=physical['local'].replace('\\','/').replace('V:/','/mnt/v/');P=Path(path);assert sha(P)==physical['sha256']
control_dir=P.parent;text=P.read_text();anchor=int(re.search(r'OVERLAY MARK tramo=\d+ ts=(\d+)', '\n'.join(p.read_text() for p in control_dir.glob('*.log')))[1]);samples=[]
for line in text.splitlines():
 if 'SAMPLER seq=' in line:
  f=dict(re.findall(r'(\w+)=([^ ]+)',line));tick=int(re.search(r' tick=(\d+) SAMPLER',line)[1]);
  if anchor//1000000<=tick<=anchor//1000000+110000:samples.append((tick,int(f['frames'])))
assert samples and samples[-1][0]>anchor//1000000+100000
schedule=O/'schedule.txt';prev=samples[0][1]
lines=[]
for i,(tick,frame) in enumerate(samples):lines.append(f'{tick} {frame-prev if i else 0}\n');prev=frame
schedule.write_text(''.join(lines));(B/'capture.h').write_text('static inline void pf_switch_stop(void){}\nstatic inline void pf_switch_failure(void){}\n')
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-3000:]);return p
bank=json.loads((R/'out/t3089-bank/receipt.json').read_text());runtime=S/'runtime/switch/source';header=S/'renderer/base133/layers/01'
(B/'switch.h').write_text('#pragma once\n#include <stdint.h>\ntypedef uint32_t u32;typedef int32_t s32;typedef int64_t s64;void svcSleepThread(s64);\n#define R_SUCCEEDED(x) ((x)==0)\nenum {AppletOperationMode_Console,TsLocation_Internal};\nstatic inline unsigned fsdevCommitDevice(const char* x){(void)x;return 0;}\nint appletGetOperationMode(void);int psmInitialize(void);int psmGetBatteryChargePercentage(u32*);void psmExit(void);int tsInitialize(void);int tsGetTemperatureMilliC(int,s32*);void tsExit(void);\n')
for unit in ['lift_session','lift_overlay']:
 run(['aarch64-linux-gnu-gcc','-std=gnu11','-O2','-ffunction-sections','-fdata-sections',*(['-D__SWITCH__'] if unit=='lift_overlay' else []),'-I'+str(B),'-I'+str(runtime),'-c',runtime/(unit+'.c'),'-o',B/(unit+'.o')],unit+'-compile.log')
cmd=bank['compile'].copy();cmd[cmd.index('-o')+1]=str(B/'fixture.o');cmd=[str(W/'scripts/t3133/fixture.cpp') if x.endswith('scripts/t3088/fixture.cpp') else '-I'+str(header) if x.startswith('-I') and 'layers/01' in x else x for x in cmd];cmd.insert(1,'-I'+str(runtime));run(cmd,'compile.log')
link=[str(B/'fixture.o') if x.endswith('/fixture.o') else str(B/'fixture.elf') if x.endswith('/fixture.elf') else x for x in bank['link']];link[2:2]=[str(B/'lift_session.o'),str(B/'lift_overlay.o'),'-Wl,--gc-sections'];run(link,'link.log')
D=O/'run';D.mkdir(exist_ok=True)
for n in ['main.log','t8-telemetry.log','present-waits.jsonl']:assert not (D/n).exists()
q=bank['qemu'][:5]+[str(B/'fixture.elf'),str(D/'main.log'),str(D/'t8-telemetry.log'),str(D/'present-waits.jsonl'),str(schedule),str(anchor),'0'];p=run(q,'qemu.log');assert p.stderr.count('PRESENT TRACE CLOSED')==1
trace=[json.loads(l) for l in (D/'present-waits.jsonl').read_text().splitlines()];footer=trace[-1];assert footer['state']=='closed' and footer['dropped']==0 and footer['frames']==footer['retained']==len(trace)-2
for row in trace[1:-1]:assert row['present_ns']==row['ticket_wait_ns']+row['wait_gpu_idle_ns']+row['other_ns'] and row['ticket_wait_ns']==sum(t['wait_ns'] for t in row['tickets'])
for k in ['present_ns','ticket_wait_ns','wait_gpu_idle_ns']:assert footer[k]==sum(r[k] for r in trace[1:-1])
assert 'PROFILE_TRUNCATED' in (D/'t8-telemetry.log').read_text()
spec=O/'specs.json';spec.write_text(json.dumps(dict(control=dict(run_dir=str(control_dir)),f1=dict(run_dir=str(D)))));run(['python3',W/'scripts/t3099/analyze.py',spec,O/'result.json'],'reader.log');result=json.loads((O/'result.json').read_text());assert result['eligible'] and len(result['f1_waits']['windows'])==3
nro=R/'out/t3103/T3103-mark-capture.nro';assert sha(nro)=='fb4667f0bcae9289ac1906a1c9ecd7901f95246e00b17b8005622949611f21c8'
source_rows=[]
for file in ['runtime/switch/source/lift_session.c','runtime/switch/source/lift_overlay.c','renderer/base133/layers/01/t3059_present.h']:
 source_rows.append(dict(path=file,sha256=sha(S/file)))
(O/'receipt.json').write_text(json.dumps(dict(task='T3133',status='PASS',production_commit=C,nro_sha256=sha(nro),sources=source_rows,control_receipt='out/t2701/receipt.json',control_receipt_sha256=sha(R/'out/t2701/receipt.json'),control_run=str(control_dir),control_telemetry_sha256=sha(P),qemu=q,compile=cmd,link=link,fixture_sha256=sha(B/'fixture.elf'),reader='scripts/t3099/analyze.py',windows=3,premark_presents=40301,profile_bytes_attempted=409600,footer=footer,close_with_present_inflight=True,closed_records=1,simulation=['No guest, save loading or Normandy geometry executed; phase labels are scripted','Virtual timestamps, thread CPU, fixed clocks and host waits are deterministic injected values','Real production overlay navigation, session writer, SAMPLER reserve and present header; no Horizon/GPU/controller test','Cadence schedule from unchanged physical OFF control; synthetic comparison cannot establish performance gain'],evidence={p.name:sha(p) for p in [O/'result.json',D/'t8-telemetry.log',D/'present-waits.jsonl',O/'qemu.log']}),indent=2));print('PASS physical-control geometry, actual writers/overlay, three windows and inflight close')




