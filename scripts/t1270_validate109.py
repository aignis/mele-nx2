from pathlib import Path
import json,hashlib,subprocess,concurrent.futures,re,tempfile,sys
R=Path(__file__).resolve().parents[1];O=R/'out/t1270-compose109';N='109-publication-return-ME1';D=R/'runtime/switch'/('build-'+N);E=D/(N+'-nx2.elf');B=Path('/home/icasula/e2-t1214-profiler');T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(list(map(str,c)),cwd=R,stdout=f,stderr=f,check=True)
def main():
 if '--reuse-certified-gates' not in sys.argv:
  with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
   jobs=[pool.submit(run,['python3',R/'scripts/check_nro.py',R/'dist'/(N+'.nro'),E],'check_nro.log'),pool.submit(run,['python3',R/'scripts/e2_audit_09_isa.py',E,O/'isa.json'],'isa.log'),pool.submit(run,['python3',R/'scripts/t1270_binary.py',E,R/'dist'/(N+'.nro'),O/'binary'],'binary.log')]
   for j in jobs:j.result()
 bound=json.loads((O/'binary/receipt.json').read_text());assert bound['elf_sha256']==sha(E) and bound['nro_sha256']==sha(R/'dist'/(N+'.nro'))
 assert not json.loads((O/'isa.json').read_text())['prohibited'];assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
 old=json.loads((B/'out/t1214/off/payload.json').read_text());recipe=json.loads((O/'e3-inputs/compose-recipe.json').read_text());expected=old['runtime']|{'lift_session.o':recipe['runtime_object_sha256']};assert {p.name:sha(p) for p in D.glob('*.o')}==expected
 archives=lambda p:set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',p.read_text()))
 arcs=archives(D/(N+'.map'));base=archives(B/'runtime/switch/build-104-profiler-off-ME1/104-profiler-off-ME1.map');control='/home/icasula/e3-t964-graphics72-import/out/t964/libshadps4_videocore_sw2.a';candidate=O/'e3-inputs/libshadps4_videocore_sw2.a';assert arcs==(base-{control})|{str(candidate)}
 for p in base:assert sha(p)==old['archives'][p],p
 with tempfile.TemporaryDirectory(prefix='t1270-archive-') as temp:
  temp=Path(temp);a=temp/'base';b=temp/'candidate';a.mkdir();b.mkdir()
  for path,dest in [(control,a),(candidate,b)]:subprocess.run([T+'ar','x',str(path)],cwd=dest,check=True)
  native={p.name:sha(p) for p in a.iterdir()};modified={p.name:sha(p) for p in b.iterdir()};assert native.keys()==modified.keys();changed=sorted(n for n in native if native[n]!=modified[n]);assert changed==sorted(json.loads((O/'e3-inputs/receipt.json').read_text())['changed']);assert len(changed)==3 and len(native)-3==183
  members=dict(reference104=native,candidate=modified,changed=changed,unchanged=183)
  (O/'archive-members.json').write_text(json.dumps(members,indent=2))
 tokens=(B/'out/t1214/corpus.rsp').read_text().split();corpus={p:sha(p) for p in tokens};assert {Path(p).name:h for p,h in corpus.items()}=={x['name']:x['sha256'] for x in old['corpus']}
 for n in ['lift_session_fatal_write','lift_session_cpu_write']:
  z=subprocess.check_output([T+'objdump','-d','--disassemble='+n,str(E)],text=True);assert '<'+n+'>:' in z
  if n=='lift_session_cpu_write':assert '<pf_switch_failure>' not in z
  (O/(n+'.asm')).write_text(z)
 syms=subprocess.check_output([T+'nm','-C',str(E)],text=True);assert 'T1259::enabled' in syms and b'sdmc:/switch/me1-publication-return.cfg' in E.read_bytes();assert 'lift_registered_cpu_' not in syms;(O/'t1259-symbols.txt').write_text('\n'.join(x for x in syms.splitlines() if 'T1259::' in x or 'lift_session_cpu_write' in x)+'\n')
 assert json.loads((O/'e3-inputs/checks/checks.json').read_text())['result']=='PASS'
 report=dict(status='PASS',task='T1270 (retorno de publicaciones)',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',commits=recipe['commits'],reference104_sha256=sha(B/'dist/104-profiler-off-ME1.nro'),nro_sha256=sha(R/'dist'/(N+'.nro')),elf_sha256=sha(E),changed_objects=['lift_session.o'],unchanged_objects=len(expected)-1,archive_changed_members=changed,archive_unchanged_members=183,archives={p:sha(p) for p in sorted(arcs)},corpus=corpus,option=recipe['option'],scope=recipe['scope'],tests='E3 certified host/QEMU reused; see e3-inputs/checks/checks.json',profiler='exact104 OFF archive unchanged',LTO=False,CPU_metrics=False,physical='PENDING',FTP=False)
 assert report['reference104_sha256']==recipe['reference104_sha256'];(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('109 CHECK_NRO ISA PAYLOAD PASS',flush=True)
if __name__=='__main__':main()
