"""Preserve textual evidence and compressed trace in the canonical output; no guest run."""
from pathlib import Path
import hashlib,json,shutil,gzip
R=Path('V:/masseffect/me1-sw2');W=Path('V:/masseffect/wt-e1-native-compose');O=R/'out/t1938-thor-savedata';D=W/'out/t1938-thor-savedata';D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
log=O/'device/startup.log';z=O/'device/startup.log.gz'
with z.open('wb') as f:
 with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0) as g:g.write(log.read_bytes())
text=log.read_text(encoding='utf-8',errors='replace');lines=text.splitlines()
selected=[x for x in lines if x.startswith('T1938_ROOTS ') or x.startswith('T1938_HLE sceSaveData')]
pad=[x for x in lines if x.startswith('T1938_PAD_BUFFER')];selected+=pad[:3]
(O/'startup-excerpt.log').write_text('\n'.join(selected)+'\n')
(O/'trace-index.json').write_text(json.dumps(dict(task='T1938',milestone=13,trace=dict(path='device/startup.log.gz',sha256=sha(z),bytes=z.stat().st_size),uncompressed_sha256=sha(log),pad_buffer_count=len(pad),button_values=sorted(set(x.split('buttons=')[1].split()[0] for x in pad))),indent=2)+'\n')
# Preserve exact JSON/log bytes, with compiled binaries and full traces outside Git.
(D/'.gitattributes').write_bytes(b'* -text whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol\n')
files=[p for p in O.iterdir() if p.suffix in ['.json','.jsonl']]
files += [O/x for x in ['main-build.log','sw_libc_shims-build.log','platform-build.log','roots-test.log','startup-excerpt.log','device-capabilities.txt']]
for p in files:shutil.copyfile(p,D/p.name);assert sha(p)==sha(D/p.name)
print('PRESERVED',len(files),'text evidence files; ELF, objects, map and full trace stay outside Git')
