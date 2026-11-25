from pathlib import Path
import subprocess,json,os,hashlib,shutil,gzip
R=Path(__file__).resolve().parents[2];O=R/'out/t154';E=Path(__file__).parent/'evidence';TARGET='14-ME1-13-run-logs';SDK='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';env={**os.environ,'PATH':'/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:'+os.environ['PATH']}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n):
 with (E/(n+'.log')).open('w') as f:p=subprocess.run(list(map(str,c)),cwd=R,env=env,stdout=f,stderr=subprocess.STDOUT)
 assert p.returncode==0,(n,p.returncode)
elf=R/'runtime/switch'/('build-'+TARGET)/(TARGET+'-nx2.elf');nro=R/'runtime/switch'/(TARGET+'.nro')
run(['python3','-B',R/'scripts/check_nro.py',nro,elf],'check-nro')
run(['python3','-B',R/'scripts/e2_audit_09_isa.py',elf,E/'isa.json'],'isa')
run(['python3','-B',R/'scripts/t149_check_run_logs.py','--elf',elf],'linked-run-logs')
a=json.loads((E/'isa.json').read_text());old=json.loads(Path('/home/icasula/e2-t135-combined/out/t135/isa.json').read_text())
assert not a['prohibited'];assert [x[0] for x in a['observed_sme_sve']]==[x[0] for x in old['observed_sme_sve']]
(E/'isa-comparison.json').write_text(json.dumps(dict(prohibited=0,observed=len(a['observed_sme_sve']),same_functions_as13=True),indent=2))
lib=O/'libshadps4_videocore_sw2.a';base=Path('/home/icasula/e2-t135-combined/out/t135/libshadps4_videocore_sw2.a');names=subprocess.check_output([SDK+'ar','t',lib],text=True).splitlines();changed=[]
for n in names:
 if subprocess.check_output([SDK+'ar','p',base,n])!=subprocess.check_output([SDK+'ar','p',lib,n]):changed.append(n)
assert len(changed)==6,changed
(E/'archive-delta.json').write_text(json.dumps(dict(changed=changed,inherited=len(names)-len(changed),members=len(names)),indent=2))
shutil.copyfile(O/'final-overlay/manifest.json',E/'vulkan-overlay.json');shutil.copyfile(O/'commands.json',E/'commands.json');shutil.copyfile(O/'source-delta-vs13.json',E/'source-delta-vs13.json')
for p in O.glob('*.log'):
 with p.open('rb') as src,gzip.open(E/(p.name+'.gz'),'wb') as dst:shutil.copyfileobj(src,dst)
(R/'dist').mkdir(exist_ok=True);dest=R/'dist'/(TARGET+'.nro');shutil.copyfile(nro,dest)
data=dict(task='T154',status='READY_FOR_FTP',target=TARGET,branch='e2/t150-nro14',base='f5e12abc7eff12d49e448d872f2f0caa66a77944',composition13='a3e8d2f2312b851d64322d2a1edbcff89c2c708f',logs_commit='2c5b7b8bef72b926db27e8c645dc3def5ce77ee7',nro=dict(path=str(dest),bytes=dest.stat().st_size,sha256=sha(dest)),elf=dict(path=str(elf),sha256=sha(elf)),gates=dict(check_nro='PASS',isa='PASS',linked_run_logs='PASS',two_starts='Reused E1 byte-identical session/routing sources; fixture PASS both native and AArch64'),scope='Diagnostic build; no new five-seed bank by decision646; no console validation claimed',original13_preserved=True)
(E/'delivery.json').write_text(json.dumps(data,indent=2)+'\n');(R/'dist'/(TARGET+'.delivery.json')).write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data),flush=True)
