"""Seal corrected runtime with exact original corpus; never link or upload."""
from pathlib import Path
import sys,subprocess,json,hashlib,shlex
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'scripts'))
from runtime_recipe import check,require
from cpu_abi import require as abi
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
n='77' if 't77b' in str(r) else '80';t='t823' if n=='77' else 't80';base='5ea312be' if n=='77' else '80cbd3c7'
o=r/'out/recipe-tests';oldroot=Path('/home/icasula/e1-t823-context77' if n=='77' else '/home/icasula/e1-t80-cpu-conjunto')/'out'/t/'final'
corpus=json.loads((oldroot/'corpus.json').read_text())+json.loads((oldroot/'synth.json').read_text());assert len(corpus)==466
paths=shlex.split((oldroot/'switch-corpus.rsp').read_text());assert paths==[x['candidate'] for x in corpus]
for row in corpus:assert sha(row['candidate'])==row['sha256']
abi(paths)
rows=json.loads((r/'out'/t/'final/runtime.json').read_text())['objects']
for row in rows:
 a=r/'out'/t/'final/compiler-audit'/(row['name']+'.json');row['compiler_audit']=str(a);row['compiler_audit_sha256']=sha(a)
 row['effective_macros']=str(a.with_suffix('.macros'));row['effective_macros_sha256']=sha(a.with_suffix('.macros'))
 for dep in Path(row['depfile']).read_text().replace('\\\n',' ').split():
  if dep.startswith(str(r)+'/') and Path(dep).is_file():
   row.setdefault('source_hashes',{})[dep]=sha(dep)
identity=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
evidence={str(p):sha(p) for p in o.rglob('*') if p.is_file() and p.suffix in ('.json','.log') and p.name!='delivery.json'}
d=dict(candidate=n+'b',base=subprocess.check_output(['git','-C',str(r),'rev-parse',base],text=True).strip(),commit=identity,branch='e1/t'+n+'b-runtime',runtime_replacements=rows,corpus_rsp=str(oldroot/'switch-corpus.rsp'),corpus_rsp_sha256=sha(oldroot/'switch-corpus.rsp'),corpus_manifest=str(oldroot/'corpus.json'),corpus_manifest_sha256=sha(oldroot/'corpus.json'),synth_manifest=str(oldroot/'synth.json'),synth_manifest_sha256=sha(oldroot/'synth.json'),corpus_objects=466,corpus_hashes_rechecked=True,configuration=dict(HEAP=1,T73_SIX_CORE=1,ME1_FAST_HLE=0,ME1_NATIVE_2CORE=1,ME1_AUDIO=1,NORING=1,IO_HLE=1),evidence=evidence,limitations=['No NRO, FTP or physical x18 validation; black startup resolution unproven.','Compiler warnings inherited: misleading indentation and unused native_select_mask in six-core configuration.'],integration='Use exact base recipe and original466 corpus; preserve all other runtime/library inputs. Replace precisely named13/15 objects. Keep HEAP=1 T73_SIX_CORE=1 fast HLE off. Run scripts/runtime_recipe.py DELIVERY --objects-dir FINAL_OBJECT_DIR and existing CPU_ABI checks before clean E2 link; do not rerun obsolete corpus/runtime recipes.',commands=dict(build=['python3',str(r/'tests'/t/'runtime.py')],banks=['python3',str(r/'tests/runtime_recipe/banks.py')],audit=['python3',str(r/'tests/runtime_recipe/audit.py')]),sources={str(p.relative_to(r)):sha(p) for p in [r/'runtime/switch/source/lift_threads.c',r/'runtime/switch/Makefile.runtime-lift',*list((r/'tests/runtime_recipe').glob('*.py')),*list((r/'tests/runtime_recipe').glob('*.h')),r/'tests'/t/'runtime.py',r/'scripts/runtime_recipe.py']})
(o/'delivery.json').write_text(json.dumps(d,indent=2)+'\n');assert check(o/'delivery.json')==len(rows)
# Hash validation also rejects a replacement from another corrected variant/set.
try:require(rows[0]['object'],'0'*64)
except ValueError:pass
else:raise AssertionError('mixed runtime accepted')
print('SEALED',n,len(rows),'objects; 466 original corpus hashes verified',o/'delivery.json')
