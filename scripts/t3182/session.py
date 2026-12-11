"""T3137 lifecycle with available current CP writers. Final joint runner pending.
python scripts/t3182/session.py OUTPUT_DIR
Writes original producer files and a manifest for T3181, always incomplete until
joint hooks/exporter/session identity/HUD are supplied by the final producers.
"""
import argparse,hashlib,importlib.util,json,subprocess,shutil,time
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def block(text,start):
 i=text.index(start);j=text.index('{',i);n=1;k=j+1
 while n:n+=(text[k]=='{')-(text[k]=='}');k+=1
 return text[i:k]
def session(out):
 out.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3182')/str(time.time_ns());B.mkdir(parents=True);src=W/'runtime/switch/source';inc=W/'renderer/base133/layers/01';old=R/'out/t3137'
 def execute(cmd,name,**kw):
  p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,**kw);(out/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2000:]);return p
 prior=json.loads((old/'receipt.json').read_text())
 cpp=(old/'bank-trigger.cpp').read_text();(B/'trigger.cpp').write_text(cpp)
 facade=(old/'bank-facade.c').read_text().split('uint32_t lift_overlay_runtime_input(')[0]
 facade+='\nextern void lift_vc_present_mark(void) __attribute__((weak));\nvoid lift_profile_mark(uint64_t ms){(void)ms;}\n'
 facade+=block((src/'lift_overlay.c').read_text(),'uint32_t lift_overlay_runtime_input(')
 (B/'facade.c').write_text(facade)
 objects=[]
 for source,name in [(src/'lift_overlay.c','overlay'),(B/'facade.c','facade'),(src/'lift_capture_exit.c','exit')]:
  obj=B/(name+'.o');execute(['aarch64-linux-gnu-gcc','-std=c11','-D_POSIX_C_SOURCE=200809L','-O1','-I'+str(src),'-c',source,'-o',obj],name+'.log');objects.append(obj)
 flags=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O1','-pthread','-nostdinc++','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-I'+str(inc),'-I'+str(src)]
 for i,source in enumerate([B/'trigger.cpp',*[src/'t2736'/p for p in ('capture.cpp','profile.cpp','cpu_sample.cpp')]]):
  obj=B/(str(i)+'.o');execute(flags+['-c',source,'-o',obj],str(i)+'.log');objects.append(obj)
 execute(['aarch64-linux-gnu-gcc','-pthread',*objects,'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',B/'session'],'link.log')
 run=out/'producer-files';run.mkdir();execute(['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',B/'session'],'session.log',cwd=run,timeout=60)
 s=importlib.util.spec_from_file_location('cp',W/'scripts/t3129/analyze.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);result=m.run(run);assert result['status']=='COMPLETE'
 assert {t['ticket'] for c in result['captures'] for t in c['tickets']}=={110,111,112}
 (out/'cp-result.json').write_text(json.dumps(result,indent=2)+'\n')
 report=dict(task='T3182',status='AVAILABLE_CP_PATH_PASS_JOINT_DEPENDENCY_MISSING',reused='T3137 f717aeeb fixture; regenerated overlay facade and current CP writer sources',harness_sha256={n:sha(old/n) for n in ('bank-trigger.cpp','bank-facade.c')},steps=['synthetic menu/load:9 premark frames','real overlay mark','three tickets110/111/112','ordered CP writer stop'],first_dependency=dict(stage='mark/capture begin',missing='E3 joint begin/cut/end + exclusive exporter in current capture producer; no main/present identity stream emitted'),not_executed=['joint-session finalization','revision-carrying final HUD present','launcher return'],source_hashes={p:sha(src/p) for p in ('t2736/capture.cpp','t2736/profile.cpp','t2736/cpu_sample.cpp','t2736/segments.inc','lift_overlay.c','lift_capture_exit.c')},producer_files={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()},segments_run=str(run),nro_sha256=None,limitations=['Harness graphics/menus/scene and main sampler marker sink simulated; no physical Normandy or NRO execution','Current source CP writers compiled, but not yet bound to final joint NRO objects','No stitching of separate T3161/T3157 traces into a supposed single session'])
 (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status']);return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--candidate-report',type=Path);a=p.parse_args()
 if a.candidate_report:
  report=json.loads(a.candidate_report.read_text());assert sha(report['nro'])==report['nro_sha256'];assert report['NRO_executed'] is False;print(report['status']);print('Producer session only; no NRO boot, graphics or Horizon return accredited');raise SystemExit(2)
 session(a.output);raise SystemExit(2)


