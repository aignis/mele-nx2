import ast,sys,json,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2/out/t2401/recovery');sys.path[:0]=[str(R/'scripts/t2380'),str(R/'scripts/t2357')]
import importlib.util
spec=importlib.util.spec_from_file_location('reuse_test',R/'scripts/t2380/test.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
# Recover the original pre-transform assembly expression, without running any tests.
f=next(n for n in ast.parse((R/'scripts/t2380/test.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='bank')
loop=next(n for n in f.body if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='protected')
a=next(n for n in loop.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='asm')
asm=eval(compile(ast.Expression(a.value),'<bank>','eval'),t.__dict__)
from compose import body
comp=json.loads((R/'metadata/tasks/T2380/comparison.json').read_text())
variants={'relaxed':asm,'T2390':asm,'F3_AF':asm}
for pc in [0x8fd777,0x8fddb1]:
 row=next(x for x in comp if x['pc']==hex(pc));old=body(asm,pc)
 assert old==row['F4']
 variants['F3_AF']=variants['F3_AF'].replace(old,row['F3_AF'],1)
 # The sealed transformation inserts one DMB before ADD, one after R load.
 variants['T2390']=variants['T2390'].replace(old,('    // T2357 return publish\n    dmb ish\n'+old if pc==0x8fd777 else old+'    // T2357 reuse observe\n    dmb ish\n'),1)
B=Path('/tmp/me1-build/t2395');B.mkdir(parents=True,exist_ok=True)
prior=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2395-ring-stress/build.json').read_text())
for mode,s in variants.items():
 p=B/(mode+'.S');p.write_text(s)
 expected=next(x for x in prior['builds'] if x['mode']==mode)['sources_before_after'][str(p)]
 assert hashlib.sha256(p.read_bytes()).hexdigest()==expected,(mode,'recovered hash mismatch')
for rel,row in prior['source_identity']['sources'].items():
 if rel.startswith('runtime/'):(B/Path(rel).name).write_bytes(bytes.fromhex(row['blob_hex']))
print('PASS recovered three exact assembly source hashes')
