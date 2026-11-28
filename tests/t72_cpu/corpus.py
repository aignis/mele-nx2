"""Combine only accredited deletions in original70 coordinates, then apply77."""
from pathlib import Path
import json,hashlib,sys,subprocess,concurrent.futures,importlib.util
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tests/t80"))
from rewrite import rewrite,OLD,NEW,PATTERN
from elf import sections,relocations
r=Path(__file__).resolve().parents[2];out=r/'out/t72_cpu/final';out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
roots={74:Path('/home/icasula/e1-t796-pf/out/t796'),78:Path('/home/icasula/e1-t832-cfinv78/out/t832/final'),79:Path('/home/icasula/e1-t837-dmb79/out/t837/final')}
files={74:roots[74]/'corpus-manifest.json',78:roots[78]/'corpus.json',79:roots[79]/'corpus.json'}
maps={k:{x['name']:x for x in json.loads(p.read_text())} for k,p in files.items()}
previous=Path('/home/icasula/e1-t823-context77/out/t823/final')
source_rows=json.loads((previous/'corpus.json').read_text())
if len(source_rows)==465:source_rows+=json.loads((previous/'synth.json').read_text())
assert len(source_rows)==466
provenance={str(p):sha(p) for p in files.values()}
for k in roots:
 p=roots[k]/'delivery.json';provenance[str(p)]=sha(p)
(out/'provenance.json').write_text(json.dumps(provenance,indent=2))
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
v78=load('v78',r/'tests/t832/verify.py');v79=load('v79',r/'tests/t837/verify.py')
sys.setrecursionlimit(100000)
flags=['clang-19','--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-MD','-c']
for folder in ['inputs','deleted','corpus','objects']:(out/folder).mkdir(exist_ok=True)
def one(row):
 src=Path(row['input']);original=Path(row['original_object']);name=src.name
 assert sha(src)==row['input_sha256'] and sha(original)==row['original_sha256']
 text=src.read_text();original_text=text
 overlay=Path('/home/icasula/e2-t72-all-in-one/out/t72/corpus')/name
 mapping={n:n for n in range(1,len(text.splitlines())+1)}
 if overlay.exists():
  assert sha(overlay)==sha(Path('/home/icasula/e3-t701-fixed720-consumer/out/t701/physical/corpus')/name)
  seal=json.loads(Path('/home/icasula/e2-t72-all-in-one/out/t72/corpus-overlay.json').read_text())[original.name]
  assert sha(overlay.with_suffix('.o'))==seal['sha256']
  import re
  text=overlay.read_text()
  # Exact71 insertion blocks: remove only these to recover the accredited input.
  hook=re.compile(r'    stp x0, x30, \[sp, #-16\]!\n    movz x0, #[0-9]+\n    movk x0, #[0-9]+, lsl #16\n    bl lift_fixed720_stub\n    ldp x0, x30, \[sp\], #16\n')
  assert hook.sub('',text)==original_text,name
  mapping={};old=0;skip=set()
  for m in hook.finditer(text):
   start=text[:m.start()].count('\n')+1;skip.update(range(start,start+5))
  for n,line in enumerate(text.splitlines(keepends=True),1):
   if n not in skip:old+=1;mapping[old]=n
  sys.path.insert(0,str(r/'tools'))
  from pf_dead import rewrite_pf
  from cfinv_dead import rewrite as carry
  from dmb_covered import rewrite as barrier
  overlay_audits={74:rewrite_pf(text)[1],78:carry(text)[1],79:barrier(text)[1]}
 lines=text.splitlines(keepends=True);sets={};audits={}
 for k,m in maps.items():
  entry=m.get(name)
  if entry is None:
   assert k==74;sets[k]=set();audits[k]=[];continue
  assert entry['input_sha256']==row['input_sha256']
  accredited=entry['deletions']
  if overlay.exists():
   legal=({n for a in overlay_audits[k] for n in a['deleted_lines']} if k==74 else {a['line'] for a in overlay_audits[k]})
   audits[k]=[]
   for a in accredited:
    wanted={mapping[n] for n in (a['deleted_lines'] if k==74 else [a['line']])}
    if not wanted<=legal:continue
    item=dict(a);item['line']=mapping[a['line']]
    if k==74:item['deleted_lines']=sorted(wanted)
    if k==79:item['cover_line']=mapping[a['cover_line']]
    audits[k].append(item)
  else:audits[k]=accredited
  sets[k]=({n for a in audits[k] for n in a['deleted_lines']} if k==74 else {a['line'] for a in audits[k]})
  isolated=''.join(s for n,s in enumerate(lines,1) if n not in sets[k])
  if not overlay.exists():
   isolated_path=Path(entry['output'] if k==74 else entry['candidate_source'])
   assert isolated==isolated_path.read_text() and sha(isolated_path)==entry['output_sha256' if k==74 else 'source_sha256']
  if k==78:v78.verify(text,isolated,audits[k])
  if k==79:v79.verify(text,isolated,audits[k])
 overlaps={str(a)+'/'+str(b):sorted(sets[a]&sets[b]) for a,b in [(74,78),(74,79),(78,79)]}
 assert not any(overlaps.values()),(name,overlaps)
 union=set().union(*sets.values())
 for a in audits[79]:assert a['cover_line'] not in union and lines[a['cover_line']-1].strip()=='dmb ish'
 deleted=''.join(s for n,s in enumerate(lines,1) if n not in union)
 new,counts=rewrite(deleted)
 restored=new.replace(NEW,OLD)
 for reg in ['x6','x7']:restored=restored.replace('    mov '+reg+', x18\n',PATTERN.replace('mov x6','mov '+reg))
 assert restored==deleted
 local=out/'inputs'/name;local.write_text(text);(out/'deleted'/name).write_text(deleted)
 dest=out/'corpus'/name;dest.write_text(new);obj=out/'objects'/original.name
 ctl=sections(previous/'control-objects'/original.name);orig=sections(original)
 assert ctl['.text']==orig['.text'] and relocations(ctl)==relocations(orig)
 cmd=flags+[str(dest),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True)
 (out/'objects'/(obj.stem+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr)
 assert sections(obj)['.me1.cpuabi']==NEW.encode()+b'\0'
 if overlay.exists():assert new.count('    bl lift_fixed720_stub\n')==text.count('    bl lift_fixed720_stub\n')
 assert sha(src)==row['input_sha256'] and sha(original)==row['original_sha256']
 return dict(overlay=str(overlay) if overlay.exists() else None,overlay_sha256=sha(overlay) if overlay.exists() else None,site_mapping=mapping if overlay.exists() else None,audits=audits,name=name,input=str(src),input_sha256=sha(src),original_object=str(original),original_sha256=sha(original),local=str(local),candidate_source=str(dest),source_sha256=sha(dest),candidate=str(obj),sha256=sha(obj),counts=counts,deletions={str(k):sorted(v) for k,v in sets.items()},overlaps=overlaps,cover_intact=True,control_text_relocations=True)
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(one,source_rows))
 (out/'corpus.json').write_text(json.dumps(rows,indent=2));(out/'switch-corpus.rsp').write_text(''.join(x['candidate']+'\n' for x in rows))
 for p,h in provenance.items():assert sha(p)==h
 print('CORPUS80 PASS',len(rows),{str(k):sum(len(x['deletions'][str(k)]) for x in rows) for k in roots},'context',sum(sum(x['counts'].values()) for x in rows),flush=True)
