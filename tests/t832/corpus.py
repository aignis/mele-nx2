"""Build 466 isolated78 objects from hash-accredited70 inputs; permanent is read-only."""
from pathlib import Path
import sys,json,hashlib,subprocess,concurrent.futures,collections
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'))
from cfinv_dead import rewrite
from verify import verify
from elf import sections,relocations
sys.setrecursionlimit(100000)
out=r/'out/t832/final';out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
previous=Path('/home/icasula/e1-t823-context77/out/t823/final')
source_rows=json.loads((previous/'corpus.json').read_text())
if len(source_rows)==465:source_rows+=json.loads((previous/'synth.json').read_text())
assert len(source_rows)==466
flags=['clang-19','--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-MD','-c']
for d in ('inputs','corpus','objects'):(out/d).mkdir(exist_ok=True)
def one(row):
 src=Path(row['input']);original=Path(row['original_object']);local=out/'inputs'/src.name;dest=out/'corpus'/src.name;obj=out/'objects'/original.name
 assert sha(src)==row['input_sha256'] and sha(original)==row['original_sha256']
 text=src.read_text();local.write_text(text);new,audit=rewrite(text)
 verify(text,new,audit);assert rewrite(new)==(new,[]),src.name
 dest.write_text(new)
 original_sections=sections(original)
 # Exact70 controls rebuilt and accredited in T823; recompare text/relocations now.
 control=previous/'control-objects'/original.name;ctl=sections(control)
 assert original_sections['.text']==ctl['.text'] and relocations(original_sections)==relocations(ctl),src.name
 cmd=flags+[str(dest),'-o',str(obj)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/'objects'/(obj.stem+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==0,(src.name,p.stderr)
 candidate=sections(obj)
 assert candidate['.me1.cpuabi']==original_sections['.me1.cpuabi'],src.name
 if not audit:assert candidate['.text']==original_sections['.text'] and relocations(candidate)==relocations(original_sections),src.name
 assert sha(src)==row['input_sha256'] and sha(original)==row['original_sha256']
 return {'name':src.name,'input':str(src),'input_sha256':sha(src),'local':str(local),'candidate_source':str(dest),'source_sha256':sha(dest),'original_object':str(original),'original_sha256':sha(original),'candidate':str(obj),'sha256':sha(obj),'control_sha256':sha(control),'deletions':audit,'cfinv_before':sum(s.partition('//')[0].strip()=='cfinv' for s in text.splitlines()),'independent_verification':True,'base_text_relocations':True,'abi_unchanged':True}
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(one,source_rows))
 (out/'corpus.json').write_text(json.dumps(rows,indent=2))
 assert len(rows)==466
 (out/'switch-corpus.rsp').write_text(''.join(x['candidate']+'\n' for x in rows))
 (out/'recipe.json').write_text(json.dumps({'base':'3e9e0ba68012b6058c02e7ce074ce2d8174004e4','flags':flags,'compiler':subprocess.check_output(['clang-19','--version'],text=True),'source_rsp':'/home/icasula/e2-t735-nro70-audio-observable/out/70-audio-observable-ME1-objects-lift-elf.rsp','candidate_rsp':str(out/'switch-corpus.rsp'),'objects':466,'runtime':'Every runtime/library/linker input remains exact70; replace only these466 objects. No PF/75b/HLE/context change.','reproduce':['python3 tests/t832/parser.py','python3 tests/t832/selector_test.py','python3 tests/t832/real.py','python3 tests/t832/positives.py','python3 tests/t832/run.py','python3 tests/t832/corpus.py','python3 tests/t832/seal.py']},indent=2))
 print('CORPUS PASS',len(rows),'CFINV removed',sum(len(x['deletions']) for x in rows),flush=True)
