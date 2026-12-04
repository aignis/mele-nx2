from pathlib import Path
import subprocess,time,json,importlib.util
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3134');O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3134');B.mkdir(parents=True,exist_ok=True)

TASK=W
import tarfile,io,hashlib,uuid
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];PRODUCER='5edb68584a966be4ddebc0a66acf605886b4d23c';READER='0d723356a447c3f9260a60d7b20e5f5036c1c203'
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3125';EXPECTED='c429284870254fef524a92a92bb680b39904ff3a07eab875f0727cb6eec9118f'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(C/'T3125-manual-ticket-cpu.nro')==EXPECTED
W=B/'source';W.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',PRODUCER,'renderer/base133','runtime/switch/source','scripts/t3080','scripts/t3077']))) as archive:archive.extractall(W,filter='data')
# Freeze production source linkage through actual selected object receipts.
source_rows=[]
objects=json.loads((C/'delta.json').read_text())['rows']
# Also bind the inherited HUD object's receipt selected by T3084.
objects+=json.loads((R/'out/t3082/objects.json').read_text())['objects']
for obj in objects:
 receipt=Path(obj['receipt']);assert sha(receipt)==obj['receipt_sha256'];rec=json.loads(receipt.read_text())
 for x in rec['sources']+rec['headers']:
  candidate=W/x['git_path']
  if candidate.exists():
   if sha(candidate)!=x['git_blob_sha256']:
    assert not any(row['path']==x['git_path'] for row in source_rows),'Conflicting selected header versions'
    candidate.write_bytes(subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]))
   assert sha(candidate)==x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x['git_path']
   source_rows.append(dict(path=x['git_path'],sha256=sha(candidate),receipt=str(receipt),receipt_sha256=sha(receipt)))
(O/'source-binding.json').write_text(json.dumps(source_rows,indent=2))
reader=O/'reader-t3129.py';reader.write_bytes(subprocess.check_output(G+['show',READER+':scripts/t3129/analyze.py']))

def block(s,start):
 i=s.index(start);j=s.index('{',i);n=1;k=j+1
 while n:n+=(s[k]=='{')-(s[k]=='}');k+=1
 return s[i:k]
allocator=block((W/'renderer/base133/layers/09/liverpool.cpp').read_text(),'u64 Liverpool::SubmitOwnedGfx(')
base=(W/'scripts/t3080/allocator.inc').read_text(encoding='utf-8-sig').replace(' u64 SubmitOwnedGfx(', ' void Drain();u64 SubmitOwnedGfx(')
base=base.replace('bool IsSubmitComplete(u64){return false;}bool WaitSubmitTicket(u64){return false;}','u64 completed{};bool IsSubmitComplete(u64 t){return t<=completed;}bool WaitSubmitTicket(u64 t){return IsSubmitComplete(t);}')
base=base.replace('{co_return;}', '{T3018::Packet packet(0,0xc0001000);volatile unsigned acc=0;for(unsigned i=0;i<10000;++i)acc=acc+i;co_return;}',1)
cpp='#include "t3018_profile.h"\n'+base+allocator.replace('Liverpool::','Gpu::')+'\n'+(TASK/'scripts/t3134/fixture.cpp').read_text()
overlay=(W/'runtime/switch/source/lift_overlay.c').read_text()
facade=block(overlay,'uint32_t lift_overlay_runtime_input(')
prefix='''#include "lift_overlay.h"
#include <string.h>
#include <stdio.h>
extern void lift_r0v3_ack_status(void) __attribute__((weak));
extern unsigned lift_overlay_diagnostic_count(void) __attribute__((weak));
extern void lift_overlay_diagnostic_line(unsigned,char*,size_t) __attribute__((weak));
static LiftOverlay g_ui;
static unsigned g_revision,g_open,g_submenu,g_selected,g_marker,g_refresh_ms,g_hud,g_apm,g_fps,g_resolution_pending,g_resolution_applied;
static void runtime_save(void){}
void lift_overlay_log(const char *fmt,...){(void)fmt;}
void bank_init(void){lift_overlay_init(&g_ui);}
'''
(B/'facade.c').write_text(prefix+facade)
for src,name in [(W/'runtime/switch/source/lift_overlay.c','overlay'),(B/'facade.c','facade')]:
 subprocess.run(['aarch64-linux-gnu-gcc','-O1','-g','-I'+str(W/'runtime/switch/source'),'-c',str(src),'-o',str(B/(name+'.o'))],check=True)
