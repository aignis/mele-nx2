"""Build paired terminal-only diagnostics, retaining each baseline corpus/runtime order."""
from pathlib import Path
import json,hashlib,subprocess,sys,copy,os
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2466-paired-terminal';B=Path('/tmp/me1-build/t2466');B.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(W/'scripts/t2456'));from prepare import hook
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def run(c):
 p=subprocess.run(c,capture_output=True,text=True);assert p.returncode==0,(c,p.stderr[-3000:]);return p.stdout

def probe(row,kind,ret=False):
 s=hook(row,kind).replace('    bl t2456_audio_record',f'    movz x2, #{int(row["pc"],16)&65535}\n    movk x2, #{int(row["pc"],16)>>16}, lsl #16\n    bl t2466_event')
 if ret:s=s.replace('    ldr x1, [sp, #160]','    mov x1, #0')
 return s

def main():
 delta=read(R/'out/t2423-audio-order/delta.json')['sites'];frozen=read(W/'metadata/tasks/T2459/receipt.json')['artifacts'];frozen={k:dict(v,path=v['path'].replace('V:\\','/mnt/v/').replace('\\','/').replace('V:/','/mnt/v/')) for k,v in frozen.items()}
 for x in frozen.values():assert sha(x['path'])==x['sha256']
 source=(O/'threads.original.c').read_text();receipt=read(R/'out/t2039-thor-f1/lift_threads.receipt.json');assert sha(O/'threads.original.c')==receipt['sources'][0]['git_blob_sha256']
 source='extern void t2466_context(unsigned long,unsigned long,unsigned long);\nextern void t2466_event(unsigned long,unsigned long,unsigned long,unsigned long);\nextern void t2466_target(unsigned long,unsigned long,unsigned long,unsigned long,unsigned long);\nextern void t2466_dump(void);\n'+source
 edits={
 ' uint64_t fn=t->guest_fn,arg=t->guest_arg,gsp=t->guest_sp,fs=t->tls_off;':' uint64_t fn=t->guest_fn,arg=t->guest_arg,gsp=t->guest_sp,fs=t->tls_off;\n t2466_context(slot,t->generation,arg);',
 ' t->result=result;t->native_bound=0;':' t2466_event(5,t->guest_arg,0,result);if(t->guest_fn==0x5eba90)t2466_dump();\n t->result=result;t->native_bound=0;',
 ' __atomic_store_n(&t->state,TH_FREE,__ATOMIC_RELEASE);\n lift_mutex_unlock(&thread_lock);*value=result;return 0;':' t2466_target(6,idx,gen,t->guest_arg,result);t2466_dump();\n __atomic_store_n(&t->state,TH_FREE,__ATOMIC_RELEASE);\n lift_mutex_unlock(&thread_lock);*value=result;return 0;',
 ' t->native_created=1;t->native_ready=1;':' t2466_target(0,idx,t->generation,t->guest_arg,t->guest_fn);\n t->native_created=1;t->native_ready=1;',
 '  if(!rc){t->native_created=t->native_ready=0;':'  if(!rc){t2466_target(6,i,t->generation,t->guest_arg,t->result);t2466_dump();t->native_created=t->native_ready=0;'}
 for old,new in edits.items():assert source.count(old)==1,old;source=source.replace(old,new)
 (O/'threads.c').write_text(source)
 cmd=receipt['command'][:]+['-I'+str(O)];cmd[cmd.index('-o')+1]=str(O/'threads.o');cmd[cmd.index('-c')+1]=str(O/'threads.c');cmd[cmd.index('-MF')+1]=str(B/'threads.d');run(cmd)
 run(['aarch64-linux-gnu-gcc','-c','-O2','-pthread',str(W/'scripts/t2466/terminal.c'),'-o',str(O/'terminal.o')])
 # Same opt-in main harness, separately composed with each baseline; no F4 corpus in control.
 pairs={}
 for side,base,asm in [('control','t2328-af-variant','t2328-af-variant/elf/code_124.s'),('candidate','t2438-f4-thor','t2423-audio-order/code_124.s')]:
  out=O/side;out.mkdir(exist_ok=True);m=read(R/'out'/base/'thor-manifest.json');s=(R/'out'/asm).read_text();original=s
  for pc,kind in [('0x5eb7c7',1),('0x5ebb05',2),('0x5ebb56',3)]:
   row=next(x for x in delta if x['pc']==pc);assert s.count(row['after'])==1,(side,pc);s=s.replace(row['after'],row['after']+probe(row,kind),1)
  marker='    // 0x5ebb7d: RET\n';assert s.count(marker)==1
  row=dict(pc='0x5ebb7d',after='mov x16, x20',ordinary='str x0',width=8,offset=0)
  s=s.replace(marker,marker+probe(row,4,True))
  (out/'code_124.s').write_text(s);run(['aarch64-linux-gnu-gcc','-c','-march=armv8.4-a+rcpc+lse',str(out/'code_124.s'),'-o',str(out/'code_124.o')])
  repl={}
  for x in m['retained_inputs']:
   assert sha(x['path'])==x['sha256'],x['path'];name=Path(x['path']).name
   if name=='code_124.o':repl[x['path']]=str(out/'code_124.o')
   if name=='lift_threads.o':repl[x['path']]=str(O/'threads.o')
   if name=='main-effective.o':repl[x['path']]=str(R/'out/t2453/main-effective.o')
  assert len(repl)==3
  cmd=[repl.get(t,t) for t in m['link_command']];elf=out/'thor.elf';cmd[cmd.index('-o')+1]=str(elf);cmd=[('-Wl,-Map,'+str(out/'thor.map')) if t.startswith('-Wl,-Map') else t for t in cmd];cmd.append(str(O/'terminal.o'));run(cmd)
  inputs=[dict(x,path=repl.get(x['path'],x['path']),sha256=sha(repl.get(x['path'],x['path']))) for x in m['retained_inputs']]+[dict(path=str(O/'terminal.o'),sha256=sha(O/'terminal.o'),corpus=False)]
  q=run(['env','ME1_T2453_SELFTEST=1','qemu-aarch64-static','-cpu','max',str(elf)]);assert 'PASS_T2453_EXACT_ELF_HLE_DELIVERY_10_READS' in q;(out/'qemu.log').write_text(q)
  pairs[side]=dict(binary=dict(path=str(elf),sha256=sha(elf),bytes=elf.stat().st_size),baseline=m['binary'],retained_inputs=inputs,link_command=cmd,source_sha256=hashlib.sha256(original.encode()).hexdigest(),diagnostic_source_sha256=sha(out/'code_124.s'),QEMU='PASS_EXACT_ELF_HLE_SELFTEST',scope='Terminal audio observer only; full original baseline retained except code_124 probes, shared native lifecycle logger, same opt-in active main')
 for x in frozen.values():assert sha(x['path'])==x['sha256']
 (O/'candidates.json').write_text(json.dumps(dict(task='T2466',status='PAIRED_DIAGNOSTICS_OFFLINE_ONLY',pairs=pairs,preserved=frozen),indent=2)+'\n')
 print('PASS paired link/QEMU; original baselines conserved; terminal recorder separate from general trace')
if __name__=='__main__':main()
