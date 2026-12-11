"""Run actual T3213 capture/allocator with reconciled writer and E1 collector."""
import subprocess,json,tarfile,io,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3216';B=Path('/tmp/me1-build/t3216');S=B/'bank-source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];c=json.loads((O/'plan.json').read_text())['commit']
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive','5422f6d2','scripts','runtime/switch/source','renderer/base133/layers','renderer/switch_videocore/diagnostics']))) as t:t.extractall(S,filter='data')
plan=json.loads((O/'plan.json').read_text())
for r in plan['units'][0]['mapping']:
 gp=r['git_path'];(S/gp).write_bytes(subprocess.check_output(G+['show',c+':'+gp]))
(S/'runtime/switch/source/lift_overlay.c').write_bytes(subprocess.check_output(G+['show','332583aa:runtime/switch/source/lift_overlay.c']))
for name in ['t3187_frame.cpp','t3187_ledger.h']:(S/'runtime/switch/source'/name).write_bytes(subprocess.check_output(G+['show','7cb1c622:runtime/switch/source/'+name]))
selected=json.loads((O/'link-selection.json').read_text());collector=next(r for r in selected['objects']if r['member']=='t3187_frame.o');receipt=json.loads(Path(collector['receipt']).read_text())
for row in receipt['sources']+receipt['headers']:
 if row.get('origin')!='git':continue
 gp=row['git_path'];dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(G+['show',row['commit']+':'+gp]))
fixture=S/'scripts/t3213/fixture.cpp';s=fixture.read_text();s=s.replace('static uint64_t now=100;','static uint64_t now=100;static FILE* events;static unsigned event_sequence,done_count;\nextern "C" void bank_event_cut(){fprintf(events,"{\\"sequence\\":%u,\\"kind\\":\\"CUT\\"}\\n",++event_sequence);fflush(events);}\n');s=s.replace('\n bank_trace_start();',' events=fopen("events.jsonl","w");assert(events);bank_trace_start();');s=s.replace('completed=ticket;T2736::Emit','completed=ticket;if(ticket>=102&&++done_count==3){fprintf(events,"{\\"sequence\\":%u,\\"kind\\":\\"DONE3\\",\\"ticket\\":%llu}\\n",++event_sequence,(unsigned long long)ticket);fflush(events);}T2736::Emit');fixture.write_text(s)
stubs=S/'scripts/t3213/stubs.cpp';s=stubs.read_text();s=s.replace('static bool cpu_error;','extern "C" void bank_event_cut();\nstatic bool cpu_error;');s=s.replace('static uint64_t ticks=100,wall=1000000;','bank_event_cut();static uint64_t ticks=100,wall=1000000;');s+='''
#include "lift_frame_accounting.h"
static uint64_t frame_ticks=100,frame_wall=1000000;
extern "C" int lift_threads_frame_main(LiftFrameThread* p,int){*p={7,7,1,frame_ticks,31250000,frame_wall,frame_wall,-1,0,0};return 1;}
extern "C" int lift_threads_frame_all(LiftFrameThread* p,size_t){lift_threads_frame_main(p,0);frame_ticks+=10;frame_wall+=1000000;return 1;}
extern "C" int lift_threads_frame_one(uint32_t,int32_t,int32_t,uint64_t,LiftFrameThread* p){return lift_threads_frame_main(p,0);}
''';stubs.write_text(s)
# Route E1 output separately; original fixture collapses all other session outputs.
s=fixture.read_text().replace('strcmp(name,"joint-main.jsonl")==0||','strcmp(name,"frame-cpu-waits.jsonl")==0||strcmp(name,"joint-main.jsonl")==0||');fixture.write_text(s)
p=S/'scripts/t3213/test.py';s=p.read_text();s=s[:s.index("O=Path('/mnt/v/masseffect/me1-sw2/out/t3213');tests=")];s=s.replace("['complete','late-tail','missing-C3','five-cuts','cpuerror','noobs','cut','writefail','inflight']","['complete','late-tail','missing-C3']")
s=s.replace("(TASK/'scripts/t3213/stubs.cpp','joint-stubs')", "(TASK/'scripts/t3213/stubs.cpp','joint-stubs'),(W/'runtime/switch/source/t3187_frame.cpp','E1-collector')")
s=s.replace("s=s.replace('out/t3157','out/t3213').replace('/tmp/me1-build/t3157','/tmp/me1-build/t3213')","s=s.replace('out/t3157','out/t3216').replace('/tmp/me1-build/t3157','/tmp/me1-build/t3216/bank')")
p.write_text(s);subprocess.run(['python3',str(p)],check=True)
(O/'bank-sources.json').write_text(json.dumps(dict(writer_commit=c,writer_sha256=__import__('hashlib').sha256((S/'runtime/switch/source/t3161_joint.cpp').read_bytes()).hexdigest(),capture_commit='5422f6d2',collector_commit=receipt['sources'][0]['commit'],event_scope='Bank logs third distinct DONE before dispatch and every actual writer cut callback. CPU SDK/presentation/scene mocked; real capture/writer/collector/exit.'),indent=2))






