from pathlib import Path
import subprocess,os,json,re,hashlib,shutil,fcntl,sys
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=T/'evidence';E.mkdir(exist_ok=True);O=R/'out/t238';N='23-ME1-19-profile-capture';B=R/'runtime/switch'/('build-'+N);elf=B/(N+'-nx2.elf');nro=R/'runtime/switch'/(N+'.nro');sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def run(c,n,cwd=R):
 p=subprocess.run(list(map(str,c)),cwd=cwd,text=True,capture_output=True);(E/(n+'.log')).write_text(('\n'.join(x for x in p.stdout.splitlines() if any(y in x for y in ['t196_','lift_audio_'])) if n=='symbols' else p.stdout)+p.stderr);assert p.returncode==0,(n,p.returncode);return p.stdout
run(['python3',R/'scripts/check_nro.py',nro,elf],'check-nro')
run(['python3',R/'scripts/t149_check_run_logs.py','--elf',elf],'run-link')
if not (E/'isa.json').exists():run(['python3',R/'scripts/e2_audit_09_isa.py',elf,E/'isa.json'],'isa')
a=json.loads((E/'isa.json').read_text());assert not a['prohibited'];assert len(a['observed_sme_sve'])==25
old=json.loads(Path('/home/icasula/e2-t150-nro14/tests/t154_nro14/evidence/isa.json').read_text());assert [x[0] for x in a['observed_sme_sve']]==[x[0] for x in old['observed_sme_sve']]
raw=elf.read_bytes();nm=run([sdk+'nm','--defined-only',elf],'symbols')
for x in ['t196_range','t196_lifetime','t196_wrap_allocate']:assert x in nm
for x in [b'T238_PROFILE',b'ME1_F952_PROFILE_CAPTURE_V1',b'pending_bytes=']:assert x in raw
build=re.search(r'"([0-9a-f]+)"',(B/'lift_build_identity.h').read_text())[1]
print('PASS NRO23 check_nro,run logs, ISA and linkage')
