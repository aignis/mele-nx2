import hashlib,json,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t1086';SDK=Path('/opt/devkitpro/devkitA64/bin')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
# Standalone generated dispatcher: no runtime, memory, HLE or observer source touched.
cmd=[str(SDK/'aarch64-none-elf-gcc'),'-O2','-g','-fPIE','-march=armv8-a+crc+crypto','-mtune=cortex-a57','-ffunction-sections','-fdata-sections','-c',str(O/'dispatch_gen.c'),'-o',str(O/'dispatch_gen-switch.o')]
subprocess.run(cmd,check=True)
ar=[str(SDK/'aarch64-none-elf-ar'),'rcs',str(O/'librecomp-dispatch-hash.a'),str(O/'dispatch_gen-switch.o')];subprocess.run(ar,check=True)
info=subprocess.check_output([str(SDK/'aarch64-none-elf-readelf'),'-h',str(O/'dispatch_gen-switch.o')],text=True)
undefined=subprocess.check_output([str(SDK/'aarch64-none-elf-nm'),'-u',str(O/'dispatch_gen-switch.o')],text=True)
assert 'AArch64' in info
recipe=dict(task='T1086 (despacho hash)',source_sha256=sha(O/'dispatch_gen.c'),object_sha256=sha(O/'dispatch_gen-switch.o'),archive_sha256=sha(O/'librecomp-dispatch-hash.a'),compile=cmd,archive=ar,header=info,undefined=undefined,
 integration='Generate from the exact target dispatch_gen.c: first apply its existing counter adapter, then python3 tools/dispatch_hash.py < dispatch_gen_patched.c > dispatch_gen_hash.c. Replace only dispatch_gen.o in the target link; never link both objects. Recompile with the destination production flags (the recorded standalone object is a portability check, not a composed NRO). Original dispatch_guest.S and all counters remain unchanged.',
 selection='Compile-time binary or hash; no runtime selector overhead. Freeze before guest and record the source/object hash independently of diagnostic configuration. This archive is experimental, not promoted without native selection and E2 physical validation.')
(O/'switch-recipe.json').write_text(json.dumps(recipe,indent=2));print('SWITCH_OBJECT_PASS',recipe['object_sha256'])
