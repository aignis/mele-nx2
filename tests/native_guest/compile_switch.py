from pathlib import Path
import sys,subprocess,json,re,hashlib
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';out=Path(sys.argv[1]);imports=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=False)
prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';rows=[]
for name in ['lift_dispatch','runtime_lift','lift_hle_io']:
 src=s/(name+'.c');obj=out/(name+'.o')
 cmd=[prefix+'gcc','-O2','-g','-ffunction-sections','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-DLIFT_NOLOG','-DLIFT_TRACE_RING=0','-DLIFT_STOP=0','-DLIFT_FAULT=0','-DLIFT_NAME=native_objects','-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/portlibs/switch2/include','-I'+str(s),'-I'+str(r/'runtime/bare'),'-I'+str(r/'renderer/replay'),'-I'+str(imports),'-c',str(src),'-o',str(obj)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 dis=subprocess.check_output([prefix+'objdump','-d',str(obj)],text=True);(out/(name+'.dis')).write_text(dis)
 forbidden={n:len(re.findall(r'\b'+n+r'\b',dis,re.I)) for n in ['axflag','xaflag','cntvct_el0','gcspr_el0','tpidr2_el0']};forbidden['mrs_tpidr_el0']=len(re.findall(r'\bmrs\s+[^,]+,\s*tpidr_el0\b',dis,re.I));assert not any(forbidden.values())
 rows.append(dict(name=name,command=cmd,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),forbidden=forbidden));print(name,'PASS',flush=True)
(out/'manifest.json').write_text(json.dumps(rows,indent=2))
