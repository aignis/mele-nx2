from pathlib import Path
import subprocess,os,json,re,hashlib,shutil,fcntl,sys
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=T/'evidence';E.mkdir(exist_ok=True);O=R/'out/t221';N='22-ME1-19-audio-diagnostics';B=R/'runtime/switch'/('build-'+N);elf=B/(N+'-nx2.elf');nro=R/'runtime/switch'/(N+'.nro');sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def run(c,n,cwd=R):
 p=subprocess.run(list(map(str,c)),cwd=cwd,text=True,capture_output=True);(E/(n+'.log')).write_text(('\n'.join(x for x in p.stdout.splitlines() if any(y in x for y in ['t196_','lift_audio_'])) if n=='symbols' else p.stdout)+p.stderr);assert p.returncode==0,(n,p.returncode);return p.stdout
run(['python3',R/'scripts/check_nro.py',nro,elf],'check-nro')
run(['python3',R/'scripts/t149_check_run_logs.py','--elf',elf],'run-link')
if not (E/'isa.json').exists():run(['python3',R/'scripts/e2_audit_09_isa.py',elf,E/'isa.json'],'isa')
a=json.loads((E/'isa.json').read_text());assert not a['prohibited'];assert len(a['observed_sme_sve'])==25
old=json.loads(Path('/home/icasula/e2-t150-nro14/tests/t154_nro14/evidence/isa.json').read_text());assert [x[0] for x in a['observed_sme_sve']]==[x[0] for x in old['observed_sme_sve']]
raw=elf.read_bytes();nm=run([sdk+'nm','--defined-only',elf],'symbols')
for x in ['t196_range','t196_lifetime','t196_wrap_allocate','lift_audio_session_sample','lift_audio_diag_pad']:assert x in nm
for x in [b'pcm_nz=',b'accepted_nz=',b'pop_nz=',b'release_nz=',b'pad_presses=',b'process_available_valid=',b'pending_bytes=']:assert x in raw
build=re.search(r'"([0-9a-f]+)"',(B/'lift_build_identity.h').read_text())[1]
S=R/'runtime/switch/source';exe=O/'audio-boot'
run(['aarch64-linux-gnu-gcc','-static','-O2','-DME1_AUDIO','-I'+str(S),T/'audio_boot.c',*[S/(x+'.c') for x in ['lift_session','lift_audio_session','lift_audio_diag','lift_audio_core']],'-o',exe],'fixture-build')
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
d=O/'qemu-runs'/build/'00000000000000010000000000000002';d.mkdir(parents=True,exist_ok=False);session=d/'session.partial';log=d/'t8-telemetry.log'
run(['qemu-aarch64-static','-cpu','max',exe,session,log,build],'qemu',d)
fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
sys.path.insert(0,str(R/'scripts'));from t220_audio_windows import read
samples=read(log,build,'00000000000000010000000000000002');assert len(samples)>=2
v=samples[2][1];u=samples[1][1]
for x in ['out','input_nz','pcm_nz','accepted_nz','pop_nz','append_nz','release_nz','pad_presses']:assert v[x]-u[x]==1,(x,u,v)
assert 'RUN_BEGIN' in session.read_text() and 'RUN_END' in session.read_text()
shutil.copyfile(log,E/'qemu-telemetry.log');shutil.copyfile(session,E/'qemu-session.partial')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
D=R/'dist';D.mkdir(exist_ok=True);dest=D/(N+'.nro');shutil.copyfile(nro,dest)
source=json.loads(Path('/home/icasula/e3-t220-to-e2.json').read_text())
data=dict(status='READY_FOR_FTP',target=N,branch='e2/t221-nro22',composition19=source['base'],audio_source=source['commit'],build_id=build,nro=dict(path=str(dest),bytes=dest.stat().st_size,sha256=sha(dest)),elf=dict(path=str(elf),sha256=sha(elf)),gates=dict(check_nro='PASS',isa='PASS 0 prohibited,25 inherited',telemetry19='PASS unchanged library and linked symbols',qemu='PASS short AArch64 session fixture; injected counters persisted with build/run; two valid batches and deltas; not Horizon or guest playback'),protocol=source['protocol'],ftp='PENDING E4',audible_correlation='PENDING console')
for p in [E/'delivery.json',D/(N+'.delivery.json')]:p.write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data),flush=True)
