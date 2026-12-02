import pathlib,subprocess
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2174-id-buckets');R=O/'source'
subprocess.run(['python3',str(R/'scripts/t2040/bank.py'),str(R),str(O/'bank')],check=True)
# Reuse literal registration tests, accepting the intended slot reads of ID buckets.
s=(R/'scripts/t2154/bank.py').read_text(encoding='utf-8-sig').replace("status='EXPECTED_OLD_FILTER_FAILURE' if negative else 'PASS'","status='PASS_ID_BUCKETS' if negative else 'PASS'")
# Assert the real Entry type in the compiled fixture.
s=s.replace("Slots slot_images;PageTable", "static_assert(std::is_same_v<typename Traits::Entry,ImageIds>);Slots slot_images;PageTable")
for suffix,args in [('switch',[]),('linux',['--linux'])]:
 p=O/('registration-'+suffix+'.py');p.write_text(s)
 subprocess.run(['python3',str(p),str(R),str(O/('registration-'+suffix)),'--expect-old-filter',*args],check=True)
p=R/'scripts/t2040/build.py'
s=p.read_text(encoding='utf-8-sig').replace('t2040-f2-first-page','t2174-id-buckets').replace('/tmp/me1-build/t2040','/tmp/me1-build/t2174').replace("task='T2040'","task='T2174'")
s='\n'.join(l for l in s.splitlines() if not l.startswith("subprocess.run(['python3',str(R/'scripts/t2040/bank.py')"))
exec(compile(s,str(p),'exec'))
