from pathlib import Path
import subprocess,os,json,concurrent.futures
T=Path(__file__).parent
cases=[]
consume='setp %dl; setnp %sil; cmovp %rdi,%r8; cmovnp %rdi,%r9; ret'
for op in ['shl','shr','sar','rol','ror','rcl','rcr']:
 for bits,suffix,reg,alias in [(8,'b','%bl','%cl'),(16,'w','%bx','%cx'),(32,'l','%ebx','%ecx'),(64,'q','%rbx','%rcx')]:
  for form,operand in [('reg',reg),('alias',alias),('mem','-16(%rsp)')]:
   n='(raw_count&'+('63' if bits==64 else '31')+')'
   if op in ['shl','shr','sar']:
    mask=f'({n}==0?0xcd5:(0x4c4|({n}==1?0x800:0)|'+('1' if op=='sar' else f'({n}<{bits}?1:0)')+'))'
   else:mask=f'(0x4d5|({n}<=1?0x800:0))'
   cases.append(dict(name=f'{op}{bits}-{form}-cl',callee=f'{op}{suffix} %cl,{operand}; ret',caller=consume,mask=mask))
  for count in sorted(set([0,1,2,bits-1,bits,bits+1,31,32,63,64,255])):
   n=count&(63 if bits==64 else 31)
   if op in ['shl','shr','sar']:mask=0xcd5 if n==0 else (0x4c4|(0x800 if n==1 else 0)|(1 if op=='sar' or n<bits else 0))
   else:mask=0x4d5|(0x800 if n<=1 else 0)
   cases.append(dict(name=f'{op}{bits}-imm{count}',callee=f'{op}{suffix} ${count},{reg}; ret',caller=consume,mask=hex(mask)))
   if count in [0,1,255]: cases.append(dict(name=f'{op}{bits}-mem-imm{count}',callee=f'{op}{suffix} ${count},-16(%rsp); ret',caller=consume,mask=hex(mask)))
for op in ['popcnt','tzcnt','lzcnt']:
 for bits,suffix,dst,src in [(16,'w','%cx','%bx'),(32,'l','%ecx','%ebx'),(64,'q','%rcx','%rbx')]:
  for form,dd,ss in [('reg',dst,src),('alias',src,src),('mem',dst,'-16(%rsp)')]:
   caller=consume if op=='popcnt' else 'setb %dl; sete %sil; ret'
   cases.append(dict(name=f'{op}{bits}-{form}',callee=f'{op}{suffix} {ss},{dd}; ret',caller=caller,mask='0xcd5' if op=='popcnt' else '0x441'))
  cases.append(dict(name=f'{op}{bits}-defined-pf',callee=f'{op}{suffix} {src},{dst}; ret',caller='test %rbx,%rbx; '+consume,mask='0xcc5'))
for op,vec in [('ptest','xmm'),('vptest','xmm'),('vptest','ymm')]:
 for form,source in [('reg','%'+vec+'0'),('alias','%'+vec+'1'),('mem','-56(%rsp)')]:
  cases.append(dict(name=f'{op}-{vec}-{form}',callee=f'{op} {source},%{vec}1; ret',caller=consume,mask='0xcd5'))
for op in ['movdqu','movdqa','vmovdqu','vmovdqa']:
 for vec in (['xmm','ymm'] if op.startswith('v') else ['xmm']):
  for form,body in [('reg',f'{op} %{vec}0,%{vec}1'),('alias',f'{op} %{vec}0,%{vec}0'),('load',f'{op} -56(%rsp),%{vec}1'),('store',f'{op} %{vec}0,-56(%rsp); {op} -56(%rsp),%{vec}2')]:
   cases.append(dict(name=f'neutral-{op}-{vec}-{form}',callee=body+'; ret',caller=consume,mask='0xcd5'))
  if op.endswith('dqu'):
   for form,body in [('loadu',f'{op} -57(%rsp),%{vec}1'),('storeu',f'{op} %{vec}0,-57(%rsp); {op} -57(%rsp),%{vec}2')]: cases.append(dict(name=f'neutral-{op}-{vec}-{form}',callee=body+'; ret',caller=consume,mask='0xcd5'))
def one(c):
 q=T/('case-'+c['name']);q.mkdir(exist_ok=True)
 if os.environ.get('RESUME') and (q/'comparison.json').exists():
  old=json.loads((q/'comparison.json').read_text())
  if old.get('status')=='PASS' and all(old.get(key)==value for key,value in c.items()):return dict(name=c['name'],status='PASS',cases=4096,mask=c['mask'])
 for which in ['caller','callee']:
  (q/(which+'.S')).write_text('.text\n'+c[which]+'\n')
  subprocess.run(['as','--64',str(q/(which+'.S')),'-o',str(q/(which+'.o'))],check=True,capture_output=True)
  subprocess.run(['objcopy','-O','binary','-j','.text',str(q/(which+'.o')),str(q/(which+'.bin'))],check=True)
 out='V:/masseffect/me1-sw2/out/130-safe-flags-extended/tests/'+q.name+'/generated'
 subprocess.run([str(T/'generate.exe'),out,(q/'caller.bin').read_bytes().hex(),(q/'callee.bin').read_bytes().hex()],check=True,capture_output=True)
 r=subprocess.run(['python3',str(T/'pilot.py')],env=dict(os.environ,CASE=c['name'],MASK=c['mask']),capture_output=True,text=True)
 (q/'run.log').write_text(r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(c['name']+' FAILED: '+(r.stdout+r.stderr)[-1500:])
 r=json.loads((q/'comparison.json').read_text());r.update(c);r['cases']=4096;(q/'comparison.json').write_text(json.dumps(r,indent=2))
 return dict(name=c['name'],status='PASS',cases=4096,mask=c['mask'])
selected=[c for c in cases if not os.environ.get('ONLY') or c['name'] in os.environ['ONLY'].split(',')]
(T/'scenario-definitions.json').write_text(json.dumps(cases,indent=2));results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for r in pool.map(one,selected):
  results.append(r);print(r['name'],'PASS',flush=True)
  (T/'results.json').write_text(json.dumps(dict(status='RUNNING',results=results),indent=2))
(T/'results.json').write_text(json.dumps(dict(status='PASS',scenarios=len(results),cases=len(results)*4096,results=results),indent=2))
