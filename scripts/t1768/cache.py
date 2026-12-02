from pathlib import Path
import subprocess,fcntl
import resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
P=Path;tmp=P('/tmp/me1-build/t1768');out=P('/mnt/v/masseffect/me1-sw2/out/night-20261201/hle-indexed-133');eff=P('/home/icasula/e1-t1472-runtime-diagnostic');h=P('/home/icasula/e2-t1173-hle-indexed')
fixture=(tmp/'fixture.c').read_text();fixture=fixture.replace('static _Thread_local unsigned provider_calls,callback_calls;',"void lift_terminal_hle_enter(){} void lift_terminal_hle_leave(){} void lift_terminal_values(){} void lift_vc_note_hle_result(){}\nstatic _Thread_local unsigned provider_calls,callback_calls;")
fixture=fixture.replace(' puts("PASS paired', ' memcpy(guest+0x2100,"hello",6);reenter=1;assert(call(0x1000,0x1100,0,0,0,0)==2);assert(nested==1);assert(call(0x11010,0x1000,0,0,0,0)==5);assert(call(0x1000,0x1100,0,0,0,0)==2);\n puts("PASS cache collision and callback reentry");\n puts("PASS paired')
(tmp/'cache-fixture.c').write_text(fixture)
incs=['-I'+str(p) for p in [P('/home/icasula/e2-t1476-compose125/runtime/switch/source'),out.parents[2]/'122-savedata-real/source',eff/'runtime/bare',eff/'runtime/switch/source',h/'runtime/bare',h/'runtime/switch/source',h/'out/codex-imports/final',h/'out/pd3-gen',h/'out/lift-gen']]
for mode in ['OFF','ON']:
 c=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DLIFT_VIDEOCORE','-DLIFT_HLE_INDEX133='+str(int(mode=='ON')),*incs,eff/'runtime/switch/source/lift_sync.c',h/'runtime/bare/libm_shims.c',tmp/'host-shim.c',out/'dispatch.c',tmp/'cache-fixture.c','-lm','-Wl,--gc-sections','-o',tmp/('cache-'+mode)]
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);(out/('cache-build-'+mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);p=subprocess.run(['qemu-aarch64-static',str(tmp/('cache-'+mode))],capture_output=True,text=True,timeout=60);(out/('cache-'+mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-1500:]
print('PASS cache collision, identity, reentry OFF/ON')
