"""Run in the isolated fork: rebuild only seven startup objects and probe main.
Preserve objects, hashes, original CMake flags and link command on V:.
"""
import hashlib,json,os,shlex,subprocess
from pathlib import Path
root=Path.cwd();out=Path('/mnt/v/masseffect/me1-sw2/out/t2905');build=Path('/home/icasula/e4-t2905-build')
os.environ['DEVKITPRO']='/opt/devkitpro'
def run(c,**kw):subprocess.run(list(map(str,c)),check=True,**kw)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
unwind=out/'unwind-dw2.o';assert sha(unwind)=='8b7b6f2d815037b77f57807b8773ccc2e025a2477e9d4c75fbb704665139026b'
run(['cmake','-S','tools/switch2/sdk','-B',build,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_TOOLCHAIN_FILE='+str(root/'tools/switch2/switch2-gcc.cmake'),'-DREXGLUE_SWITCH_NVK_SDK=/opt/devkitpro/portlibs/switch2','-DT2889_ARTIFACT_DIR=/mnt/v/masseffect/me1-sw2/out/t2889/sdk-libs','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'])
entries=json.loads((build/'compile_commands.json').read_text());selected=[x for x in entries if 'rexglue_switch_startup.dir' in x['command'] or 't2889-full.dir' in x['command']];assert len(selected)==8
objects=out/'objects';objects.mkdir(exist_ok=True);records=[];substitutions={}
for e in selected:
 c=shlex.split(e['command']);pos=c.index('-o');original=c[pos+1];target=objects/(Path(e['file']).name+'.o');c[pos+1]=str(target)
 src=Path(e['file']);blob=subprocess.check_output(['git','show','HEAD:'+src.relative_to(root).as_posix()]);assert src.read_bytes()==blob
 before=sha(src);c+=['-MMD','-MF',str(target)+'.d'];run(c,cwd=e['directory']);assert sha(src)==before
 substitutions[original]=str(target);records.append(dict(source=str(src),source_sha256=before,blob_sha256=hashlib.sha256(blob).hexdigest(),object=str(target),sha256=sha(target),command=c))
lines=subprocess.check_output(['ninja','-C',str(build),'-t','commands','t2889-full'],text=True).splitlines();tokens=shlex.split(lines[-1]);start=next(i for i,x in enumerate(tokens) if x.endswith('/aarch64-none-elf-g++'));end=tokens.index('&&',start) if '&&' in tokens[start:] else len(tokens);cmd=tokens[start:end]
cmd=[substitutions.get(t,t) for t in cmd];assert all(r['object'] in cmd for r in records)
cmd.insert(1,str(unwind));cmd[cmd.index('-o')+1]=str(out/'t2905-relinked.elf')
cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2889/sdk-libs/../t2889-full.map',str(out/'t2905-relinked.map')) for x in cmd]
run(cmd,cwd=build)
text=(out/'t2905-relinked.map').read_text();assert str(unwind) in text and 'libgcc.a(unwind-dw2.o)' not in text
(out/'relink-receipt.json').write_text(json.dumps(dict(objects=records,link_command=cmd,unwind_sha256=sha(unwind),elf_sha256=sha(out/'t2905-relinked.elf'),map_sha256=sha(out/'t2905-relinked.map')),indent=2)+'\n')
print('PASS eight objects and selected explicit unwinder; persistent intermediates')