(B/'trigger.cpp').write_text(cpp)
(O/'allocator-source.cpp').write_text(allocator)
cmd=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O1','-g','-pthread','-nostdinc++','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-I'+str(W/'renderer/base133/layers/01'),str(B/'trigger.cpp'),str(B/'overlay.o'),str(B/'facade.o'),'-I'+str(W/'runtime/switch/source'),*[str(W/'runtime/switch/source/t2736'/p) for p in ['capture.cpp','profile.cpp','cpu_sample.cpp']],'-o',str(B/'trigger')]
objects=[str(B/'overlay.o'),str(B/'facade.o')]
for i,src in enumerate([B/'trigger.cpp',*[W/'runtime/switch/source/t2736'/p for p in ['capture.cpp','profile.cpp','cpu_sample.cpp']]]):
 c=cmd[:cmd.index(str(B/'trigger.cpp'))]+['-I'+str(W/'runtime/switch/source'),'-c',str(src),'-o',str(B/(str(i)+'.o'))]
 p=subprocess.run(c,capture_output=True,text=True);(O/(str(i)+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;objects.append(str(B/(str(i)+'.o')))
subprocess.run(['aarch64-linux-gnu-gcc','-pthread',*objects,'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(B/'trigger')],check=True)
import uuid
run_dir=B/('run-'+uuid.uuid4().hex);run_dir.mkdir()
p=subprocess.run(['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(B/'trigger')],cwd=run_dir,capture_output=True,text=True,timeout=60);(O/'trigger.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
spec=importlib.util.spec_from_file_location('pm4',W/'scripts/t3077/read.py');pm4=importlib.util.module_from_spec(spec);spec.loader.exec_module(pm4)
f=next((run_dir/'sdmc:/switch').glob('*.partial'));x=pm4.read(f)
assert x['submits']==3 and [p['ticket'] for p in x['rows']]==[110,111,112] and {p['frame'] for p in x['rows']}=={10,11,12},x
(O/'admission-analysis.json').write_text(json.dumps(x,indent=2))
spec=importlib.util.spec_from_file_location('reader',reader);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
y=mod.run(run_dir);(O/'reader-result.json').write_text(json.dumps(y,indent=2));assert y['status']=='COMPLETE',y
assert len(y['captures'])==1
capture=y['captures'][0];assert {t['ticket'] for t in capture['tickets']}=={110,111,112};assert not capture['loss'] and not capture['issues']
raw=json.loads(Path(capture['file']).read_text());rr=[r for r in raw['segments'] if r['kind']==0];assert len(rr)==6 and all(r['first_frame'] in (0,1,2) and r['last_frame'] in (0,1,2) for r in rr)
assert all(t['segments']==2 and t['complete'] for t in capture['tickets'])
import shutil
saved=O/('run-'+uuid.uuid4().hex);shutil.copytree(run_dir,saved)
# Run the unchanged reader CLI on the preserved outputs, too.
subprocess.run(['python3',str(reader),str(saved),str(O/'preserved-reader-result.json')],check=True)
assert sha(C/'T3125-manual-ticket-cpu.nro')==EXPECTED
receipt=dict(task='T3134',status='PASS_QEMU_MANUAL_LIFECYCLE',nro_sha256=EXPECTED,producer=PRODUCER,source_binding_sha256=sha(O/'source-binding.json'),reader_commit=subprocess.check_output(G+['rev-parse',READER],text=True).strip(),reader_sha256=sha(reader),premark_frames=9,postmark_frames=3,tickets=[110,111,112],admission_frames=[10,11,12],resumed_segments=len(rr),reader_status=y['status'],loss=False,issues=[],binary_sha256=sha(B/'trigger'),preserved_run=str(saved),evidence={p.name:sha(p) for p in [O/'admission-analysis.json',O/'reader-result.json',O/'preserved-reader-result.json',O/'trigger.log']},simulated=['Menus/loading/scene are synthetic; no game save or real Normandy scene','Synthetic graphics coroutine and controlled frame/presentation poll boundaries; no GPU or Owners replay','Actual overlay input facade; persistence callback is stubbed','AArch64 Linux QEMU with CLOCK_THREAD_CPUTIME_ID; no Horizon ThreadTickCount permission or physical performance validation'],real=['Config bytes31 0a and scene file gate present before startup arm','Overlay chord/navigation/A calls real runtime_input and ack_status','Actual owned queue and SubmitOwnedGfx ticket allocator, capture/profile/segments code from pinned source','Actual CP resume boundary sequence and unchanged T3129 reader'],compile_template=cmd)
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print('PASS T3134',EXPECTED,flush=True)
