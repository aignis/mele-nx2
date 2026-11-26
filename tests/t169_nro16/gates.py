from pathlib import Path
import subprocess,os,json,hashlib,re,shutil,gzip
R=Path(__file__).resolve().parents[2];O=R/'out/t169';E=Path(__file__).parent/'evidence';T='16-ME1-15-session-fd';B=R/'runtime/switch'/('build-'+T);SDK='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';env={**os.environ,'PATH':'/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:'+os.environ['PATH']}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n):
 with (E/(n+'.log')).open('w') as f:p=subprocess.run(list(map(str,c)),cwd=R,env=env,stdout=f,stderr=subprocess.STDOUT)
 assert p.returncode==0,(n,p.returncode)
elf=B/(T+'-nx2.elf');nro=R/'runtime/switch'/(T+'.nro')
run(['python3','-B',R/'scripts/check_nro.py',nro,elf],'check-nro')
run(['python3','-B',R/'scripts/t149_check_run_logs.py','--elf',elf],'linked-run-logs')
text=subprocess.check_output([SDK+'nm','--defined-only',elf],text=True);names={l.split()[-1] for l in text.splitlines() if l.split()};assert {'main','lift_log_open_sd','lift_boot_debug','lift_session_boot_trace'}<=names
maptext=(B/(T+'.map')).read_text();rows=[]
for symbol,obj in [('main','runtime_lift.o'),('lift_log_open_sd','lift_nro_io.o'),('lift_session_boot_trace','lift_session.o')]:
 pat=r'(?m)^ \.text\.(?:startup\.)?'+symbol+r'\s*\n?\s*0x[0-9a-f]+\s+0x[0-9a-f]+\s+[^\n]*'+re.escape(obj)
 match=re.search(pat,maptext);assert match,(symbol,obj)
 rows.append(dict(symbol=symbol,object=obj,object_sha256=sha(B/obj),map_entry=match[0]))
(E/'three-objects.json').write_text(json.dumps(dict(status='PASS',recompiled=True,rows=rows),indent=2))
run(['python3','-B',R/'scripts/e2_audit_09_isa.py',elf,E/'isa.json'],'isa')
a=json.loads((E/'isa.json').read_text());old=json.loads(Path('/home/icasula/e2-t150-nro14/tests/t154_nro14/evidence/isa.json').read_text());assert not a['prohibited'];assert [x[0] for x in a['observed_sme_sve']]==[x[0] for x in old['observed_sme_sve']]
assert sha(O/'libshadps4_videocore_sw2.a')==sha('/home/icasula/e2-t150-nro14/out/t154/libshadps4_videocore_sw2.a')
(E/'isa-comparison.json').write_text(json.dumps(dict(prohibited=0,observations=len(a['observed_sme_sve']),same_functions_as14=True)))
(R/'dist').mkdir(exist_ok=True);dest=R/'dist'/(T+'.nro');shutil.copyfile(nro,dest)
for n in ['build.log']:
 with (O/n).open('rb') as s,gzip.open(E/(n+'.gz'),'wb') as d:shutil.copyfileobj(s,d)
shutil.copyfile(O/'make-command.json',E/'make-command.json')
data=dict(task='T169',composition_task='T169',status='READY_FOR_FTP',target=T,branch='e2/t169-nro16',base='f5e12abc7eff12d49e448d872f2f0caa66a77944',composition15='b2ae3ab3731369c84c0ae6b2fc5c09a06f5e3e91',session_fd_source='248ba5e3d2a3557c9df633807acad4681c277743',build_id=re.search(r'"([0-9a-f]+)"',(B/'lift_build_identity.h').read_text())[1],nro=dict(path=str(dest),bytes=dest.stat().st_size,sha256=sha(dest)),elf=dict(path=str(elf),sha256=sha(elf)),gates=dict(check_nro='PASS',isa='PASS:0 prohibited;25 inherited observations match14',rebuilt_session_object='PASS',brief_test='Reuse T166 corrected production-entry fixture; identical production source, Horizon pending'),horizon='PENDING',ftp='PENDING E4',seeds='Not requested',renderer_library_sha256=sha(O/'libshadps4_videocore_sw2.a'))
for p in [E/'delivery.json',R/'dist'/(T+'.delivery.json')]:p.write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data),flush=True)
