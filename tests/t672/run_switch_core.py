from pathlib import Path
import ctypes,hashlib,json,os,shlex,subprocess,sys
r=Path(__file__).resolve().parents[2];build=Path(sys.argv[1]);out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=False);real=Path(sys.argv[3])
env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',PATH='/opt/devkitpro/devkitA64/bin:'+env['PATH'])
make=json.loads((build/'command.json').read_text());make.insert(1,'-n');dry=subprocess.check_output(make,env=env,text=True);(out/'make.txt').write_text(dry)
cc=next(shlex.split(s) for s in dry.splitlines() if s.startswith('aarch64-none-elf-gcc ') and ' -c sw_libc_shims.c ' in s)
assert '-DLIFT_GFX=1' in cc and '-D__SWITCH__' in cc and '-DLIFT_NATIVE_2CORE' in cc
assert not any(x.startswith('-DME1_FIOS_TEST') or x.startswith('-DME1_RESOLUTION_FIOS_TEST') for x in cc)
generated=build/'build-runtime-lift-gfx/sw_libc_shims.c';source=out/'exported.c';source.write_text(generated.read_text()+r"""
/* Test exports only; same production definitions and compiler flags above. */
int64_t t672_size(const char*p){return fios_size_of(p);}
int t672_open(const char*p){return fios_open_path(p);}
uint64_t t672_read(int h,uint64_t p,uint64_t b,uint64_t n){return fios_hread(h,p,b,n);}
void t672_close(int h){fios_hclose(h);}
""")
cc[cc.index('-c')+1]=str(source);cc[cc.index('-o')+1]=str(out/'switch-core.o');cc[cc.index('-MF')+1]=str(out/'switch-core.d');(out/'switch-command.json').write_text(json.dumps(cc,indent=2))
subprocess.run(cc,cwd=generated.parent,env=env,check=True)
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-DLIFT_GFX=1','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',str(r/'tests/t672/switch_core.c'),str(r/'runtime/switch/source/lift_session.c'),str(out/'switch-core.o'),'-o',str(out/'test')]
(out/'link-command.json').write_text(json.dumps(cmd,indent=2));subprocess.run(cmd,check=True)
wrapper=out/'parser.c';wrapper.write_text('#include "'+str(r/'runtime/bare/lift_resolution_config.h')+'"\nint transform(const unsigned char*s,size_t n,unsigned char*d,size_t c,size_t*o){return resolution_rewrite(s,n,d,c,o,0);}')
subprocess.run(['cc','-shared','-fPIC',str(wrapper),'-o',str(out/'parser.so')],check=True)
lib=ctypes.CDLL(str(out/'parser.so'));lib.transform.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
data=real.read_bytes();assert hashlib.sha256(data).hexdigest()=='5c79bde2e405ba73381ad286b63f167f9ab8b75f5c38c2b5647c8c4282aa361a'
dst=ctypes.create_string_buffer(1048576);n=ctypes.c_size_t();assert lib.transform(data,len(data),dst,len(dst),ctypes.byref(n));expected=bytearray(dst.raw[:n.value]);expected[0x77440:0x77444]=b'0\0'+b'1\0';(out/'expected.bin').write_bytes(expected);(out/'bad.bin').write_bytes(data[:-1])
for name,src,reject in [('applied',real,0),('error',out/'bad.bin',1)]:
 subprocess.run(['qemu-aarch64-static','-cpu','max',str(out/'test'),str(src),str(out/'expected.bin'),str(out/name),str(reject)],check=True)
 log=next((out/name).rglob('t8-telemetry.log'));text=log.read_text()
 assert ('RESOLUTION ERROR' if reject else 'RESOLUTION CONFIG') in text
 if not reject:assert 'stage=guest_delivery' in text and 'stage=source_read' in text
(out/'result.json').write_text(json.dumps({'result':'PASS','scope':'Actual Switch-generated FIOS compiled with production NRO flags, only test exports appended; qemu Linux kernel and nro_sh_call adapter, not Horizon or final NRO','no_test_defines':True,'flags':cc,'real_archive_sha256':hashlib.sha256(data).hexdigest(),'switch_object_sha256':hashlib.sha256((out/'switch-core.o').read_bytes()).hexdigest()},indent=2))
print('PASS Switch-compiled FIOS core: CONFIG applied/ERROR + whole transformed guest stream; LIFT_GFX=1 diag=0 stdout discarded')
