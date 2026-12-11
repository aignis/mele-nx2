"""Generate NEW selected sampler/image-writer originals using joint root input before reserve.
Controlled SDK CPU/clocks/presentation outcomes. No edited or relabelled old telemetry.
"""
import json,subprocess,hashlib,importlib.util,sys
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3342';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3342');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
sel=load(R/'out/t3336/link-selection.json');root=load(R/'out/t3339/joint-spec.json');identity={k:root[k]for k in ('build','run','marker')};pins=[]
for name in ['lift_session.o','lift_profile_integration.o','lift_capture_exit.o']:
 row=next(x for x in sel['objects']if x['member']==name);assert sha(row['path'])==row['sha256'];rec=load(row['receipt'])
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='git':continue
  blob=subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]);assert hashlib.sha256(blob).hexdigest()==x['sha256_after'];p=S/x['git_path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob);pins.append(dict(member=name,path=x['git_path'],commit=x['commit'],sha256=x['sha256_after']))
# The selected renderer's header-only publication implementation.
row=next(x for x in sel['objects']if x['member']=='backend.cpp.o');rec=load(row['receipt'])
for x in rec['headers']:
 if x.get('origin')!='git' or not x['git_path'].endswith('t8_frame_profile.h'):continue
 blob=subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]);assert hashlib.sha256(blob).hexdigest()==x['sha256_after'];p=S/x['git_path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob);pins.append(dict(member='backend.cpp.o',path=x['git_path'],commit=x['commit'],sha256=x['sha256_after']))
# Reuse existing controlled provider code, never prewritten telemetry rows.
text=(W/'scripts/t3280/bank.py').read_text(encoding='utf-8-sig');provider=text.split("provider=r'''",1)[1].split("'''",1)[0];(B/'provider.cpp').write_text('#include <cassert>\n'+provider)
run_hi=int(identity['run'][:16],16);run_lo=int(identity['run'][16:],16);mark=identity['marker']['timestamp_ns'];start=mark//1000000
main=r'''
#include "lift_session.h"
#include "lift_capture_exit.h"
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
extern void bank_publish(unsigned);extern void lift_profile_integration_register(void);extern void lift_profile_mark(uint64_t);extern void lift_session_close_files(void);
void pf_switch_stop(void){}void pf_switch_failure(void){}
void lift_vkpc_format(char*p,size_t n){snprintf(p,n,"clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200");}
int lift_threads_sample_cpu(char*p,size_t n,int final){(void)final;return snprintf(p,n,"cpu_main_ms=1000 cpu_cp_ms=500");}
int main(void){
 assert(lift_session_reserve("runs","BUILD",HIull,LOull));assert(!strcmp(lift_session_run(),"RUN"));char path[1024];assert(lift_session_path(path,sizeof path,"t8-telemetry.log"));assert(lift_session_attach_path(path));lift_profile_integration_register();
 lift_session_log_line("OVERLAY MARK tramo=MARKER ts=MARKNS");lift_profile_mark(START);
 for(unsigned elapsed=0;elapsed<=100000;elapsed+=5000){bank_publish(elapsed);assert(lift_profile_sample(START+elapsed,0));}
 assert(!lift_profile_write_failed());assert(lift_capture_exit_begin(2));unsigned char pixels[4]={30,40,50,255};assert(lift_capture_image_save(pixels,1,1,0,MARKNSull,IMAGENSull,210));assert(lift_capture_exit_closed());printf("DIR=%s\n",lift_session_directory());lift_session_end();lift_session_close_files();return 0;}
'''
for key,value in [('BUILD',identity['build']),('RUN',identity['run']),('HI',str(run_hi)),('LO',str(run_lo)),('MARKER',str(identity['marker']['tramo'])),('MARKNS',str(mark)),('IMAGENS',str(mark+101000000000)),('START',str(start))]:main=main.replace(key,value)
(B/'main.c').write_text(main);inc=['-I'+str(S/'runtime/switch/source'),'-I'+str(S/'runtime/switch/profiler'),'-I'+str(S/'renderer/base133/layers/01')];objects=[];commands=[]
for src in [B/'main.c',S/'runtime/switch/source/lift_session.c',S/'runtime/switch/source/lift_profile_integration.c',S/'runtime/switch/source/lift_capture_exit.c']:
 obj=B/(src.name+'.o');cmd=['aarch64-linux-gnu-gcc','-D_GNU_SOURCE','-DLIFT_T73_SIX_CORE','-ffunction-sections','-fdata-sections',*inc,'-c',str(src),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True);(O/(src.name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:];objects.append(str(obj));commands.append(cmd)
obj=B/'provider.o';cmd=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-nostdinc++','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu',*inc,'-c',str(B/'provider.cpp'),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr[-2000:];objects.append(str(obj));commands.append(cmd)
cmd=['aarch64-linux-gnu-gcc','-Wl,--gc-sections','-pthread',*objects,'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(B/'off')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:];commands.append(cmd)
# Fresh output container; reserve must generate the requested identity, never increment it.
import time
d=O/('producer-'+str(time.time_ns()));d.mkdir();(d/'root-input.json').write_text(json.dumps(dict(identity=identity,joint_source=str(R/'out/t3339/joint-spec.json'),joint_source_sha256=sha(R/'out/t3339/joint-spec.json'),scope='Configured common-root bank input before producer startup; separate OFF sampler execution, not a physical session'),indent=2))
p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(B/'off')],cwd=d,capture_output=True,text=True,timeout=30);(d/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:];run=d/next(l[4:]for l in p.stdout.splitlines()if l.startswith('DIR='))
(O/'producer.json').write_text(json.dumps(dict(run=str(run),identity=identity,pins=pins,commands=commands,elf_sha256=sha(B/'off'),limits=__doc__),indent=2));print('PASS selected OFF sampler originals:',run)
