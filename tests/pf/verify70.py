"""Read-only exact-70 helper and real-reader audit; evidence stays outside permanent inputs."""
from pathlib import Path
import subprocess,json,re,hashlib,collections
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t796';OUT.mkdir(parents=True,exist_ok=True)
BASE=Path('/home/icasula/e2-t735-nro70-audio-observable')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
elf=BASE/'runtime/switch/build-70-audio-observable-ME1/70-audio-observable-ME1-nx2.elf'
text=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble=_recomp_guest_context_v2',str(elf)],text=True)
(OUT/'helper70.disasm').write_text(text);ops=[]
for l in text.splitlines():
 m=re.match(r'\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+(\w+)\s*(.*)',l)
 if m:ops.append((m[1],m[2]))
assert [op for op,_ in ops]==['mrs','ldr','add','add','ldr','cbnz','mrs','ldr','add','add','ret']
assert all(args.startswith('x16,') for op,args in ops if op!='ret')
receipt=json.loads((BASE/'out/t735/delivery.json').read_text());assert receipt['source_commit']=='3e9e0ba68012b6058c02e7ce074ce2d8174004e4'
nro=BASE/'runtime/switch/70-audio-observable-ME1.nro';assert sha(nro)==receipt['sha256'];assert nro.read_bytes()[0x40:0x50].hex()==receipt['build_id']
(OUT/'helper70.json').write_text(json.dumps({'elf':str(elf),'elf_sha256':sha(elf),'nro_sha256':sha(nro),'build_id':receipt['build_id'],'source_commit':receipt['source_commit'],'ops':ops,'effects':'TLS loads and x16 only; no stores/calls/NZCV/FP/SIMD','source_sha256':sha(ROOT/'runtime/bare/guest_context.S')},indent=2))
counts=collections.Counter();loads=[];absent=collections.Counter()
for p in sorted(Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources').glob('*.s')):
 t=p.read_text()
 for m in re.finditer(r'// 0x[0-9a-f]+: (LAHF|SAHF|PUSHFQ?|POPFQ?)\b',t):absent[m[1]]+=1
 for m in re.finditer(r'^.*(?:ldr|ldu).*#0x9c\].*$',t,re.M):
  i=t.rfind('// 0x',0,m.start());last=t[i:t.find('\n',i)] if i>=0 else ''
  counts[last.split(': ',1)[-1].split(' ')[0]]+=1
  loads.append({'file':p.name,'line':t.count('\n',0,m.start())+1,'guest':last,'load':m[0].strip()})
(OUT/'source-readers.json').write_text(json.dumps({'mnemonics':dict(counts),'readers':loads,'LAHF_SAHF_PUSHF_POPF_in_corpus':dict(absent)},indent=2))
print('exact70 helper/readers PASS',dict(counts))
