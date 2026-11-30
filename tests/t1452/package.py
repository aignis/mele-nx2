from pathlib import Path
import subprocess,hashlib,json,shutil,difflib
R=Path(__file__).resolve().parents[2];O=R/'out/t1452';P=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-runtime-fixed');B=P.parent/'124-terminal-runtime'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for folder in ('source','objects','tests','evidence'):(P/folder).mkdir(exist_ok=True,parents=True)
for n in ('lift_terminal_record.c','terminal_record.h','lift_terminal_runtime.h'):shutil.copy2(R/'runtime/switch/source'/n,P/'source'/n)
shutil.copy2(R/'runtime/switch/source/terminal_record.h',P/'terminal_record.h')
shutil.copy2(O/'lift_terminal_record.o',P/'objects/lift_terminal_record.o')
shutil.copytree(R/'tests/t1452',P/'tests/t1452',dirs_exist_ok=True);shutil.copytree(R/'tests/t1446/mock',P/'tests/t1446/mock',dirs_exist_ok=True)
shutil.copy2(B/'objects/lift_terminal_exit.o',P/'objects/lift_terminal_exit.o')
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(P/'liblift_terminal_runtime.a'),str(P/'objects/lift_terminal_record.o'),str(P/'objects/lift_terminal_exit.o')],check=True)
for n in ('result.json','regression.json','compile-command.json','native.log','lift_terminal_record.su','object-isa.json'):shutil.copy2(O/n,P/'evidence'/n)
for plat in ('host','qemu','sanitized','regression'):
 d=P/'evidence'/plat;d.mkdir(exist_ok=True)
 for p in (O/plat).glob('*.log'):shutil.copy2(p,d/p.name)
patch=[]
for n in ('lift_terminal_record.c','terminal_record.h'):
 patch+=list(difflib.unified_diff((B/'source'/n).read_text().splitlines(True),(P/'source'/n).read_text().splitlines(True),'a/runtime/switch/source/'+n,'b/runtime/switch/source/'+n))
(P/'delta.patch').write_text(''.join(patch))
(P/'INTEGRATE.txt').write_text('T1452 (capacidad del latido) sobre aaddfa0a y paquete 124-terminal-runtime.\nSustituir solo objects/lift_terminal_record.o; mantener los otros ocho objetos originales.\nAlternativa: sustituir liblift_terminal_runtime.a por la de este paquete; NO enlazar ademas los dos objetos extra record/exit. lift_terminal_exit.o es identico al original.\nContrato ampliado en terminal_record.h: GPU 1536, payload 3072, registro 4096 bytes. E3 debe usar esta cabecera compartida; formato original admite 877 bytes con maximos y origen de 64 caracteres.\nMantener todos los wrappers originales y --wrap=exit,--wrap=_exit,--wrap=svcBreak.\nNo habilita el 124 bloqueado ni sustituye la correccion del proveedor por E3. Nuevo enlace, revision e ISA requeridos.\n')
(P/'RECIPE.txt').write_text('Rama e1/t1452-heartbeat-capacity; aplicar commit sobre aaddfa0a.\nDesde la raiz del worktree Linux:\npython3 tests/t1452/verify.py\npython3 tests/t1452/regression.py\npython3 tests/t1452/native.py\npython3 tests/t1452/package.py\nCompiladores host GCC, QEMU Cortex-A72 y g++ cruzado local indicado en verify.py; SDK simulado solo para pruebas Linux.\nLa compilacion Switch reutiliza exactamente el comando de 124-terminal-runtime/evidence/compile-commands.json para record.o y agrega -fstack-usage.\nNo recompila el candidato ni la toolchain. Sin consola ni FTP.\n')
receipt=dict(task='T1452 (capacidad del latido)',delivery=str(P),commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch='e1/t1452-heartbeat-capacity',base_commit='aaddfa0ab3eeae6b964a4dc83f46be6913bb433a',replace_only='lift_terminal_record.o',old_object_sha256=sha(B/'objects/lift_terminal_record.o'),new_object_sha256=sha(P/'objects/lift_terminal_record.o'),unchanged_exit=sha(B/'objects/lift_terminal_exit.o')==sha(P/'objects/lift_terminal_exit.o'),capacities=dict(gpu=1536,payload=3072,record=4096,heartbeat_stack_unchanged=16384),verification=json.loads((O/'result.json').read_text()),regression=json.loads((O/'regression.json').read_text()),native_stack=dict(heartbeat=5744,record=4240,entry=32,known_sum=10016,note='Compiler static frames only; provider/libc stack and Horizon behavior not measured'),object_isa=json.loads((O/'object-isa.json').read_text()),changes='Diagnostic capacities and complete memory interpretation literal only; guest memory, quotas, GC, CPU, profiler and power unchanged',blocked_candidate_untouched=True,console=False,FTP=False,pending='E3 provider correction; relink, review and full ISA of corrected candidate')
receipt['files']={str(p.relative_to(P)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(P.rglob('*')) if p.is_file() and p.name not in ('receipt.json','SHA256SUMS')}
(P/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
(P/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(P))+'\n' for p in sorted(P.rglob('*')) if p.is_file() and p.name!='SHA256SUMS'))
print('Published',P)
