from pathlib import Path
import json,subprocess,gzip,os,sys
root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=False);rows=[]
os.sched_setaffinity(0,{6,7})
def run(cmd,name):
 cmd=list(map(str,cmd));log=out/(name+'.log')
 with log.open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 rows.append(dict(name=name,command=cmd,returncode=r.returncode));(out/'commands.json').write_text(json.dumps(rows,indent=2)+'\n')
 if r.returncode:print(log.read_text()[-5000:],flush=True)
 assert r.returncode==0,(name,log)
 return cmd
sdk='/opt/devkitpro/devkitA64/bin/'
receipts=Path('/home/icasula/e2-t135-combined/tests/t135_combined/evidence/receipts')
for name in ['lift_session','lift_nro_io','crash_report','runtime_lift','lift_log_paths']:
 rec=receipts/((name if name!='lift_log_paths' else 'lift_session')+'.o.json.gz')
 if not rec.exists():rec=receipts/'lift_nro_io.o.json.gz'
 c=json.loads(gzip.open(rec,'rt').read())['command'];flags=c[1:c.index('-c')]
 if '-MF' in flags:flags[flags.index('-MF')+1]=str(out/(name+'.d'))
 run([sdk+'aarch64-none-elf-gcc','-I'+str(root/'runtime/switch/source'),*flags,'-c',root/'runtime/switch/source'/(name+'.c'),'-o',out/(name+'.o')],name)
old=json.loads(Path('/home/icasula/e1-b5-finalclose-build-20261124/commands.json').read_text());c=next(x['command'] for x in old if any(str(y).endswith('/platform.cpp') for y in x['command']));flags=c[1:c.index('-c')]
if '-include' in flags:flags[flags.index('-include')+1]=str(root/'renderer/switch_videocore/include/t8_guest_memory.h')
flags=['-I'+str(root/'runtime/switch/source'),'-I'+str(root/'renderer/switch_videocore/include'),*flags]
run([c[0],*flags,'-c',root/'renderer/switch_videocore/platform.cpp','-o',out/'platform.o'],'platform')
gen=out/'overlay'
run(['python3','-B',root/'scripts/t149_vulkan_failures.py','--source','/home/icasula/e4-gc-build2','--base','/home/icasula/e3-t5-f952-20261123/upstream','--output',gen],'overlay')
for p in (gen/'src/video_core').rglob('*.cpp'):
 name=p.stem;run([c[0],'-I'+str(gen/'include'),*flags,'-c',p,'-o',out/(name+'.o')],name)
for p in out.glob('*.o'):
 asm=subprocess.check_output([sdk+'aarch64-none-elf-objdump','-d',str(p)],text=True).lower()
 for bad in ['tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag']:assert bad not in asm,(p,bad)
(out/'result.json').write_text(json.dumps(dict(status='PASS',objects=len(list(out.glob('*.o'))),all_commands_pass=all(x['returncode']==0 for x in rows),forbidden_instructions_found=0),indent=2)+'\n')
print('SDK_COMPILE_ISA_PASS',len(list(out.glob('*.o'))),flush=True)
