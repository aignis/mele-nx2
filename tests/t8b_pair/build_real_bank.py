from pathlib import Path
import subprocess,json,shutil,hashlib,os
project=Path(__file__).resolve().parents[2];root=Path.home()/'e3-t8b-pair-20261123';e2=root/'e2';base=Path.home()/'e3-t8-videocore-20261123';libroot=Path.home()/'e3-t8b-library-20261123';out=root/'real-bank';out.mkdir(exist_ok=True)
c=json.loads((base/'toolchain-flags.json').read_text());prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';results=[];env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64')
def run(command,label):
 r=subprocess.run([str(x) for x in command],env=env,capture_output=True,text=True);(out/(label+'.log')).write_text(r.stdout+r.stderr);results.append(dict(command=[str(x) for x in command],exit=r.returncode));(out/'results.json').write_text(json.dumps(results,indent=2));print(label,r.returncode,flush=True)
 if r.returncode:print(r.stdout+r.stderr);raise SystemExit(r.returncode)
 return r.stdout
flags=[f for f in c['flags'] if not f.startswith('-std=')]+['-D__SWITCH2__','-DLIFT_VIDEOCORE','-I'+str(e2/'runtime/switch/source')]
for name in ['lift_videocore_bridge','lift_render_job']:run([prefix+'gcc',*flags,'-c',e2/'runtime/switch/source'/(name+'.c'),'-o',out/(name+'.o')],name)
for source in [project/'tests/t8b_pair/real_bank.cpp',project/'renderer/switch_videocore/abi/link_bank.cpp',project/'renderer/switch_videocore/abi/lift_videocore_abi.h']:shutil.copy2(source,out/source.name)
run([c['cc'],*flags,'-std=gnu++23','-I'+str(out),'-c',out/'real_bank.cpp','-o',out/'real_bank.o'],'bank-compile')
archive=libroot/'libshadps4_videocore_sw2.a';elf=out/'bridge-real-backend.elf'
run([c['cc'],'-specs=/opt/devkitpro/libounce/switch.specs','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-Wl,-Map,'+str(out/'bridge-real-backend.map'),'-o',elf,out/'real_bank.o',out/'lift_videocore_bridge.o',out/'lift_render_job.o','-Wl,--whole-archive',archive,'-Wl,--no-whole-archive','-L/opt/devkitpro/portlibs/switch2/lib','-L/opt/devkitpro/libounce/lib','-lkaihen','-lvulkan','-lnx','-lm'],'link')
assert not run([prefix+'nm','-u',elf],'undefined').strip()
symbols=run([prefix+'nm','--defined-only',elf],'defined')
required=json.loads((libroot/'summary.json').read_text())['six_abi_defined']
for symbol in required:assert any(line.endswith(' T '+symbol) for line in symbols.splitlines()),symbol
summary=dict(e2='70ce88ae33ce38541333a3ecad8fb90a3f25184b',e3_base='0f6fa8a878763d358c307ca2c648b853b20cc66d',e3_followup='zero-frame ABI and guest metadata alignment compatibility',six_real_symbols=required,undefined=[],archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),executed=False,scope='real E2+real ARM64 library linkage; no Vulkan execution')
(out/'summary.json').write_text(json.dumps(summary,indent=2));print(summary)
