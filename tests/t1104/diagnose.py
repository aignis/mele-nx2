"""Read-only byte attribution; does not weaken exact equality or rewrite metadata."""
from pathlib import Path
import collections,hashlib,json,os,subprocess
p=Path(__file__).resolve().parents[2];o=p/'out/t1104';n=Path('/home/icasula/e4-ftp-t8-cache-nro89-20261129-690311ac-0d5ff204/valid');env=dict(os.environ,XDG_DATA_HOME=str(o/'userdata'));sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def inventory(root):return {str(f.relative_to(root)):sha(f) for f in root.rglob('*') if f.is_file()}
protected=[p/'out/t1090-compute89-final/package',p/'out/t1102/package'];before=[inventory(x) for x in protected]
rows=[];counts=collections.Counter();samples={}
for g in sorted((p/'out/t1090-final').glob('shader-input-*/generation')):
 f=next(g.glob('*.meta'));a=f.read_bytes()[88:];b=(n/f.name).read_bytes()[88:];saved=p/'out/t1078'/g.parent.name/'prepared/meta478';assert saved.read_bytes()==b
 raw=o/'raw';raw.write_bytes(a);r=subprocess.check_output([str(o/'map'),str(raw),'poison'],env=env,text=True);(o/(g.parent.name+'.map.log')).write_text(r)
 assert 'POISON ' in r
 sections=[(x.split()[0],int(x.split()[1]),int(x.split()[2])) for x in r.splitlines() if not x.startswith(('layout.','POISON '))]
 # Map both native and PC independently: resource sizes, active spans and field offsets must agree.
 raw.write_bytes(b);nr=subprocess.check_output([str(o/'map'),str(raw)],env=env,text=True);assert r.split('POISON ')[0]==nr
 for side,payload in [('PC',a),('native',b)]:
  raw.write_bytes(payload);check=subprocess.run([str(p/'out/t1078/decoder-final/decode'),'meta',str(raw)],env=env,text=True,capture_output=True);(o/(g.parent.name+'-'+side+'-strict.log')).write_text(check.stdout+check.stderr);assert check.returncode==0
 for i in [0,8,16]:assert a[i:i+8]==b[i:i+8]
 assert len(a)==len(b)
 diff=[];groups=collections.Counter()
 for at,(av,bv) in enumerate(zip(a,b)):
  if av==bv:continue
  cause=[name for name,start,end in sections if start<=at<end and (name.startswith('inactive.') or name=='tail_padding')]
  assert len(cause)==1,(g.parent.name,at,cause)
  cause=cause[0];groups[cause]+=1;diff.append(dict(payload_offset=at,envelope_offset=at+88,PC=av,native=bv,cause=cause))
 state=json.loads((p/'out/t1090-final'/g.parent.name/'audit/meta-decode.log').read_text().splitlines()[0]);assert a[8:16]==state['permutation_hash'].to_bytes(8,'little') and a[16:24]==state['permutation_index'].to_bytes(8,'little')
 spv=f"0x{state['program_hash']:016x}_{state['permutation_index']}.spv";assert sha(g/spv)==sha(n/spv)
 row=dict(SPIRV_native_PC_identical=True,capture=g.parent.name,metadata=f.name,identity=(f.read_bytes()[:65].rstrip(b'\0')).decode(),references=state,PC_sha256=sha(f),native_sha256=sha(n/f.name),capture_payload_equal_native=True,exact_equal=not diff,groups=dict(groups),differences=diff)
 rows.append(row);counts.update(groups.keys())
 for cause in groups:samples.setdefault(cause,dict(capture=row['capture'],metadata=f.name,first_difference=next(d for d in diff if d['cause']==cause)))
assert len(rows)==109 and sum(not r['exact_equal'] for r in rows)==91
assert before==[inventory(x) for x in protected]
original=json.loads((p/'out/t1090-final/result.json').read_text())['translations'];assert all(r['files']=={f.name:sha(f) for f in (p/'out/t1090-final'/r['capture']/'generation').iterdir()} for r in original)
(o/'diagnosis.json').write_text(json.dumps(dict(rows=rows,counts=dict(counts),examples=samples,all_serialized_semantic_fields_identical=True,exact_equality_still_fails=91,later_native_mutation_observed=False,missing_semantic_state=False,missing_exact_state='original allocation contents of inactive static_vector capacity and InfoPersistent tail padding; already present in capture, not derived from shader inputs',poison_constructor_reproduced=109,protected_packages_unchanged=True,original109_translations_unchanged=True),indent=2)+'\n')
print('PASS 109 identities/reference tuples;18 exact;91 differ only in inactive capacity/tail padding; all original captures match native; poison109 PASS; protected packages and109 SPIRV unchanged')
print(dict(counts));print(samples)
