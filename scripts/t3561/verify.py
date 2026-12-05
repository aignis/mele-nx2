from pathlib import Path
import subprocess,json,hashlib,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3561';D='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def symbols(p):
 s=subprocess.check_output([D+'nm','-g','--defined-only',str(p)],text=True);return sorted(' '.join(l.split()[1:]) for l in s.splitlines())
assert symbols(R/'out/t3452/consumers/lift_overlay.o')==symbols(O/'lift_overlay.o')
d=subprocess.check_output([D+'objdump','-d','--disassemble=__syscall_clock_gettime',str(R/'out/t3457/switch.elf')],text=True);(O/'cp-clock-disassembly.txt').write_text(d);assert 'cmp\tx0, #0x4' in d and 'ccmp\tx0, #0x1' in d and 'add\tx2, x0, x2' in d
j=json.loads((O/'handoff.json').read_text());j.update(selected_cp_nro_sha256=sha(R/'out/t3457/T3457-JOINT-ME1.nro'),selected_overlay_sha256=sha(R/'out/t3452/consumers/lift_overlay.o'),abi_global_symbols_equal=True,cp_clock_disassembly_sha256=sha(O/'cp-clock-disassembly.txt'),performance_object_reusable=False,reason='CP source and headers differ; preserve capture-specific code. Same epoch-based clock provider confirmed in selected CP ELF.',free_bytes={p:__import__('shutil').disk_usage(p).free for p in ['/mnt/c','/mnt/v']});assert j['selected_cp_nro_sha256'].startswith('24da1132');(O/'handoff.json').write_text(json.dumps(j,indent=2));print(json.dumps(j,indent=2))

