from pathlib import Path
import subprocess,os,json
O=Path(__file__).resolve().parent
# Every sequence runs in the callee and the caller continuation. Flags travel
# over indirect CALL, RET, indirect local JMP and final RET before capture.
cases=[]
for op in ['add','sub','adc','sbb','cmp','inc','dec','neg','and','or','xor','test']:
 for size,reg in [(8,'%cl'),(16,'%cx'),(32,'%ecx'),(64,'%rcx')]:
  arg=reg if op in ['inc','dec','neg'] else ('$17, '+reg)
  cases.append((op+str(size),op+' '+arg+'; ret','0xcc5' if op in ['and','or','xor','test'] else '0xcd5'))
cases += [('alias','adc %cl,%cl; sbb %cx,%cx; ret','0xcd5'),
 ('consume','add $15,%rcx; setp %dl; setnp %sil; cmovp %rbx,%r8; cmovnp %rbx,%r9; lahf; ret','0xcd5'),
 ('sahf','pushfq; pop %rax; mov %al,%ah; sahf; setp %dl; setnp %sil; cmovp %rbx,%r8; lahf; ret','0xcd5'),
 ('pushpop','pushfq; pop %rdx; push %rdx; popfq; pushfq; pop %rsi; lahf; ret','0xcd5'),
 ('branch','add $15,%rcx; jp 1f; mov $111,%rdx; 1: jnp 2f; mov $222,%rsi; 2: ret','0xcd5'),
 ('live','setp %dl; lahf; ret','0xcd5'),
 ('cross','setp %dl; setnp %sil; cmovp %rbx,%r8; lahf; ret|adc $17,%rcx; ret','0xcd5'),
 ('direct-cross','setp %dl; lahf; ret|adc $17,%rcx; ret','0xcd5'),
 ('direction','std; cld; setp %dl; lahf; ret','0xcd5'),
 ('parity-memory','add $15,%rcx; setp -16(%rsp); cmovp -16(%rsp),%r8; cmovnp -16(%rsp),%r9; ret','0xcd5'),
 ('memory','addb $17,-16(%rsp); adcw $17,-16(%rsp); sbbl $17,-16(%rsp); cmpq $17,-16(%rsp); ret','0xcd5'),
 ('fpnan','ucomisd %xmm1,%xmm0; setp %dl; seto %sil; lahf; ret','0xcd5')]
results=[]
for name,asm,mask in cases:
 if os.environ.get('ONLY') and name not in os.environ['ONLY'].split(','):continue
 q=O/('case-'+name);q.mkdir(exist_ok=True)
 parts=asm.split('|');asm=parts[0]
 (q/'input.S').write_text('.text\n'+asm+'\n')
 subprocess.run(['as','--64',str(q/'input.S'),'-o',str(q/'input.o')],check=True)
 subprocess.run(['objcopy','-O','binary','-j','.text',str(q/'input.o'),str(q/'input.bin')],check=True)
 code=(q/'input.bin').read_bytes().hex()
 out='V:/masseffect/me1-sw2/out/130-safe-flags/tests/case-'+name+'/generated'
 callee=code
 if len(parts)>1:
  (q/'callee.S').write_text('.text\n'+parts[1]+'\n')
  subprocess.run(['as','--64',str(q/'callee.S'),'-o',str(q/'callee.o')],check=True)
  subprocess.run(['objcopy','-O','binary','-j','.text',str(q/'callee.o'),str(q/'callee.bin')],check=True)
  callee=(q/'callee.bin').read_bytes().hex()
 subprocess.run([str(O/'generate.exe'),out,code,callee]+(['direct'] if name=='direct-cross' else []),check=True)
 env=dict(os.environ,CASE=name,MASK=mask)
 subprocess.run(['python3',str(O/'pilot.py')],env=env,check=True,stdout=subprocess.DEVNULL)
 results.append(dict(name=name,cases=256,mask=mask,status='PASS'))
 (O/'results.json').write_text(json.dumps(dict(status='RUNNING',results=results),indent=2))
 print(name,'PASS',flush=True)
(O/'results.json').write_text(json.dumps(dict(status='PASS',cases=len(results)*256,results=results),indent=2))
