import json,subprocess,tarfile,io,hashlib,time,importlib.util
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3222';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3222');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sel=json.loads((R/'out/t3216/link-selection.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive','5422f6d2','runtime/switch/source'])))as t:t.extractall(S,filter='data')
for row in sel['objects']:
 if row['member'] not in ['t3161_joint.o','lift_capture_exit.o','lift_session.o','t3187_frame.o']:continue
 rec=json.loads(Path(row['receipt']).read_text())
 for r in rec['sources']+rec['headers']:
  if r.get('origin')!='git':continue
  dest=S/r['git_path'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(G+['show',r['commit']+':'+r['git_path']]))
(S/'runtime/switch/source/lift_capture_exit.h').write_bytes(subprocess.check_output(G+['show','2dcb7b4b:runtime/switch/source/lift_capture_exit.h']))
src=S/'runtime/switch/source';(B/'capture.h').write_text('static inline void pf_switch_stop(void){}\nstatic inline void pf_switch_failure(void){}\n')
s=(W/'scripts/t3211/fixture.cpp').read_text();s='''#include "lift_session.h"
extern "C" uint64_t lift_r0v3_done3_cut_count() noexcept{return 3;}
'''+s
s='\n'.join(l for l in s.splitlines()if not any(x in l for x in ['extern "C" const char* lift_session_build','extern "C" const char* lift_session_run','extern "C" int lift_session_path']))
s=s.replace('int main(){','int main(int argc,char** argv){assert(argc==3);assert(lift_session_reserve(argv[1],argv[2],100,200));lift_session_log_line("OVERLAY MARK tramo=2 ts=999");printf("DIR=%s\\n",lift_session_directory());')
fixture=B/'fixture.cpp';fixture.write_text(s);objects=[]
def run(cmd,name,**kw):
 p=subprocess.run(cmd,capture_output=True,text=True,**kw);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-3000:]);return p.stdout
for p in [src/'lift_session.c',src/'lift_capture_context.c',src/'lift_capture_exit.c',src/'t3161_joint.cpp',src/'t3187_frame.cpp',fixture]:
 obj=B/(p.stem+'.o');cpp=p.suffix=='.cpp'
 if cpp:
  cmd=json.loads((R/'out/t3089-bank/receipt.json').read_text())['compile'];cmd=[('-I'+str(src))if x.startswith('-I')else x for x in cmd];cmd[cmd.index('-c')+1]=str(p);cmd[cmd.index('-o')+1]=str(obj);cmd+=['-ffunction-sections','-fdata-sections']
 else:cmd=['aarch64-linux-gnu-gcc','-std=gnu11','-O1','-ffunction-sections','-fdata-sections','-I'+str(B),'-I'+str(src),'-c',str(p),'-o',str(obj)]
 run(cmd,p.stem+'-compile.log');objects.append(str(obj))
elf=O/'identity.elf';run(['aarch64-linux-gnu-gcc','-pthread','-Wl,--gc-sections',*objects,'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(elf)],'link.log')
(O/'compiled-sources.json').write_text(json.dumps([dict(path=str(p),sha256=sha(p))for p in [src/'lift_session.c',src/'lift_capture_context.c',src/'lift_capture_exit.c',src/'t3161_joint.cpp',src/'t3187_frame.cpp',fixture]],indent=2))
nro=R/'out/t3216/T3158-T3216-ME1.nro';build=nro.read_bytes()[0x40:0x50].hex();root=O/('runs-'+str(time.time_ns()));root.mkdir();runs=[]
for i in range(2):
 out=run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(elf),str(root),build],str(i)+'.log');directory=Path(next(l[4:]for l in out.splitlines()if l.startswith('DIR=')));runs.append(directory)
spec=importlib.util.spec_from_file_location('session',W/'scripts/t3181/run.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);reports=[]
for i,d in enumerate(runs):
 trace=d/'joint-main.jsonl';identity=json.loads(trace.read_text().splitlines()[0]);assert identity['build']==build
 sp=dict(nro=str(nro),nro_sha256=sha(nro),run=identity['run'],marker=identity['marker'],capture=identity['capture'],generation=identity['generation'],session_log=str(d/'emergency.log'),overlay_log=str(d/'emergency.log'),joint_trace=str(trace));spfile=O/(str(i)+'-spec.json');spfile.write_text(json.dumps(sp));ep=O/(str(i)+'-evidence.json');ep.write_text(json.dumps(dict(nro_sha256=sha(nro),identity_spec=str(spfile),joint_trace=str(trace))));rr=m.run(nro,sha(nro),O/('read-'+str(i)),ep);assert rr['results']['identity_spec']['identity_verified'];reports.append(identity)
assert reports[0]['run']!=reports[1]['run'];foreign=json.loads((O/'0-spec.json').read_text());foreign['joint_trace']=str(runs[1]/'joint-main.jsonl');fp=O/'foreign-spec.json';fp.write_text(json.dumps(foreign));ep=O/'foreign-evidence.json';ep.write_text(json.dumps(dict(nro_sha256=sha(nro),identity_spec=str(fp))));bad=m.run(nro,sha(nro),O/'foreign',ep);assert any('producer identity does not match' in r for r in bad['missing'])
(O/'result.json').write_text(json.dumps(dict(status='PASS_REAL_SESSION_RESERVE_AND_FOREIGN_RUN_REJECTION',runs=[str(d)for d in runs],identities=reports,foreign_rejected=bad['missing'],scope='Actual candidate session reserve/start/path/log, context and reconciled writer in Linux AArch64 QEMU. Caller supplies candidate header build and deterministic entropy. lift_log_open_sd, Switch loader _start mapping/randomGet64/fsdevMountSdmc not executed; sampler/presentation mocked; no full NRO execution.'),indent=2));print('PASS real reserve distinct runs, original identity accepted, original other-run file rejected')


