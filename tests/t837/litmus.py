"""Arm-model checks, separate from QEMU functional equivalence (T836/T838)."""
from pathlib import Path
import subprocess,json,hashlib,re,sys
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'))
from dmb_covered import rewrite
from verify import verify
out=r/'out/t837/litmus';out.mkdir(parents=True,exist_ok=True)
fixtures=r/'tests/t837/litmus';fixtures.mkdir(exist_ok=True)
h=Path('/home/icasula/tools/herd79');lib=h/'libc/usr/lib/x86_64-linux-gnu';modeldir=h/'usr/share/herdtools7/herd';model=modeldir/'aarch64.cat'
cmd=[str(lib/'ld-linux-x86-64.so.2'),'--library-path',str(lib),str(h/'usr/bin/herd7'),'-set-libdir',str(modeldir)]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
versions={name:subprocess.check_output(command,text=True).strip() for name,command in [('herd',cmd+['-version']),('loader',[str(lib/'ld-linux-x86-64.so.2'),'--version'])]}
# Memory boundaries: R->R, W->W, W->R, R->W. All addresses normal shared memory.
specs={
 'MP_read':(['MOV W0,#1','STR W0,[X1]','DMB ISH','STR W0,[X2]'],['LDR W0,[X1]','DMB ISHLD','ADD W3,W0,#1','DMB ISH','LDR W4,[X2]'],1,'exists (1:X0=1 /\\ 1:X4=0)'),
 'MP_write':(['MOV W0,#1','STR W0,[X1]','DMB ISHLD','ADD W3,W0,#1','DMB ISH','STR W0,[X2]'],['LDR W0,[X1]','DMB ISH','LDR W4,[X2]'],0,'exists (1:X0=1 /\\ 1:X4=0)'),
 'SB':(['MOV W0,#1','STR W0,[X1]','DMB ISHLD','ADD W3,W0,#1','DMB ISH','LDR W4,[X2]'],['MOV W0,#1','STR W0,[X1]','DMB ISH','LDR W4,[X2]'],0,'exists (0:X4=0 /\\ 1:X4=0)'),
 'LB':(['LDR W0,[X1]','DMB ISHLD','ADD W3,W0,#1','DMB ISH','MOV W4,#1','STR W4,[X2]'],['LDR W0,[X1]','DMB ISH','MOV W4,#1','STR W4,[X2]'],0,'exists (0:X0=1 /\\ 1:X0=1)'),
 # Illegal crossing of a load: the trailing full barrier cannot restore R->R before it.
 'load_boundary':(['MOV W0,#1','STR W0,[X1]','DMB ISH','STR W0,[X2]'],['LDR W0,[X1]','DMB ISHLD','LDR W4,[X2]','DMB ISH'],1,'exists (1:X0=1 /\\ 1:X4=0)'),
 # Illegal crossing of a store: the trailing full barrier cannot restore preceding R->W.
 'store_boundary':(['LDR W0,[X1]','DMB ISHLD','MOV W4,#1','STR W4,[X2]','DMB ISH'],['LDR W0,[X1]','DMB ISH','MOV W4,#1','STR W4,[X2]'],0,'exists (0:X0=1 /\\ 1:X0=1)'),
}
results={}
for name,(p0,p1,target,condition) in specs.items():
 original=[p0,p1];body='\n'.join(original[target])+'\n';candidate,w=rewrite(body);verify(body,candidate,w)
 boundary=name.endswith('boundary')
 assert len(w)==(0 if boundary else 1),name
 variants={'original':original,'candidate':[list(p0),list(p1)]}
 variants['candidate'][target]=candidate.strip().splitlines()
 # Negative controls must produce the weak result the legal candidate forbids.
 if boundary:
  mutant=[list(p0),list(p1)];mutant[target].remove('DMB ISHLD');variants['illegal_cross_access']=mutant
 else:
  for label,replacement in [('remove_cover',None),('weaken_cover','DMB ISHST' if name in ('MP_read','LB') else 'DMB ISHLD')]:
   mutant=[list(x) for x in variants['candidate']];a=mutant[target];idx=next(i for i,s in enumerate(a) if s.lower()=='dmb ish')
   if replacement:a[idx]=replacement
   else:a.pop(idx)
   variants[label]=mutant
 states={};rows=[]
 for tag,program in variants.items():
  ident='T837_'+name+'_'+tag
  paired=[]
  for i in range(max(map(len,program))):paired.append(' | '.join(p[i] if i<len(p) else 'NOP' for p in program)+' ;')
  text='AArch64 '+ident+'\n{ 0:X1=x; 0:X2=y; 1:X1=y; 1:X2=x; }\n P0 | P1 ;\n'+'\n'.join(paired)+'\n'+condition+'\n'
  f=fixtures/(name+'-'+tag+'.litmus');f.write_text(text)
  command=cmd+['-model',str(model),'-exit','true',str(f)]
  run=subprocess.run(command,capture_output=True,text=True,timeout=60)
  (out/(name+'-'+tag+'.log')).write_text(run.stdout+run.stderr)
  assert run.returncode==0,(name,tag,run.stderr)
  match=re.search(r'^States (\d+)\n(.*?)\n(?:No|Ok)\n',run.stdout,re.M|re.S)
  assert match,(name,tag,run.stdout)
  states[tag]=sorted(match[2].splitlines())
  observation=re.search(r'^Observation \S+ (Never|Sometimes|Always) ',run.stdout,re.M)
  assert observation,(name,tag,run.stdout)
  expected='Never' if tag in ('original','candidate') else 'Sometimes'
  assert observation[1]==expected,(name,tag,observation[1],expected)
  rows.append({'variant':tag,'command':command,'returncode':run.returncode,'fixture':str(f),'fixture_sha256':sha(f),'log':str(out/(name+'-'+tag+'.log')),'observation':observation[1],'states':states[tag]})
 assert states['original']==states['candidate'],name
 results[name]={'full_outcome_sets_equal':True,'pass':True,'runs':rows}
report={'pass':True,'model':str(model),'model_sha256':sha(model),'versions':versions,'executable_sha256':sha(h/'usr/bin/herd7'),'loader_sha256':sha(lib/'ld-linux-x86-64.so.2'),'libc_sha256':sha(lib/'libc.so.6'),'model_dependencies':{str(p):sha(p) for p in sorted(modeldir.glob('*.cat'))},'normal_memory_common_ISH_domain':True,'results':results,'scope':'finite litmus witnesses for T836 contract, not exhaustive proof of all Arm programs; independent per-deletion no-memory same-block verification supplies the structural proof; QEMU is functional only'}
(out/'results.json').write_text(json.dumps(report,indent=2))
print('ARM MODEL PASS',len(results),'families',sum(len(x['runs']) for x in results.values()),'runs; original/candidate outcome sets equal; all weakened controls detected')
