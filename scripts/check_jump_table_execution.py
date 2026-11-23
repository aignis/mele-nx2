"""Execute the actual emitted 0xfb10/0xfe52 dispatch gate, with target observers only."""
import argparse,json,re,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--out',type=Path);a=p.parse_args();stage=a.stage.resolve();out=a.out.resolve() if a.out else stage/'jump-execution-final';out.mkdir(exist_ok=False);results={}
for variant in ['on','off','missing-metadata']:
 source=(stage if variant!='missing-metadata' else a.baseline.resolve())/'corpus-evaluation'/('on' if variant=='missing-metadata' else variant)/'emitted/code_001/code_001.s'
 text=source.read_text();start=text.index('    // 0xfe52: JMP RAX');end=text.index('    b _recomp_indirect_jump',start)+len('    b _recomp_indirect_jump');gate=text[start:end]
 targets=[0x10228,0xfbc4,0x10247,0xfe54,0x1026b,0xff86,0x10292,0x102b4,0xffad,0x102d6,0x102f5,0x1031e,0x10270,0x1033d]
 cases=targets+[0xfb10-1,0x13480,0xffae]
 asm='.text\n.global probe\nprobe:\n stp x19,x30,[sp,#-16]!\n mov x19,x0\n msr nzcv,x1\n str x30,[sp,#-16]!\n'+gate+'\n'
 for target in targets:
  asm+=f'L_fn_0xfb10_loc_0x{target:x}:\n mrs x1,nzcv\n movz x0,#{target&65535}\n movk x0,#{target>>16},lsl #16\n ldr x30,[sp],#16\n ldp x19,x30,[sp],#16\n ret\n'
 asm+='_recomp_indirect_jump:\n mrs x1,nzcv\n mov x0,#0\n ldp x19,x30,[sp],#16\n ret\n'
 d=out/variant;d.mkdir();(d/'probe.S').write_text(asm)
 harness='#include <stdint.h>\n#include <stdio.h>\ntypedef struct {uint64_t dest,flags;} Obs;extern Obs probe(uint64_t,uint64_t);\nint main(void){unsigned bad=0;uint64_t targets[]={'+','.join(hex(x) for x in cases)+'};\nfor(unsigned j=0;j<17;j++)for(unsigned i=0;i<16;i++){uint64_t f=(uint64_t)i<<28;Obs r=probe(targets[j],f);uint64_t want=j<14?targets[j]:0;uint64_t wf=f^'+('0x20000000' if '    cfinv' in gate else '0')+';if(r.dest!=want||r.flags!=wf)bad++;printf("OBS target=%llx flags=%llx dest=%llx observed=%llx expected=%llx/%llx\\n",(unsigned long long)targets[j],(unsigned long long)f,(unsigned long long)r.dest,(unsigned long long)r.flags,(unsigned long long)want,(unsigned long long)wf);}printf("DISPATCH_CHECKS checks=272 mismatches=%u\\n",bad);return 0;}\n'
 (d/'main.c').write_text(harness)
 cmd=['wsl','-e','aarch64-linux-gnu-gcc','-static','-O2','-march=armv8.5-a',str(d/'main.c'),str(d/'probe.S'),'-o',str(d/'probe')]
 def unix(s):
  s=s.replace(chr(92),'/');return '/mnt/'+s[0].lower()+s[2:] if len(s)>1 and s[1]==':' else s
 cmd=[unix(s) for s in cmd];r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(d/'build.txt').write_bytes(r.stdout);assert r.returncode==0,r.stdout
 run=['wsl','-e','qemu-aarch64-static','-cpu','max',unix(str(d/'probe'))];r=subprocess.run(run,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=15);(d/'run.txt').write_bytes(r.stdout);assert r.returncode==0
 m=re.search(rb'DISPATCH_CHECKS checks=272 mismatches=(\d+)',r.stdout);assert m,r.stdout
 bad=int(m[1]);assert bad==(224 if variant=='missing-metadata' else 0),(variant,bad)
 results[variant]={'checks':272,'mismatches':bad,'expected_negative':variant=='missing-metadata','source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'gate_sha256':hashlib.sha256(gate.encode()).hexdigest(),'commands':[cmd,run]}
(out/'results.json').write_text(json.dumps({'scope':'actual emitted local gate with observation-only target bodies; not complete function oracle','cases':results},indent=2)+'\n');print('REAL_JUMP_GATE_PASS',results)
