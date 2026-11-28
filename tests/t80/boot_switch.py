"""Build the single Switch object isolator; never links an ELF/NRO or uploads."""
from pathlib import Path
import argparse,json,subprocess,shlex,hashlib,os,sys
r=Path(__file__).resolve().parents[2];base=Path('/home/icasula/e1-t80-cpu-conjunto');sealed=base/'out/t80/final'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
env={**os.environ,'DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64'};env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
cmd=json.loads((sealed/'runtime-command.json').read_text());i=cmd.index('sw_trampoline.o');dry=subprocess.check_output(cmd[:i]+['-n','bare_dispatch_guest.o'],text=True,env=env)
commands=[shlex.split(x) for x in dry.splitlines() if x.startswith('aarch64-none-elf-gcc ')];assert len(commands)==1
cmd=commands[0];source=(r/'runtime/bare/dispatch_guest.S').read_text();needle='    stp x3,x17,[sp,#16]';patch=needle+'\n#ifdef LIFT_INDIRECT_FORCE_SLOW\n    b .Lcache_miss\\@\n#endif'
assert source.replace(patch,needle)==(base/'runtime/bare/dispatch_guest.S').read_text()
source=source.replace('    bl   me1_diag_block','    bl   lift_diag_block\n    ldr  x0, [sp, #16]');src=a.out/'bare_dispatch_guest.S';src.write_text(source)
sys.path.insert(0,str(r/'tests/t80'));from elf import sections
original=sealed/'runtime/build-runtime-lift-gfx/bare_dispatch_guest.o'
inputs=json.loads((sealed/'runtime-inputs.json').read_text());commands=[];objects={}
for mode in ['control','slow']:
 obj=a.out/(mode+'.o');c=cmd.copy();c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(obj)
 if mode=='slow':c.insert(1,'-DLIFT_INDIRECT_FORCE_SLOW')
 x=subprocess.run(c,env=env,cwd=a.out,capture_output=True,text=True);(a.out/(mode+'.log')).write_text(x.stdout+x.stderr);assert x.returncode==0
 commands.append(c);objects[mode]={'path':str(obj),'sha256':sha(obj)}
 if mode=='control':
  for name in ['.text','.me1.cpuabi']:assert sections(obj)[name]==sections(original)[name],name
 assert sections(obj)['.me1.cpuabi']==sections(original)['.me1.cpuabi']
assert len(sections(a.out/'slow.o')['.text'])==len(sections(original)['.text'])+8
report=dict(base_commit='80cbd3c7',cpu_commit='bdb1b2b6',replace_only='bare_dispatch_guest.o',objects=objects,commands=commands,original_sha256=sha(original),default_text_abi_identical=True,all_other_inputs='retain exact80 runtime/corpus/renderer; no rebuild required',interpretation='boot implies fast path participation; black means bypass insufficient, no broader exoneration',nro=False,ftp=False,physical=False)
(a.out/'delivery.json').write_text(json.dumps(report,indent=2));print('SWITCH_ISOLATOR_PASS',sha(a.out/'slow.o'))
