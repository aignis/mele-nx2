"""Compile actual backend with GC-context JSON enabled; audit target references."""
from pathlib import Path
import hashlib,json,subprocess,sys,shutil
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=False)
base=r/'out/vma-json-gc-series-switch-20261124';commands=json.loads((base/'commands.json').read_text());c=next(x['command'] for x in commands if '-c' in x['command'] and x['command'][x['command'].index('-c')+1].endswith('backend.cpp'))
(out/'include').mkdir();shutil.copy2(r/'renderer/switch_videocore/include/t8_gc_request.h',out/'include/t8_gc_request.h')
c=list(c);c[1:1]=['-DT8_GC_PREVENTIVE','-I'+str(out/'include')];c[c.index('-o')+1]=str(out/'backend-gc.o')
p=subprocess.run(c,cwd=r,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/'compile.log').write_text(p.stdout);(out/'commands.json').write_text(json.dumps([{'command':c,'rc':p.returncode}],indent=2)+'\n');assert p.returncode==0,p.stdout[-4500:]
obj=out/'backend-gc.o';dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',obj],text=True).lower();counts={n:dis.count(n) for n in ['tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag']};assert not any(counts.values()),counts
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',obj],text=True);assert 'svcGetThreadId' in nm
assert all(nm.count(' T '+n+'\n')==1 for n in ['t8_vma_json_oom','lift_vma_json_sample','lift_vma_json_snapshot'])
profile=base/'lift_profile_integration.o';pnm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',profile],text=True);assert ' U lift_vc_gc_submit_snapshot\n' in pnm
(out/'result.json').write_text(json.dumps({'backend_gc_sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),'profile_sha256':hashlib.sha256(profile.read_bytes()).hexdigest(),'counts':counts,'SVC_request_owner':True,'profile_requires_strong_getter':True,'backend_context_component_only':True,'final_abi_closed':False},indent=2)+'\n');print('GC_BINDING_SWITCH_O2_ISA_PASS MRS_TPIDR_EL0=0')
