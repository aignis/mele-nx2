from pathlib import Path
import subprocess,json,hashlib,fcntl,tempfile,re,os
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=T/'evidence';O=R/'out/t261';N='26-ME1-19-adaptive-retry-shared';B=R/'runtime/switch'/('build-'+N);elf=B/(N+'-nx2.elf');nro=R/'runtime/switch'/(N+'.nro');sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def run(c,n):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);(E/(n+'.log')).write_text(('\n'.join(x for x in p.stdout.splitlines() if any(y in x for y in ['t196_', 'T249', 'T198', 'T209', 'M2'])) if n=='symbols' else p.stdout)+p.stderr);assert p.returncode==0,(n,p.returncode);return p.stdout
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
lib=O/'library/libshadps4_videocore_sw2.a';assert sha(lib)=='e20695a9d319c6a9182a15d3294943c2d32bbe737209a8e5451d99fa991f5891'
m=json.loads((E/'library.json').read_text());ar=sdk+'ar'
base=Path('/home/icasula/e2-t200-nro19/out/t200/library/libshadps4_videocore_sw2.a')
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
for x in ['t196_range','t196_lifetime','t196_wrap_allocate']:assert x in nm
for x in [b'oom_retry',b'deadline_ns=',b'returned_to_driver=',b'pending_bytes=',b'T251 build=',b'growth_allowed=']:assert x in raw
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
S=R/'runtime/switch/source';run(['aarch64-linux-gnu-gcc','-O2','-c',S/'lift_session.c','-o',O/'session.o'],'session-build')
tool='/home/icasula/e2-t238-toolchain'
cxx=tool+'/usr/bin/aarch64-linux-gnu-g++-13'
extra=['-B/usr/aarch64-linux-gnu/lib/','-L/usr/aarch64-linux-gnu/lib','-B/usr/aarch64-linux-gnu/bin/','-I/usr/aarch64-linux-gnu/include','-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-I'+tool+'/usr/aarch64-linux-gnu/include/c++/13','-I'+tool+'/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-L'+tool+'/usr/aarch64-linux-gnu/lib']
up=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals')
run([cxx,*extra,'-std=c++23','-O2','-static','-I'+str(S),'-I'+str(R/'renderer/switch_videocore/diagnostics'),'-I'+str(up/'vma/include'),'-I'+str(up/'vulkan-headers/include'),T/'boot.cpp',R/'renderer/switch_videocore/diagnostics/t196_buffer_diag.cpp',O/'session.o','-o',O/'boot'],'fixture-build')
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
# No other QEMU may be running: bank remains exclusive for this diagnostic.
p=subprocess.run(['pgrep','-af','qemu'],capture_output=True,text=True);assert p.returncode==1,p.stdout
root=Path(tempfile.mkdtemp(prefix='qemu-runs-',dir=O))
run(['qemu-aarch64-static','-cpu','max',O/'boot',root,build],'qemu')
fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
log=next(root.rglob('t8-buffer.log'));text=log.read_text();assert text.count('event=oom_retry')==2 and 'retry=0' in text and 'wait=2' in text and 'returned_to_driver=1048576' in text and ('build='+build) in text
(E/'qemu-buffer.log').write_text(text)
session=next(root.rglob('session.partial'));assert 'RUN_BEGIN' in session.read_text() and 'RUN_END' in session.read_text();(E/'qemu-session.partial').write_bytes(session.read_bytes())
(E/'validation.json').write_text(json.dumps(dict(status='PASS',build=build,changed_members=changed,library_sha256=sha(lib),qemu='AArch64 Linux short session + production growth/M2/M1 helpers and T196 record; injected scheduler, Vulkan allocation/statistics and wait outcomes; two M1 attempts each with at most two VMA calls; not Horizon or game boot'),indent=2))
print('PASS NRO26 library linkage, check_nro, ISA, short QEMU session/helper fixture')
