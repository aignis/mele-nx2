#!/usr/bin/env python3
"""Validate final NRO identity, VideoCore ABI and linked session routing."""
from pathlib import Path
import subprocess, struct, re
root = Path(__file__).resolve().parents[2]
nro = root/'dist/49-phase3-ME1.nro'
elf = root/'runtime/switch/build-49-phase3-ME1/49-phase3-ME1-nx2.elf'
lib = Path('/home/icasula/e3-t529-nro49-build/libshadps4_videocore_sw2.a')
build_id = nro.read_bytes()[0x40:0x50].hex()
subprocess.run(['python3', str(root/'scripts/check_nro.py'), str(lib), str(elf), str(nro), '--expected-build-id', build_id], check=True)
subprocess.run(['python3', str(root/'scripts/t149_check_run_logs.py'), '--elf', str(elf)], check=True)
tool = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
nm = subprocess.check_output([tool+'nm', '--defined-only', str(elf)], text=True)
(root/'out/t530-nm.log').write_text(nm)
assert re.search(r'^0+ [Tt] _start$', nm, re.M), '_start must be NRO base'
for sym in ['lift_session_reserve', 'lift_audio_import_record']:
    assert re.search(r' [Tt] '+sym+r'$', nm, re.M), sym
start = subprocess.check_output([tool+'objdump', '-d', '--disassemble=_start', str(elf)], text=True)
(root/'out/t530-start.log').write_text(start)
io = root/'runtime/switch/build-49-phase3-ME1/lift_nro_io.o'
dis = subprocess.check_output([tool+'objdump', '-dr', str(io)], text=True)
(root/'out/t530-nro-io.log').write_text(dis)
assert 'R_AARCH64_ADR_PREL_PG_HI21\t_start' in dis
assert 'R_AARCH64_ADD_ABS_LO12_NC\t_start' in dis
assert '__start__' not in dis
print('NM_START_AND_PC_RELATIVE_BUILD_ID_PASS build_id='+build_id)

# T530: fail if the externally built archive omits the T521 implementation.
demangled = subprocess.check_output([tool+'nm', '-C', '--defined-only', str(elf)], text=True)
(root/'out/t530-nm-demangled.log').write_text(demangled)
assert 'cache_writer' in demangled
assert re.search(r' [Tt] lift_vkpc_format$', demangled, re.M)
assert any('T8::Cache::Write(' in line and 'bool (*)(void*)' in line for line in demangled.splitlines())
assert b'vkpc_saves=%' in elf.read_bytes()
assert b'vkpc_save_ms=%' in elf.read_bytes()
assert b'vkpc_bytes=%' in elf.read_bytes()
# Host integration test checks SAMPLER fields, not only embedded strings.
subprocess.run(['bash', 'scripts/test_profile_session.sh'], cwd=root, check=True)
print('T530_VKPC_LINK_AND_SAMPLER_PASS')
