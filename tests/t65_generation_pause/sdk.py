from pathlib import Path
import sys,subprocess,json,re,hashlib,importlib.util
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';d=r/'tests/t65_generation_pause';out=Path(sys.argv[1]);imports=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=False)
prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';rows=[]
# Same semihost and generated-libc substitutions as the runtime build.
spec=importlib.util.spec_from_file_location('prepare',d/'prepare.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
raw=m.libc((r/'runtime/bare/libc_shims.c').read_text(),bank=False)
(out/'libc.c').write_text(raw.replace('cntvct_el0','cntpct_el0'))
(out/'adapter.cpp').write_text('#include "t8_generation_readback.h"\nvoid check_adapter(){T8::GenerationDownloadExecutor executor;auto future=executor.Submit([](uint64_t){T8::GenerationReadback copy;copy.Copy([]{});},1000000);future.get();}\n')
flags=['-O2','-g','-ffunction-sections','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-fPIE','-D__SWITCH__','-DLIFT_GENERATION_PAUSE','-DLIFT_SYNC_CHECKS','-DLIFT_NOLOG','-DLIFT_TRACE_RING=0','-DLIFT_STOP=0','-DLIFT_FAULT=0','-DLIFT_NAME=generation_objects','-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/portlibs/switch2/include','-I'+str(s),'-I'+str(r/'runtime/bare'),'-I'+str(r/'renderer/replay'),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(imports)]
for name,src in [(n,s/(n+'.c')) for n in ['lift_generation_pause','lift_sync','lift_threads','lift_dispatch','runtime_lift']]+[('libc',out/'libc.c'),('adapter',out/'adapter.cpp')]:
 obj=out/(name+'.o');cmd=[prefix+('g++' if src.suffix=='.cpp' else 'gcc'),*flags,*(['-std=gnu++20'] if src.suffix=='.cpp' else []),'-c',str(src),'-o',str(obj)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 dis=subprocess.check_output([prefix+'objdump','-d',str(obj)],text=True);(out/(name+'.dis')).write_text(dis)
 forbidden={n:len(re.findall(r'\b'+n+r'\b',dis,re.I)) for n in ['axflag','xaflag','cntvct_el0','gcspr_el0','tpidr2_el0']};forbidden['mrs_tpidr_el0']=len(re.findall(r'\bmrs\s+[^,]+,\s*tpidr_el0\b',dis,re.I));assert not any(forbidden.values()),forbidden
 rows.append(dict(name=name,command=cmd,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),forbidden=forbidden));(out/'manifest.json').write_text(json.dumps(rows,indent=2)+'\n');print(name,'PASS',flush=True)
