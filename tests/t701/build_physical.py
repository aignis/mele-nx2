from pathlib import Path
import subprocess,os,json,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t701/physical';o.mkdir(parents=True,exist_ok=True)
def run(cmd,name):
 p=subprocess.run(cmd,cwd=r,capture_output=True,text=True);(o/(name+'.log')).write_text(p.stdout+p.stderr);p.check_returncode();print(name,'PASS',flush=True)
for cc,name in [('gcc','host'),('aarch64-linux-gnu-gcc','aarch64')]:
 cmd=[cc,'-static','-O2','-std=c11','-Wall','-Wextra','-Werror','-I'+str(r/'runtime/switch/source'),str(r/'tests/t701/observer.c'),'-o',str(o/name)]
 run(cmd,name+'-build');run(([str(o/name)] if name=='host' else ['qemu-aarch64-static','-cpu','max',str(o/name)]),name)
run(['aarch64-linux-gnu-gcc','-static',str(r/'tests/t701/preserve.c'),str(r/'tests/t701/preserve.S'),str(r/'runtime/switch/source/lift_fixed720_probe.S'),'-o',str(o/'preserve')],'preserve-build')
run(['qemu-aarch64-static','-cpu','max',str(o/'preserve')],'preserve')
env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',PATH='/opt/devkitpro/devkitA64/bin:'+env['PATH'])
b=o/'build-runtime-lift-gfx';b.mkdir(exist_ok=True)
cmd=['make','-B','-C',str(b),'-f',str(r/'runtime/switch/Makefile.runtime-lift-gfx'),'TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'VPATH='+str(r/'runtime/switch/source'),'DEPSDIR='+str(b),'GFX_BACKEND=videocore','IO_HLE=1','ME1_NATIVE_2CORE=1','DEFINES=-MD','lift_session.o','lift_fixed720_probe.o']
p=subprocess.run(cmd,env=env,capture_output=True,text=True);(o/'switch.log').write_text(p.stdout+p.stderr);p.check_returncode()
assert 'lift_fixed720_decode.h' in (b/'lift_session.d').read_text()
(o/'switch-receipt.json').write_text(json.dumps({'command':cmd,'objects':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in b.glob('*.o')},'scope':'Uniform Switch runtime dependents; no NRO, no physical validation'},indent=2))
print('Switch dependents PASS')

# Optional existing guest corpus (E2 may pass its executed corpus here).
import sys
if len(sys.argv)>1:
 c=o/'corpus'
 if not c.exists():run([sys.executable,str(r/'tests/t701/probe_corpus.py'),sys.argv[1],str(c)],'corpus-prepare')
 results=[]
 for f in c.glob('*.s'):
  cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-MD','-MF',str(f.with_suffix('.d')),'-c',str(f),'-o',str(f.with_suffix('.o'))]
  run(cmd,f.stem+'-switch');results.append({'source':f.name,'command':cmd,'sha256':hashlib.sha256(f.with_suffix('.o').read_bytes()).hexdigest()})
 (o/'corpus-switch.json').write_text(json.dumps(results,indent=2))
