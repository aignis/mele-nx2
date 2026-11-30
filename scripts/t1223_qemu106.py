from pathlib import Path
import subprocess,json,hashlib,shutil,sys
R=Path(__file__).resolve().parents[1];O=R/'out/t1223-compose106';D=R/'runtime/switch/build-106-lto-runtime-ME1';Q=O/'qemu';Q.mkdir(exist_ok=False);T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def run(args,name):
 z=subprocess.run(list(map(str,args)),capture_output=True,text=True);(Q/name).write_text(z.stdout+z.stderr);assert z.returncode==0,(name,z.stderr);return z
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# Force devkitA64 code generation from the very objects selected for the NRO.
c=[T+'gcc','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O2','-ffunction-sections','-flto','-Werror=lto-type-mismatch','-flinker-output=nolto-rel','-nostdlib','-r',D/'imports_gen.o',D/'lift_dispatch.o','-o',Q/'combined.o'];run(c,'codegen.log')
b=Path('/home/icasula/e2-t1234-import-slots');source=b/'tests/t1234/consumer_gate.c';shutil.copy2(source,Q/'consumer_gate.c');shutil.copy2(b/'out/t1234/qemu-normal/expected_rows.h',Q/'expected_rows.h');root=Path('/home/icasula/e2-t1223-lto/out/t1223-unified/snapshot/home/icasula/e2-t72-all-in-one')
cc=['aarch64-linux-gnu-gcc','-static','-O2','-ffunction-sections','-fdata-sections','-I'+str(root/'out/pd3-gen'),'-I'+str(root/'out/codex-imports/final'),'-I'+str(Q)]
run(cc+['-c',Q/'consumer_gate.c','-o',Q/'gate.o'],'compile.log');link=cc+['-Wl,--gc-sections',Q/'gate.o',Q/'combined.o','-o',Q/'gate'];run(link,'link.log');result=run(['qemu-aarch64-static','-cpu','max',Q/'gate'],'qemu.log');assert 'PASS real rows=3657 selected_type7=697' in result.stdout
(Q/'receipt.json').write_text(json.dumps(dict(status='PASS',codegen_command=list(map(str,c)),link_command=list(map(str,link)),selected_objects={n:sha(D/n) for n in ['imports_gen.o','lift_dispatch.o']},harness_sha256=sha(source),expected_rows_sha256=sha(Q/'expected_rows.h'),stdout=result.stdout,scope='Exact selected production LTO pair, forced codegen with same link options; real consumer, all 3657 rows and 697 patches. Linux harness excludes Horizon services, GPU and whole NRO execution.',approved_tests='T1234 (contrato comun de imports) tests reused unchanged'),indent=2)+'\n');print(result.stdout,flush=True)
