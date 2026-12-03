"""Isolated dispatch/linker compatibility harness; other game calls are explicit stubs."""
from pathlib import Path
import subprocess,json,hashlib,sys,struct,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2431-dispatch';T=Path('/tmp/me1-build/t2431');B='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
O.mkdir(exist_ok=True);T.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(a):return subprocess.check_output(a,text=True,stderr=subprocess.STDOUT)
obj=R/'out/t2354-f41/dispatch/switch-dispatch_gen.o';expected='63c8e9f53fc45aabd8a6ffaefb19fe98c5f209c140258319a86f3b501f517290';assert sha(obj)==expected
sys.path.insert(0,str(W/'scripts/t2422'));from elf import inspect
coverage=inspect(obj);assert not coverage['raw_forbidden_hits'];assert coverage['relocation_types']['549']==1
assert coverage['relocation_types']['551']==1
rel=run([B+'readelf','-rW',str(obj)]);(O/'dispatch-relocations.txt').write_text('\n'.join(l for l in rel.splitlines() if 'TLSLE' in l)+'\n')
syms=run([B+'nm','-u',str(obj)]);undefined=[l.split()[-1] for l in syms.splitlines()];assert '__aarch64_read_tp' in undefined
stubs=[s for s in undefined if s!='__aarch64_read_tp']
# No corpus generation: all unrelated game targets alias one ret for a link-only probe.
s='.text\n.global harness_stub\nharness_stub:\nret\n'+''.join('.global '+n+'\n.set '+n+',harness_stub\n' for n in stubs)
(T/'stubs.s').write_text(s);subprocess.run([B+'as',str(T/'stubs.s'),'-o',str(T/'stubs.o')],check=True)
lib=Path('/opt/devkitpro/libnx/lib/libnx.a');(T/'readtp.o').write_bytes(subprocess.check_output([B+'ar','p',str(lib),'readtp.o']))
script=Path('/opt/devkitpro/libnx/switch.ld');cmd=[B+'ld','-T',str(script),'-e','recomp_lookup_guest','--emit-relocs','-Map='+str(O/'harness.map'),str(obj),str(T/'readtp.o'),str(T/'stubs.o'),'-o',str(O/'harness.elf')]
driver_ld=Path(run([B+'g++','-print-prog-name=ld']).strip()).resolve();assert sha(driver_ld)==sha(B+'ld')
log=run(cmd);(O/'link.log').write_text(log)
(O/'readtp.dis').write_text(run([B+'objdump','-dr',str(T/'readtp.o')]))
(O/'resolved.dis').write_text(run([B+'objdump','-d','--disassemble=recomp_lookup_guest',str(O/'harness.elf')]))
(O/'tls.txt').write_text(run([B+'readelf','-lW',str(O/'harness.elf')])+run([B+'readelf','-sW',str(O/'harness.elf')]))
recipe=dict(task='T2431',status='LINK_ONLY_HARNESS_NOT_GAME_APPROVAL',dispatch_sha256=sha(obj),coverage=coverage,classification={'549':'R_AARCH64_TLSLE_ADD_TPREL_HI12','551':'R_AARCH64_TLSLE_ADD_TPREL_LO12_NC'},command=cmd,linker_sha256=sha(B+'ld'),driver_linker=dict(path=str(driver_ld),sha256=sha(driver_ld)),linker_version=run([B+'ld','--version']).splitlines()[0],script_sha256=sha(script),libnx_sha256=sha(lib),readtp_sha256=sha(T/'readtp.o'),stub_count=len(stubs),stub_source_sha256=sha(T/'stubs.s'),elf_sha256=sha(O/'harness.elf'),limits=['All unrelated unresolved game symbols are explicit ret aliases; no game execution or equivalence claim','Exact original dispatch and libnx readtp member, real Switch linker script; no corpus regenerated','Final full ELF must independently satisfy check.py; final ISA/NRO/provenance gates remain separate'])
(O/'recipe.json').write_text(json.dumps(recipe,indent=2)+'\n');print('PASS isolated linker harness; explicit stubs:',len(stubs))
