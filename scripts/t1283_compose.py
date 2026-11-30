from pathlib import Path
import json,subprocess,hashlib,shutil,os,re,concurrent.futures
R=Path(__file__).resolve().parents[1];O=R/'out/t1283';B=Path('/home/icasula/e2-t1257-profiler107');BO=B/'out/t1257';S=Path('/mnt/v/masseffect/me1-sw2/out/t1281');N='110-profiler-transfer-ME1';OLD='107-profiler-fixed-ME1';D=R/'runtime/switch'/('build-'+N);BD=B/'runtime/switch'/('build-'+OLD);T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(list(map(str,c)),cwd=cwd,env=env,stdout=f,stderr=f,check=True)
def main():
 O.mkdir(parents=True,exist_ok=True);D.mkdir(parents=True,exist_ok=True)
 recipe=json.loads((S/'e2-recipe.json').read_text());assert sha(B/'dist'/(OLD+'.nro'))==recipe['reference_nro_sha256']
 for n,h in json.loads((S/'receipt.json').read_text())['files'].items():assert sha(S/n)==h,n
 expected=json.loads((BO/'objects.json').read_text())['candidate'];assert {p.name:sha(p) for p in BD.glob('*.o')}==expected
 assert sha(BD/'runtime_lift.o')==recipe['object_delta']['runtime_lift.o']['reference_sha256']
 assert sha(BO/'libguest_profiler_switch.a')==recipe['archive']['reference_sha256']
 assert not (D/(N+'-nx2.elf')).exists(),'Requires clean output'
 for p in BD.iterdir():
  if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(p,D/p.name)
 shutil.copy2(S/'runtime_lift.o',D/'runtime_lift.o');shutil.copy2(S/'libguest_profiler_switch.a',O/'libguest_profiler_switch.a')
 members={}
 for n,h in json.loads((BO/'recipe.json').read_text())['library_members'].items():
  v=subprocess.check_output([T+'ar','p',str(O/'libguest_profiler_switch.a'),n]);members[n]=hashlib.sha256(v).hexdigest()
 changed=[n for n,h in json.loads((BO/'recipe.json').read_text())['library_members'].items() if h!=members[n]]
 assert set(changed)==set(recipe['archive']['changed_members'])
 for n in ['lift-gen','pd3-gen','codex-imports']:
  d=R/'out'/n
  if not d.exists():d.symlink_to(Path('/home/icasula/e2-t1214-profiler/out')/n,target_is_directory=True)
 for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py','scripts/check_nro.py','scripts/e2_audit_09_isa.py','scripts/t1257_binary.py']:
  shutil.copy2((BO/'effective-build'/n) if (BO/'effective-build'/n).exists() else B/n,R/n)
 prior=json.loads((BO/'recipe.json').read_text());cmd=[x.replace(OLD,N) for x in prior['command']];cmd=[('T1214_PROFILER_LIB='+str(O/'libguest_profiler_switch.a')) if x.startswith('T1214_PROFILER_LIB=') else x for x in cmd]
 write(O/'recipe.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch'),integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',reference107=recipe['reference_nro_sha256'],source_commit=recipe['commit'],configuration=recipe['configuration']))
 run(cmd,'run-link.log',R/'runtime/switch',os.environ|prior['env'])
 actual={p.name:sha(p) for p in D.glob('*.o')};assert actual.keys()==expected.keys();delta=[n for n in actual if actual[n]!=expected[n]];assert delta==['runtime_lift.o'],delta
 write(O/'objects.json',dict(reference107=expected,candidate=actual,changed=delta,archive_members=members,archive_changed=changed,hooks='bridge.S.o and complete instrumented corpus unchanged'))
 E=D/(N+'-nx2.elf');NR=R/'dist'/(N+'.nro')
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  jobs=[pool.submit(run,['python3',R/'scripts/check_nro.py',NR,E],'check_nro.log'),pool.submit(run,['python3',R/'scripts/e2_audit_09_isa.py',E,O/'isa.json'],'isa.log'),pool.submit(run,['python3',R/'scripts/t1257_binary.py',E,NR,O/'binary'],'binary.log')]
  for j in jobs:j.result()
 assert not json.loads((O/'isa.json').read_text())['prohibited'];assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
 archives=lambda p:set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',p.read_text()))
 a=archives(D/(N+'.map'));old=archives(BD/(OLD+'.map'));oldlib=str(BO/'libguest_profiler_switch.a');assert a==(old-{oldlib})|{str(O/'libguest_profiler_switch.a')}
 priorval=json.loads((BO/'validation.json').read_text())
 for p in old-{oldlib}:assert sha(p)==priorval['archives'][p],p
 # Freeze hashes of the instrumented corpus and all other link response inputs.
 rsp=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus.rsp');corpus={p:sha(p) for p in rsp.read_text().split()}
 write(O/'payload.json',dict(archives={p:sha(p) for p in sorted(a)},corpus_rsp_sha256=sha(rsp),corpus=corpus,reference='Exact effective 107 object set and archive hashes'))
 dis=subprocess.check_output([T+'objdump','-d','--disassemble=pf_switch_init',str(E)],text=True);(O/'pf_switch_init.asm').write_text(dis);regs={}
 for line in dis.splitlines():
  m=re.search(r'\b(mov|movk)\s+([xw]\d+), #0x([0-9a-f]+)(?:, lsl #(\d+))?',line)
  if m:
   op,reg,imm,shift=m.groups();reg=int(reg[1:]);imm=int(imm,16);shift=int(shift or 0);regs[reg]=((regs.get(reg,0)&~(0xffff<<shift))|(imm<<shift)) if op=='movk' else imm
  if re.search(r'\bbl\s+[0-9a-f]+ <pc_configure>',line):break
 assert (regs[1],regs[2],regs[3])==(1,210000000000,45000000000),regs
 write(O/'validation.json',dict(status='PASS',switch_objects='E1 verified receipt hashes',clean_link=True,check_nro=True,ISA=True,binary_conversion=True,configuration=recipe['configuration'],E1_tests_reused=True,integrated_evidence='adapter-qemu-1.log: separate UI and guest owners, 411 PF_VALID attributed records; source assertions enforce lost=0 and addresses. No physical validation.',no_FTP=True))
 print('T1283 LINK CHECK_NRO ISA PAYLOAD PASS',flush=True)
if __name__=='__main__':main()
