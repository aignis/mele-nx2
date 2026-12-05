"""Bind exact T3490 objects and exercise real OFF timer/exit with split clocks."""
from pathlib import Path
import subprocess,hashlib,json,re
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3554';B=Path('/tmp/me1-build/t3554');S=B/'source';S.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text())
git=lambda ref,p:subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',ref+':'+p])
selection=load(R/'out/t3490/link-selection.json');nro=R/'out/t3490/T3490-BLACKBOX-AUTO-ME1.nro';assert sha(nro)=='af2f789623005a4951752c05cb66d82a583bc5f001ee8337f4413cff2e65caee'
rows=[];sources={}
for member in ['lift_off_bench.o','lift_autobench.o','lift_capture_exit.o','lift_overlay.o','runtime_lift.o']:
 row=next(x for x in selection['objects'] if x['member']==member);assert sha(Path(row['path']))==row['sha256'];assert sha(Path(row['receipt']))==row['receipt_sha256'];rec=load(Path(row['receipt']));rows.append(row)
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='git' or x.get('repo')!=str(R):continue
  blob=git(x['commit'],x['git_path']);assert hashlib.sha256(blob).hexdigest()==x['git_blob_sha256']==x['sha256_before']==x['sha256_after'];p=S/x['git_path'];p.parent.mkdir(parents=True,exist_ok=True)
  if not p.exists():p.write_bytes(blob)
  if x in rec['sources']:sources[member]=(x,blob)
old=sources['lift_overlay.o'][1].decode('utf-8-sig');before=re.search(r'static uint64_t runtime_now\(void\) \{[^\n]+\}',old)[0]
new=(W/'runtime/switch/source/lift_overlay.c').read_text();start=new.index('static uint64_t runtime_now(void)');after=new[start:new.index('\n}',start)+2]
assert old.count(before)==1
(O/'selected_overlay.c').write_text(old.replace(before,after))
(S/'clock_before.inc').write_text(before.replace('runtime_now','runtime_before'))
(S/'clock_after.inc').write_text(after.replace('runtime_now','runtime_after'))
(S/'fixture.c').write_bytes((W/'scripts/t3554/fixture.c').read_bytes())
cmd=['/usr/lib/llvm-19/bin/clang','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-static','-O2','-ffunction-sections','-fdata-sections','-I'+str(S),'-I'+str(S/'runtime/switch/source'),str(S/'fixture.c')]+[str(S/sources[m][0]['git_path']) for m in ['lift_off_bench.o','lift_autobench.o','lift_capture_exit.o']]+['-Wl,--gc-sections','-o',str(O/'clock-test.elf')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(O/'clock-test.elf')],capture_output=True,text=True,timeout=30);(O/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
elf=R/'out/t3490/switch-nx2.elf';d=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--start-address=0x6cd6200','--stop-address=0x6cd62b4',str(elf)],text=True);(O/'selected-clock-disassembly.txt').write_text(d)
assert 'cmp\tx0, #0x4' in d and 'ccmp\tx0, #0x1' in d and 'add\tx2, x0, x2' in d
r=dict(task='T3554',status='PASS_REPRODUCED_SPLIT_CLOCK_AND_MINIMAL_FIX',nro_sha256=sha(nro),selection_sha256=sha(R/'out/t3490/link-selection.json'),exact_objects=rows,clock_provider='libounce.a(newlib.o) __syscall_clock_gettime at 0x6cd6200: IDs 1/4 share counter delta plus epoch base; libsysbase clock_gettime calls it',source_patch='runtime/switch/source/lift_overlay.c runtime_now: native arm ticks on Switch',selected_source_for_E2=dict(path=str(O/'selected_overlay.c'),sha256=sha(O/'selected_overlay.c'),scope='Exact selected T3264 overlay with only runtime_now replaced; no other integration overlay changes'),compiled_sources={str(p.relative_to(S)):sha(p) for p in S.rglob('*') if p.is_file()},command=cmd,binary_sha256=sha(O/'clock-test.elf'),qemu=p.stdout,clock_disassembly_sha256=sha(O/'selected-clock-disassembly.txt'),closure='Selected OFF producer closes at mark+100000ms, actual selected exit finalizes once and exits after matching HUD revision acknowledgement plus 2000ms',limits=['Injected clock epochs and native ticks; not physical clock sampling or Switch validation.','Huge HUD number reproduced exactly; it does not prove that native OFF polling or automatic exit failed physically.','Closure reproduction uses successful file writes, diag OFF and renderer acknowledgement fixture.','SCENE rejection/CP OFF and crash diagnosis remain separate; no CP guard changed.','No NRO recomposed and no physical test requested.','Single overlay source fix still requires production object compile, review/ISA and E2 recomposition before console delivery.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2));print(p.stdout,flush=True)
