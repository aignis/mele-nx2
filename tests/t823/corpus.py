"""Recover exact70 inputs read-only, prove machine text/relocations, build ABI3 in one tree."""
from pathlib import Path
import json,hashlib,subprocess,concurrent.futures,collections,shutil,sys
from rewrite import rewrite,OLD,NEW,PATTERN
from elf import sections,relocations
r=Path(__file__).resolve().parents[2];out=r/'out/t823/final';out.mkdir(parents=True,exist_ok=True)
permanent=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1')
recovered=Path('/mnt/v/masseffect/me1-sw2/out/pfof-pc-evaluation/corpus-evaluation/on/objects')
base=Path('/home/icasula/e2-t735-nro70-audio-observable')
rsp=base/'out/70-audio-observable-ME1-objects-lift-elf.rsp'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for d in ['inputs','corpus','control-objects','corpus-objects']:(out/d).mkdir(exist_ok=True)
def one(obj):
 src=permanent/'sources'/(obj.stem+'.s')
 if not src.exists():src=recovered/(obj.stem+'.s')
 source=src.read_text();assert OLD in source and NEW not in source
 original_sha=sha(src);obj_sha=sha(obj)
 local=out/'inputs'/src.name;local.write_text(source)
 control=out/'control-objects'/obj.name;candidate=out/'corpus-objects'/obj.name
 flags=['clang-19','--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-MD','-c']
 cmd=flags+[str(local),'-o',str(control)]
 x=subprocess.run(cmd,capture_output=True,text=True);assert x.returncode==0,x.stderr
 orig=sections(obj);built=sections(control)
 assert orig['.text']==built['.text'],str(obj)+' text'
 assert relocations(orig)==relocations(built),str(obj)+' relocations'
 assert orig['.me1.cpuabi']==built['.me1.cpuabi'],str(obj)+' ABI2'
 rewritten,counts=rewrite(source);dest=out/'corpus'/src.name;dest.write_text(rewritten)
 restored=rewritten.replace(NEW,OLD)
 for reg in ['x6','x7']:restored=restored.replace('    mov '+reg+', x18\n',PATTERN.replace('mov x6','mov '+reg))
 assert restored==source
 cmd=flags+[str(dest),'-o',str(candidate)]
 x=subprocess.run(cmd,capture_output=True,text=True);assert x.returncode==0,x.stderr
 assert sections(candidate)['.me1.cpuabi']==NEW.encode()+b'\0'
 assert sha(src)==original_sha and sha(obj)==obj_sha
 return dict(input=str(src),input_sha256=original_sha,original_object=str(obj),original_sha256=obj_sha,local=str(local),candidate_source=str(dest),candidate=str(candidate),sha256=sha(candidate),counts=counts,text_relocations_verified=True,flags=flags)
paths=[Path(x) for x in rsp.read_text().splitlines()]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(one,[p for p in paths if (p.name=='guest_modules_synth.o' if '--synth-only' in sys.argv else True)]))
assert len(rows)==(1 if '--synth-only' in sys.argv else 466)
(out/('synth.json' if '--synth-only' in sys.argv else 'corpus.json')).write_text(json.dumps(rows,indent=2))
counts=collections.Counter()
for x in rows:counts.update(x['counts'])
print('CORPUS_PASS',len(rows),dict(counts),flush=True)
