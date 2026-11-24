#!/usr/bin/env python3
import hashlib,json,re,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
def run(*args,**kw):return subprocess.run(args,check=True,**kw)
header=out/'lift_build_identity.h'; generator=root/'scripts/lift_session_build.py'
run(sys.executable,str(generator),'prepare','--header',str(header));text=header.read_text();build=re.fullmatch(r'#define LIFT_BUILD_ID "([0-9a-f]{32})"\n',text).group(1)
source=root/'runtime/switch/source';driver=root/'tests/e2_session/driver.c';exe=out/'driver'
run('cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(source),str(driver),str(source/'lift_session.c'),'-o',str(exe))
partial=out/'runtime-lift.partial';partial.write_text('PREEXISTING\n'); upstream=out/'upstream.log';upstream.write_text('UPSTREAM_PREEXISTING\n')
run(str(exe),str(partial),build,'1','2','normal',cwd=out)
run(str(exe),str(partial),build,'3','4','incomplete',cwd=out)
lines=partial.read_text().splitlines();expected=['PREEXISTING',f'RUN_BEGIN build={build} run={1:016x}{2:016x}',f'RUN_END build={build} run={1:016x}{2:016x}',f'RUN_BEGIN build={build} run={3:016x}{4:016x}'];assert lines==expected,lines; assert upstream.read_text().splitlines()==['UPSTREAM_PREEXISTING',*expected[1:]]
run(str(exe),str(partial),build,'5','6','diagnostic',cwd=out)
diag=(out/'diagnostic.log').read_text().splitlines();assert diag==[f'RUN_BEGIN build={build} run={5:016x}{6:016x}',f'RUN_END build={build} run={5:016x}{6:016x}'];assert partial.read_text().splitlines()[-2:]==diag; assert upstream.read_text().splitlines()[-2:]==diag
nro=out/'fixture.nro';elf=out/'fixture.elf';nro.write_bytes(b'fixture NRO, not a Switch binary; build='+build.encode());elf.write_bytes(b'fixture ELF, not a Switch binary; build='+build.encode()); (out/'fixture.identity.h').write_text(text); manifest=out/'fixture.build.json'
run(sys.executable,str(generator),'manifest','--header',str(header),'--nro',str(nro),'--elf',str(elf),'--output',str(manifest));m=json.loads(manifest.read_text());assert m['build_id']==build and m['nro']['sha256']==hashlib.sha256(nro.read_bytes()).hexdigest() and m['elf']['sha256']==hashlib.sha256(elf.read_bytes()).hexdigest()
first=build;run(sys.executable,str(generator),'prepare','--header',str(header));assert header.read_text()!=text
# Compile the real lift_nro_io.c with Switch API stubs; exercise its diagnostic-off entry point.
build2=re.fullmatch(r'#define LIFT_BUILD_ID "([0-9a-f]{32})"\n',header.read_text()).group(1)
io_exe=out/'io-driver'
run('cc','-std=gnu11','-O1','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections','-D__SWITCH__','-DLIFT_GFX=1','-DLIFT_VIDEOCORE','-DLIFT_NAME=test-session','-I'+str(root/'tests/e2_session/include'),'-I'+str(source),'-I'+str(out),str(root/'tests/e2_session/io_driver.c'),str(source/'lift_nro_io.c'),str(source/'lift_session.c'),'-Wl,--gc-sections','-o',str(io_exe))
sd=out/'sdmc:'; (sd/'me1').mkdir(parents=True,exist_ok=True)
io_partial=sd/'test-session.partial';io_telemetry=sd/'me1/t8-telemetry.log';io_partial.write_text('PARTIAL_OLD\n');io_telemetry.write_text('TELEMETRY_OLD\n')
run(str(io_exe),'11','12','normal',cwd=out);run(str(io_exe),'13','14','incomplete',cwd=out)
expected_marks=[f'RUN_BEGIN build={build2} run={0x11:016x}{0x12:016x}',f'RUN_END build={build2} run={0x11:016x}{0x12:016x}',f'RUN_BEGIN build={build2} run={0x13:016x}{0x14:016x}']
assert io_partial.read_text().splitlines()==['PARTIAL_OLD',*expected_marks]
telemetry=io_telemetry.read_text().splitlines()
assert telemetry[0]=='TELEMETRY_OLD' and telemetry[1]==expected_marks[0]
assert telemetry[3]==expected_marks[1] and telemetry[4]==expected_marks[2] and len(telemetry)==5,telemetry
assert telemetry[2].startswith(f'build={build2} run={0x11:016x}{0x12:016x} tick=') and ' SAMPLER seq=1 ' in telemetry[2]
assert not (sd/'test-session.log').exists()
print('REAL_IO_DIAG_OFF_TWO_RUNS_NORMAL_AND_INCOMPLETE_PASS')
print('SESSION_DIAG_OFF_TWO_RUNS_NORMAL_AND_INCOMPLETE_PASS')
print('SESSION_DIAG_ON_SHARED_ID_PASS')
print('SESSION_BUILD_ARTIFACT_MANIFEST_PASS')
