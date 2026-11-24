#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,sys,shutil,os,hashlib
repo=Path(__file__).resolve().parents[2];src=Path(__file__).resolve().parent;out=Path(sys.argv[1]);out.mkdir(exist_ok=False);commands=[]
def run(cmd,label,cwd=None,env=None,timeout=120):
 cmd=list(map(str,cmd));p=subprocess.run(cmd,capture_output=True,text=True,cwd=cwd,env=env,timeout=timeout);(out/(label+'.log')).write_text(p.stdout+p.stderr);commands.append(dict(cmd=cmd,rc=p.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));print(label,p.returncode,p.stdout[-1000:],flush=True);assert not p.returncode,p.stderr[-3500:]
# Validate immutable component copies and exact extraction before building.
for item in json.loads((src/'provenance.json').read_text()):assert hashlib.sha256((src/item['copy']).read_bytes()).hexdigest()==item['sha256']
original=(src/'vendor/dispatch_guest.original.S').read_text();assert (src/'vendor/b2_macros.inc').read_text()==original[original.index('#ifdef LIFT_INDIRECT_CACHE'):original.index('    .macro SAVE')].rstrip('\n')+'\n'
flags=['-O2','-g','-Wall','-Wextra','-Werror','-pthread','-fno-strict-aliasing','-I'+str(src/'include'),'-I'+str(src/'vendor')]
units=[src/'source/engine.c',src/'source/platform.c',src/'host_test.c']
run(['gcc',*flags,*units,'-o',out/'host'],'host-build');run([out/'host'],'host-test')
run(['gcc',*flags,'-DMC_INJECT_B2',*units,'-o',out/'negative'],'negative-build');run([out/'negative'],'negative-test')
run(['gcc',*flags,'-DMC_INJECT_MP',*units,'-o',out/'negative-mp'],'negative-mp-build');run([out/'negative-mp'],'negative-mp-test')
for failure in ['AFFINITY','START']:
 run(['gcc',*flags,'-DMC_INJECT_'+failure,*units[:2],src/'fault_test.c','-o',out/failure.lower()],failure.lower()+'-build')
 run([out/failure.lower()],failure.lower()+'-test')
run(['gcc',*flags,'-I'+str(src/'test_stub'),*units[:2],src/'persistence_test.c','-Wl,--wrap=write','-Wl,--wrap=fsync','-o',out/'persistence'],'persistence-build');run([out/'persistence'],'persistence-test')
run(['gcc',*flags,'-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-no-pie',*units,'-o',out/'san'],'san-build');run([out/'san'],'san-test')
# QEMU tests CPU algorithms / exact assembly, not Horizon or weak-memory behavior.
busy=subprocess.run(['pgrep','-f','^qemu-aarch64'],capture_output=True);assert busy.returncode==1,'QEMU resource occupied; retry explicitly'
run(['aarch64-linux-gnu-gcc',*flags,'-static','-mcpu=cortex-a78','-mno-outline-atomics','-DLIFT_INDIRECT_CACHE',*units,src/'source/b1_ops.S',src/'source/b2_ops.S','-o',out/'arm'],'arm-build')
run(['qemu-aarch64-static',out/'arm'],'arm-test',timeout=30)
project=out/'project';shutil.copytree(src,project,ignore=shutil.ignore_patterns('__pycache__','build','*.nro','*.elf','*.nacp'))
source_hash=hashlib.sha256()
for file in sorted(src.rglob('*')):
 if file.is_file() and '__pycache__' not in file.parts and file.name!='build_id.h':source_hash.update(str(file.relative_to(src)).encode()+file.read_bytes())
(project/'include/build_id.h').write_text('#pragma once\n#define MC_BUILD_ID "mc-'+source_hash.hexdigest()[:16]+'"\n')
env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64');env['PATH']='/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:'+env.get('PATH','')
run(['make','-j4'], 'nro-build',cwd=project,env=env)
nro=project/'multicore-litmus.nro';elf=project/'multicore-litmus.elf'
run(['python3',repo/'scripts/check_nro.py',nro,elf],'check-nro')
run(['python3',repo/'scripts/t8b_audit_switch_tls.py',elf,out/'isa.json','--require-clean'],'isa')
result=dict(build_id='mc-'+source_hash.hexdigest()[:16],nro=str(nro),bytes=nro.stat().st_size,sha256=hashlib.sha256(nro.read_bytes()).hexdigest(),elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),host='PASS',qemu='PASS',check_nro='PASS',isa='PASS')
(out/'result.json').write_text(json.dumps(result,indent=2));print(result)
