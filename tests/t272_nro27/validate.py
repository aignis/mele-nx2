from pathlib import Path
import subprocess,json,hashlib,fcntl,tempfile,re,os
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=T/'evidence';O=R/'out/t272';N='27-ME1-26-m1-stage-diagnostics';B=R/'runtime/switch'/('build-'+N);elf=B/(N+'-nx2.elf');nro=R/'runtime/switch'/(N+'.nro');sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def run(c,n):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);(E/(n+'.log')).write_text(('\n'.join(x for x in p.stdout.splitlines() if any(y in x for y in ['t196_', 'T249', 'T198', 'T209', 'M2'])) if n=='symbols' else p.stdout)+p.stderr);assert p.returncode==0,(n,p.returncode);return p.stdout
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
lib=O/'library-final/libshadps4_videocore_sw2.a';assert sha(lib)==json.loads((O/'library-final/manifest.json').read_text())['archive_sha256']
m=json.loads((E/'library.json').read_text());ar=sdk+'ar'
base=Path('/home/icasula/e2-t261-nro26/out/t261/library/libshadps4_videocore_sw2.a')
names=subprocess.check_output([ar,'t',str(base)],text=True).splitlines();assert names==subprocess.check_output([ar,'t',str(lib)],text=True).splitlines()
changed=[n for n in names if subprocess.check_output([ar,'p',str(base),n])!=subprocess.check_output([ar,'p',str(lib),n])];assert changed==m['changed_members']
assert 'VIDEOCORE_LIB='+str(lib) in json.loads((O/'make-command.json').read_text())
run(['python3',R/'scripts/check_nro.py',nro,elf],'check-nro');run(['python3',R/'scripts/t149_check_run_logs.py','--elf',elf],'run-link')
if not (E/'isa-elf.sha256').exists() or (E/'isa-elf.sha256').read_text()!=sha(elf):
 run(['python3',R/'scripts/e2_audit_09_isa.py',elf,E/'isa.json'],'isa')
 (E/'isa-elf.sha256').write_text(sha(elf))
a=json.loads((E/'isa.json').read_text());assert not a['prohibited'] and len(a['observed_sme_sve'])==25
old=json.loads(Path('/home/icasula/e2-t150-nro14/tests/t154_nro14/evidence/isa.json').read_text());assert [x[0] for x in a['observed_sme_sve']]==[x[0] for x in old['observed_sme_sve']]
nm=run([sdk+'nm','--defined-only',elf],'symbols');raw=elf.read_bytes()
assert 't272_mark' in nm and 't272_init' in nm
for x in ['t196_range','t196_lifetime','t196_wrap_allocate']:assert x in nm
for x in [b'oom_retry',b'deadline_ns=',b'returned_to_driver=',b'pending_bytes=',b'T251 build=',b'growth_allowed=',b'T272 build=',b'before_pop',b'refresh_result',b'anchor_pc=']:assert x in raw
# Verify exact library members supplying the changed functions in the final link map.
maptext=(B/(N+'.map')).read_text()
for x in ['T249', 't249_record', 'attempts', 'recovered']: assert x in nm
sym=next(x.split()[-1] for x in nm.splitlines() if 'UniqueBuffer6Create' in x)
disasm=run([sdk+'objdump','-d','--disassemble='+sym,elf],'m1-create-disassembly');assert 't249_record' in disasm and 'M28Snapshot' in disasm
sym=next(x.split()[-1] for x in nm.splitlines() if 'BufferCache12CreateBuffer' in x)
growth=run([sdk+'objdump','-d','--disassemble='+sym,elf],'growth-disassembly');assert 'vmaGetHeapBudgets' in growth and 'vmaGetMemoryProperties' in growth
assert 'BeforeReserve' not in nm
for x in ['T209', 'M2']: assert x in nm
for x in changed: assert str(lib)+'('+x+')' in maptext
build=re.search(r'"([0-9a-f]+)"',(B/'lift_build_identity.h').read_text())[1]
sym=next(x.split()[-1] for x in nm.splitlines() if 'MasterSemaphore7Refresh' in x)
refresh=run([sdk+'objdump','-d','--disassemble='+sym,elf],'refresh-disassembly');assert 't272_mark' in refresh or 'RefreshResult' in refresh
p=subprocess.run(['python3',str(T/'test_stages.py')],text=True,capture_output=True,env={**os.environ,'T272_BUILD':build});(E/'stage-suite.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(E/'validation.json').write_text(json.dumps(dict(status='PASS',build=build,changed_members=changed,library_sha256=sha(lib),qemu='AArch64 Linux short session + production M1 helper, durable stage writer and emitted Refresh body; success and injected DeviceLost during Flush/Pop aborts; omissions disabled/no_scheduler/callback/nested; PC and AArch64 fixtures; not Horizon or game boot'),indent=2))
print('PASS NRO27 library linkage, check_nro, ISA, short QEMU session/helper fixture')
