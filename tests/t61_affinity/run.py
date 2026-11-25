#!/usr/bin/env python3
"""Prove the common T61 binder and target-specific flags before choosing hardware profiles."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,re
r=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--rights',type=Path);p.add_argument('--telemetry-manifest',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);commands=[]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,label,rc=0):
 q=subprocess.run([str(x) for x in cmd],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,cwd=r);(a.out/(label+'.log')).write_text(q.stdout);commands.append({'command':[str(x) for x in cmd],'rc':q.returncode,'expected_rc':rc});(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert q.returncode==rc,(label,q.stdout);print('PASS',label,flush=True);return q.stdout
for ordinal in [1,2]:
 for mode,extra in [('O2',[]),('ASan_UBSan',['-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-no-pie'])]:
  exe=a.out/('policy-'+str(ordinal)+'-'+mode)
  run(['gcc','-O2','-g','-Wall','-Wextra','-Werror','-pthread',*extra,'-DLIFT_2C0_TEST','-DLIFT_T61_SERVICE_CORE_ORDINAL='+str(ordinal),'-I'+str(r/'tests/e1_b5/affinity_mock'),'-I'+str(r/'runtime/switch/source'),r/'tests/t61_affinity/policy.c',r/'runtime/switch/source/lift_2c0.c','-Wl,--wrap=abort','-o',exe],exe.name+'-build');run([exe],exe.name+'-run')
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';sdk=[]
for ordinal in [1,2]:
 obj=a.out/('switch-policy-'+str(ordinal)+'.o');cmd=[cc+'gcc','-O2','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-D__SWITCH__','-DLIFT_NATIVE_2CORE','-DLIFT_T61_SERVICE_CORE_ORDINAL='+str(ordinal),'-I/opt/devkitpro/libnx/include','-I'+str(r/'runtime/switch/source'),'-c',r/'runtime/switch/source/lift_2c0.c','-o',obj]
 run(cmd,obj.stem+'-build');asm=run([cc+'objdump','-d',obj],obj.stem+'-isa')
 for banned in ['tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag']:assert banned not in asm.lower(),banned
 sdk.append({'service_ordinal_model_only':ordinal,'object':str(obj),'sha256':sha(obj),'command':[str(x) for x in cmd]})
# Target-specific flags come from the actual Makefile text, not a duplicated recipe.
make=(r/'runtime/switch/Makefile.runtime-lift').read_text();start=make.index('# Only the affinity binder gets the T61 selector');end=make.index('lift_nro_io.o:',start);fragment=a.out/'target-flags.mk';fragment.write_text(make[start:end]+'\nlift_2c0.o unrelated.o:\n\t@echo TARGET=$@ FLAGS=$(CFLAGS)\n')
for ordinal in [1,2]:
 stdout=run(['make','--no-print-directory','-f',fragment,'ME1_NATIVE_2CORE=1','T61_SERVICE_CORE_ORDINAL='+str(ordinal),'lift_2c0.o','unrelated.o'],'target-flags-'+str(ordinal));assert 'TARGET=lift_2c0.o FLAGS=-DLIFT_T61_SERVICE_CORE_ORDINAL='+str(ordinal) in stdout;assert 'TARGET=unrelated.o FLAGS=\n' in stdout
run(['make','--no-print-directory','-f',fragment,'ME1_NATIVE_2CORE=0','T61_SERVICE_CORE_ORDINAL=1','lift_2c0.o'],'reject-non-native',2)
# Neither the core guest runtime nor the renderer is changed by this preparation.
unchanged=['runtime/switch/source/lift_threads.c','runtime/bare/dispatch_guest.S','runtime/bare/guest_call.S','renderer/switch_videocore/abi/backend.cpp']
for rel in unchanged:assert (r/rel).read_bytes()==subprocess.check_output(['git','-C',str(r),'show','ad4b4a71:'+rel])
result={'status':'PASS_PREPARATION_ONLY','base':'ad4b4a71f0f16dbad3252dcfc5f277a14500013a','model_ordinals':[1,2],'profiles_defined':bool(a.rights and a.telemetry_manifest),'hardware_affinities_tested':False,'T33_evidence':str(a.rights) if a.rights else 'REQUIRED_NOT_YET_SUPPLIED','telemetry_09b_identity':str(a.telemetry_manifest) if a.telemetry_manifest else 'REQUIRED_NOT_YET_SUPPLIED','source':{'path':'runtime/switch/source/lift_2c0.c','sha256':sha(r/'runtime/switch/source/lift_2c0.c')},'unchanged_guest_and_renderer_sources':unchanged,'sdk_objects':sdk,'only_compile_flag_delta':'LIFT_T61_SERVICE_CORE_ORDINAL, scoped to lift_2c0.o','all_commands_passed':True,'ftp':'BLOCKED_T65_COORDINATION_MUST_PASS_T37_RACE','qemu_scope':'Common exact ad4 CPU/runtime reference, not Horizon placement or renderer/readback validation'}
if a.rights:
 rights=json.loads(a.rights.read_text());assert rights['effective_process_mask']==0x3f;result['observed_rights_scope']=rights['scope']
if a.telemetry_manifest:
 telemetry=json.loads(a.telemetry_manifest.read_text());assert telemetry['commit']=='a436870e4f926064f3839e3d16cc28e936230ab9' and telemetry['build_id']=='2841cac88f44499b90d66bc517a44cca';assert sha(telemetry['nro']['path'])==telemetry['nro']['sha256']=='203549e3ca0bc492445873fc52b973dccbc6f7493e2a222d37bdf251c5338ffc'
(a.out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print('T61_PREPARATION_TESTS_PASS',flush=True)
