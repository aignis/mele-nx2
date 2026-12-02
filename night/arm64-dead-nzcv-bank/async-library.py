from pathlib import Path
import subprocess,json,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/arm64-dead-nzcv-bank';E=O/'async-evidence';I=O.parent/'I02-quota-native';v=json.loads((I/'verification.json').read_text());elf=R/v['artifacts']['elf_final']['path']
p=subprocess.check_output(['llvm-nm-19',str(elf)]).decode();matches=[l for l in p.splitlines() if re.search(r'exception|pf_|ThreadContext|sigaction|\bsignal$',l,re.I)];(E/'exception-profiler-symbols.txt').write_text('\n'.join(matches));print('\n'.join(matches[:85]))
for base in ['/opt/devkitpro/libounce/include/switch','/opt/devkitpro/libnx/include/switch']:
 for rel in ['arm/thread_context.h','kernel/exception.h','kernel/svc.h']:
  path=Path(base)/rel
  if not path.exists():continue
  lines=path.read_text().splitlines();hits=[i for i,l in enumerate(lines) if re.search(r'ThreadExceptionDump|pstate|ReturnFromException|GetThreadContext3',l)]
  print(str(path),[(i+1,lines[i]) for i in hits]);(E/(path.parent.name+'-'+path.name)).write_bytes(path.read_bytes())
