#!/usr/bin/env python3
import pathlib, subprocess, sys
from nro_fixture import loader_source
root=pathlib.Path(__file__).resolve().parents[2]; out=pathlib.Path(sys.argv[1]).resolve(); out.mkdir(parents=True,exist_ok=True)
src=root/'runtime/switch/source'; exe=out/'audio_session'
subprocess.run(['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-O2','-Wall','-Wextra','-Werror','-DME1_AUDIO','-I'+str(src),str(root/'tests/e2_session/audio_driver.c'),*[str(src/x) for x in ('lift_session.c','lift_audio_session.c','lift_audio_diag.c','lift_audio_core.c')],'-o',str(exe)],check=True)
identity='build=0123456789abcdef0123456789abcdef run=00000000000000010000000000000002'
for mode in ('normal','incomplete','limit'):
 partial=out/(mode+'.partial'); log=out/(mode+'.log'); partial.unlink(missing_ok=True); log.unlink(missing_ok=True)
 subprocess.run([str(exe),str(partial),str(log),mode],check=True)
 lines=log.read_text().splitlines(); stats=[x for x in lines if 'LIFT_AUDIO_STATS' in x]; ports=[x for x in lines if 'LIFT_AUDIO_PORT' in x]
 assert all(identity in line for line in lines),mode
 assert len(stats)==len(ports) and all('out=7' in x for x in ports)
 assert 'ms=0 ' in stats[0] and 'ms=5000 ' in stats[1]
 if mode=='normal': assert len(stats)==3 and 'ms=5000 ' in stats[-1] and lines[-1].startswith('RUN_END')
 if mode=='incomplete': assert len(stats)==2 and not any(x.startswith('RUN_END') for x in lines)
 if mode=='limit': assert log.stat().st_size <= 1024*1024+256 and 'ms=19995000 ' in stats[-1] and lines[-1].startswith('RUN_END')
 print('AUDIO_SESSION_'+mode.upper()+'_PASS bytes='+str(log.stat().st_size)+' batches='+str(len(stats)))

# Exercise the real sampler and SD entry point with diagnostics OFF and audio linked.
header=out/'lift_build_identity.h';header.write_text('#define LIFT_BUILD_ID "0123456789abcdef0123456789abcdef"\n')
exe=out/'io_audio_session'; testdir=root/'tests/e2_session'
subprocess.run(['cc','-std=gnu11','-O1','-Wall','-Wextra','-Werror','-pthread','-ffunction-sections','-fdata-sections','-D__SWITCH__','-D_start=fixture_nro_start','-DLIFT_GFX=1','-DLIFT_VIDEOCORE','-DME1_AUDIO','-DLIFT_NOLOG','-DLIFT_NAME=test-session','-I'+str(testdir/'include'),'-I'+str(src),'-I'+str(out),str(loader_source(out,'0123456789abcdef0123456789abcdef')),str(testdir/'io_audio_driver.c'),*[str(src/x) for x in ('lift_nro_io.c','lift_session.c','lift_audio_session.c','lift_audio_diag.c','lift_audio_core.c')],'-Wl,--gc-sections','-o',str(exe)],check=True)
sd=out/'sdmc:'; (sd/'me1').mkdir(parents=True,exist_ok=True); log=sd/'me1/t8-telemetry.log';log.unlink(missing_ok=True)
subprocess.run([str(exe)],cwd=out,check=True,timeout=5)
log=sd/'me1/runs/0123456789abcdef0123456789abcdef/00000000000000010000000000000002/t8-telemetry.log'
lines=log.read_text().splitlines(); stats=[x for x in lines if 'LIFT_AUDIO_STATS' in x]; ports=[x for x in lines if 'LIFT_AUDIO_PORT' in x]
assert len(stats)==2 and len(ports)==2 and all(identity in line for line in lines) and all('out=7' in x for x in ports)
assert lines[0].startswith('RUN_BEGIN') and lines[-1].startswith('RUN_END') and not (sd/'test-session.log').exists()
print('REAL_IO_AUDIO_ON_DIAG_OFF_NOLOG_SAMPLER_FINAL_PASS')
