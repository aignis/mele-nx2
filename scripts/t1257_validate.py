from pathlib import Path
import subprocess,json,concurrent.futures,shutil,re,hashlib,importlib.util,sys
R=Path(__file__).resolve().parents[1];O=R/'out/t1257';N='107-profiler-fixed-ME1';D=R/'runtime/switch'/('build-'+N);E=D/(N+'-nx2.elf');B=Path('/home/icasula/e2-t1214-profiler')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(list(map(str,c)),cwd=R,stdout=f,stderr=f,check=True)
def main():
 if '--reuse-certified-gates' not in sys.argv:
  with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
   jobs=[pool.submit(run,['python3',R/'scripts/check_nro.py',R/'dist'/(N+'.nro'),E],'check_nro.log'),pool.submit(run,['python3',R/'scripts/e2_audit_09_isa.py',E,O/'isa.json'],'isa.log'),pool.submit(run,['python3',R/'scripts/t1257_binary.py',E,R/'dist'/(N+'.nro'),O/'binary'],'binary.log')]
   for j in jobs:j.result()
 assert not json.loads((O/'isa.json').read_text())['prohibited']
 dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble=pf_switch_init',str(E)],text=True);(O/'final-pf_switch_init.txt').write_text(dis);regs={};call=False
 for line in dis.splitlines():
  m=re.search(r'\b(mov|movk)\s+([xw]\d+), #0x([0-9a-f]+)(?:, lsl #(\d+))?',line)
  if m:
   op,reg,imm,shift=m.groups();reg=int(reg[1:]);imm=int(imm,16);shift=int(shift or 0);regs[reg]=((regs.get(reg,0)&~(0xffff<<shift))|(imm<<shift)) if op=='movk' else imm
  if re.search(r'\bbl\s+[0-9a-f]+ <pc_configure>',line):call=True;break
 assert call and (regs[1],regs[2],regs[3])==(1,210000000000,45000000000),regs
 proof={}
 for name in ['lift_session_fatal_write','lift_session_failure','lift_session_buffer_failure','pf_switch_principal']:
  z=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble='+name,str(E)],text=True);(O/(name+'.asm')).write_text(z);proof[name]=('<pf_switch_failure>' in z)
 assert not proof['lift_session_fatal_write'];assert proof['lift_session_failure']
 # An unused buffer failure function is collected in both105 and107; check its compiled object hook instead.
 if not proof['lift_session_buffer_failure']:
  original=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble=lift_session_buffer_failure',str(B/'runtime/switch/build-105-profiler-on-ME1/105-profiler-on-ME1-nx2.elf')],text=True);assert '<lift_session_buffer_failure>:' not in original
  obj=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dr','--disassemble=lift_session_buffer_failure',str(D/'lift_session.o')],text=True);assert 'pf_switch_failure' in obj;(O/'buffer-failure-object.asm').write_text(obj);proof['buffer_failure_object_retained_and_GC_matches105']=True
 bound=json.loads((O/'binary/receipt.json').read_text());assert bound['elf_sha256']==sha(E) and bound['nro_sha256']==sha(R/'dist'/(N+'.nro'));assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
 archives=lambda p:set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',p.read_text()))
 a=archives(D/(N+'.map'));old=archives(B/'runtime/switch/build-105-profiler-on-ME1/105-profiler-on-ME1.map');oldlib=str(B/'out/t1214/on/libguest_profiler_switch.a');assert a==(old-{oldlib})|{str(O/'libguest_profiler_switch.a')}
 prior=json.loads((B/'out/t1214/on/payload.json').read_text())['archives']
 for path in old-{oldlib}:assert sha(path)==prior[path]
 q=json.loads((O/'qemu/receipt.json').read_text());assert q['status']=='PASS'
 spec=importlib.util.spec_from_file_location('decoder','/mnt/v/masseffect/me1-sw2/out/profiler105-analysis/analyze.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 timing={}
 for name in ['original','repaired','explicit-fatal']:
  report=mod.analyze((O/'qemu'/(name+'.bin')).read_bytes());(O/'qemu'/(name+'-decoded.json')).write_text(json.dumps(report,indent=2));timing[name]=dict(header=report['configuration'],footer=report['footer'],status=report['status'],committed_records=report['committed_records'])
  if name=='repaired':
   assert report['complete'] and report['footer']['ticks']>0
   h=report['configuration'];f=report['footer'];assert h['start_ns']-h['guest_ns']==210000000000 and f['actual_start_ns']>=h['start_ns'] and f['end_ns']>=h['start_ns']+45000000000
  else:assert report['footer']['state']==4 and report['footer']['reason']==1
 (O/'validation.json').write_text(json.dumps(dict(status='PASS',effective_elf_arguments=dict(enable=regs[1],delay_ns=regs[2],duration_ns=regs[3]),fatal_call_sites=proof,archives={p:sha(p) for p in sorted(a)},qemu_timings=timing,scope='QEMU simulates Horizon tasks using exact producer sources and extracted actual transport; core payload objects unchanged from approved105. Timings synthetic, not physical. Decoder reference metadata is105; expected delay difference210 is intentional and verified against107 recipe.',label='Partial logical wall occupancy including waits; unchanged hooks, depth512, records8192 and100Hz. No FPS claim, FTP or physical test.'),indent=2))
 print('CHECK_NRO ISA PAYLOAD TIMING QEMU PASS',flush=True)
if __name__=='__main__':main()
