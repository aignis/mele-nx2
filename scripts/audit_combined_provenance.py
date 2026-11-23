"""Record compiler/assembler/conversion tools and actual make dependency identities."""
import argparse,hashlib,json,shlex,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();s=a.stage.resolve();h=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest();deps={}
for f in (s/'objects').glob('*.d'):
 text=f.read_text().replace('\\\n',' ');tokens=shlex.split(text.split(':',1)[1])
 for item in tokens:
  if item.endswith(':'):continue
  q=Path(item);q=q if q.is_absolute() else s/'objects'/q
  if q.is_file():deps[str(q.resolve())]=h(q)
tools={};cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';cxx=cc.replace('gcc','g++')
paths=[cc,cxx,shutil.which('make'),shutil.which('python3'),shutil.which('elf2nro'),shutil.which('nacptool'),shutil.which('sed')]
for exe,prog in [(cc,'as'),(cc,'cc1'),(cc,'collect2'),(cxx,'cc1plus')]:paths.append(subprocess.check_output([exe,'-print-prog-name='+prog],text=True).strip())
for path in paths:
 q=Path(path).resolve();tools[str(q)]={'sha256':h(q),'bytes':q.stat().st_size}
(s/'compile-provenance.json').write_text(json.dumps({'tools':tools,'actual_make_dependencies':deps,'scope':'rebuilt runtime objects dependencies and compiler/assembler/conversion tool identities; preserved renderer origin in object-origins and historical link manifest'},indent=2)+'\n');print('COMPILE_PROVENANCE_PASS',len(tools),len(deps))
