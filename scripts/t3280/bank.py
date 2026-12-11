"""Final selected sampler->new reader and shared OFF mark/HUD bank, QEMU ARM64."""
from pathlib import Path
import subprocess,json,importlib.util,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3280/bank';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3280-bank');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
c=subprocess.check_output(G+['rev-parse','refs/heads/e2/t3280-joint-nro'],text=True).strip()
s=(W/'scripts/t3277/bank.py').read_text(encoding='utf-8-sig').replace("O=R/'out/t3277'","O=R/'out/t3280/bank'").replace('/tmp/me1-build/t3277','/tmp/me1-build/t3280-bank').replace('refs/heads/entrega/3277-off-capture-hud','refs/heads/e2/t3280-joint-nro').replace("'t3277-'+version","'t3280-'+version")
provider=r'''
#include "t8_frame_profile.h"
#include "lift_2c0.h"
extern "C" {
void bank_publish(unsigned elapsed){static uint64_t id=0,host=0;static unsigned steps=0;while(steps<=elapsed/5000){for(unsigned n=0;n<13;++n){bool success=n!=12,blank=n==10||n==11;LiftVcProfile p{};p.frames=success?1:0;if(success&&!blank)++host;++id;assert(T8::Profile::snapshots.PublishOutcome(p,1,id,1,1,id,blank,success,host));}++steps;}}
int lift_vc_presentation_snapshot(LiftVcPresentationSnapshot*p){return T8::Profile::snapshots.ReadPresentation(*p);}
int lift_vc_profile_snapshot(LiftVcProfile*p){return T8::Profile::snapshots.Read(*p);}
int lift_vc_profile_error_snapshot(LiftVcProfileError*p){*p={};return 0;}
void lift_vc_bridge_profile_snapshot(LiftVcBridgeProfile*p){*p={};}
int lift_vc_shutdown_snapshot(LiftVcShutdownStatus*p){*p={};return 0;}
void lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink,void*){}
void lift_2c0_set_fatal_sink(Lift2c0FatalSink,void*){}
void lift_2c0_snapshot(Lift2c0Snapshot*p){*p={};}
void lift_vc_gpu_hash_metrics(uint64_t*p){for(int i=0;i<5;i++)p[i]=0;}
}
'''
# provider uses same committed Snapshots implementation as rebuilt renderer.
(B/'provider.cpp').write_text('#include <cassert>\n'+provider)
point="(B/'fixture.c').write_text(fixture)"
insert=r'''
fixture=fixture.replace('static unsigned elapsed,finalized;','void lift_vkpc_format(char*p,size_t n){snprintf(p,n,"clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200");}\nextern void bank_publish(unsigned);extern void lift_profile_integration_register(void);\nint lift_threads_sample_cpu(char*p,size_t n,int final){(void)final;return snprintf(p,n,"cpu_main_ms=1000 cpu_cp_ms=500");}\nstatic unsigned elapsed,finalized;')
fixture=fixture.replace('lift_profile_register(profile,0);','lift_profile_integration_register();')
fixture=fixture.replace('  if(elapsed%5000==0)assert(lift_profile_sample', '  if(elapsed%5000==0)bank_publish(elapsed);\n  if(elapsed%5000==0)assert(lift_profile_sample')
'''
s=s.replace(point,insert+'\n'+point)
s=s.replace("(B/name).write_text(blob(commit,'runtime/switch/source/'+name))", "(B/name).write_text(blob(commit,'runtime/switch/source/'+name))")
s=s.replace("W/'runtime/switch/source/lift_overlay.c']", "W/'runtime/switch/source/lift_overlay.c',W/'runtime/switch/source/lift_profile_integration.c',B/'provider.cpp']")
# Pinned runtime header with extended ABI is used by provider and sampler.
s=s.replace("'-D_POSIX_C_SOURCE=200809L'","'-D_POSIX_C_SOURCE=200809L','-DLIFT_T73_SIX_CORE'")
# Reuse installed Clang cross wrapper from T3264 (created reproducibly here).
lib=B/'lib';lib.mkdir(exist_ok=True);lp=lib/'libstdc++.so'
if not lp.exists():lp.symlink_to('/usr/aarch64-linux-gnu/lib/libstdc++.so.6')
driver=B/'cxx';driver.write_text('#!/bin/sh\nexec /usr/bin/clang++-19 --target=aarch64-linux-gnu -nostdinc++ -isystem /usr/include/c++/13 -isystem /usr/include/x86_64-linux-gnu/c++/13 -L'+str(lib)+' "$@"\n');driver.chmod(0o755)
s=s.replace("'gcc'","'aarch64-linux-gnu-gcc'").replace("'g++'",repr(str(driver))).replace("[str(B/'bank'),case]","['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(B/'bank'),case]")
(O/'driver.py').write_text(s);exec(compile(s,'T3280 QEMU integrated bank','exec'),dict(__file__=str(W/'scripts/t3280/bank.py'),__name__='__main__'))
spec=importlib.util.spec_from_file_location('newreader',W/'scripts/t3279/read.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);checks=[]
for case in ['normal','fail']:
 d=O/(c[:12]+'-'+case);log=(d/'bank.log').read_text();run=d/next(l[4:]for l in log.splitlines()if l.startswith('DIR='));r=m.analyze(run);assert r['eligible'],r;assert all(w['wall_ms_per_image']==500 and w['main_ms_per_image']==100 and w['cp_ms_per_image']==50 and w['observed_blanks']==8 and w['observed_failed']==4 for w in r['windows']);(d/'image-reader.json').write_text(json.dumps(r,indent=2));checks.append(dict(case=case,eligible=True,unit=r['unit']))
r=json.loads((O/'result.json').read_text());r['image_readers']=checks;r['source_commit']=c;r['limits']='QEMU Linux ARM64: real Snapshots outcome publication, runtime producer/SAMPLER, new reader, mark admission/menu/progress/IO/error gates and HUD rasterizer. Simulated OS/GPU/profile CPU/time and presentation/launcher callback; not NRO/Horizon boot.';(O/'result.json').write_text(json.dumps(r,indent=2));print('PASS selected Snapshots->runtime sampler->image reader, one mark, image/blank/failure, menu/HUD and automatic close/exit')
