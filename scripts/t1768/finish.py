"""Seal exact incremental inputs and publish explicitly bounded composition package."""
from pathlib import Path
import subprocess,hashlib,json,sys,os,struct,datetime
P=Path;here=P(__file__).parent;repo=here.parents[1];root=P('/mnt/v/masseffect/me1-sw2');out=root/'out/night-20261201/hle-indexed-133';tmp=P('/tmp/me1-build/t1768')
os.environ['GIT_DIR']='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-native-compose';os.environ['GIT_WORK_TREE']=str(repo)
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
def sections(p,flag):
 b=P(p).read_bytes();off=struct.unpack_from('<Q',b,40)[0];z,n,idx=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)];t=ss[idx];st=b[t[4]:t[4]+t[5]];return {st[s[0]:st.index(0,s[0])].decode():(bytes(s[5]) if s[1]==8 else b[s[4]:s[4]+s[5]]) for s in ss if s[2]&flag}
proof=[]
for row in json.loads((out/'reproduction-pair.json').read_text()):
 kind=row['kind'];obj='sw_libc_shims.o' if kind=='shim' else 'lift_dispatch.o';src=P(row['source']);dst=out/(kind+'.c');c=row['command'].copy();target=out/('ON-'+obj);c[1:1]=['-DLIFT_HLE_INDEX133=1'];c[c.index('-o')+1]=str(target)
 spec={'name':'sealed133-hle-index-'+kind,'script':{'local_path':str(here/'patch.py'),'git_path':'scripts/t1768/patch.py'},'inputs':[{'local_path':str(src)}],'outputs':[str(dst)],'command':[sys.executable,str(here/'patch.py'),kind,str(src),str(dst)]}
 sp=out/(kind+'-transform.json');sp.write_text(json.dumps(spec,indent=2))
 cmd=[sys.executable,repo/'scripts/compile_with_receipt.py','--object',target,'--output-receipt',out/(kind+'-compile-receipt.json'),'--source-repo',repo,'--source-commit',commit,'--generated-source',dst,'--transform-spec',sp,'--',*c]
 cwd='/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-f2c060' if kind=='shim' else '/home/icasula/e1-t1472-runtime-diagnostic'
 p=subprocess.run(list(map(str,cmd)),cwd=cwd,capture_output=True,text=True,timeout=240);(out/(kind+'-receipt-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-1000:]
 baseline=tmp/(kind+'-base.o');assert sha(baseline)==row['baseline_sha256'];assert sections(out/('OFF-'+obj),4)==sections(baseline,4),kind+' OFF text'
 # TLS SHF_TLS=0x400: no allocation added or expanded.
 assert {k:len(v) for k,v in sections(target,0x400).items()}=={k:len(v) for k,v in sections(baseline,0x400).items()},kind+' TLS'
 proof.append(dict(object=obj,baseline_sha256=sha(baseline),candidate_sha256=sha(target),OFF_executable_sections_identical=True,TLS_sizes_identical=True,compile_receipt=(kind+'-compile-receipt.json')))
logs=['qemu-OFF','qemu-ON','cache-OFF','cache-ON','ASan','UBSan','mutant-detected']
for n in logs:
 s=(out/(n+'.log')).read_text();assert ('PASS' in s if n!='mutant-detected' else 'Assertion' in s),n
assert json.loads((out/'savedata-results.json').read_text())['status']=='PASS'
recipe=dict(task='T1768',status='BOUNDED_CONTRACTS_PASS_NOT_GLOBAL_EQUIVALENCE',commit=commit,base='133',future_composition='N02',default='OFF; build both changed objects with -DLIFT_HLE_INDEX133=1 to opt in',objects=proof,resolution='13 immutable spellings / 12 IDs; cached in free bits12..15 of existing nc_flags, no TLS added. IDs6..9 retain name-based mutex body; no mutex body optimization claimed.',preserved=['savedata before body routing','provider order and bodies','service_lock/service_can_block','activation unlock/return','hle_dispatch_same fallback index0','unknown/aliases fallback133','existing Nc identity/site/shim','N02 counter and corpus untouched'],tests=dict(paired_contracts_per_variant=27200,threads=8,QEMU='OFF/ON provider plus dispatch cache collision and callback reentry',mutant='strlen selector changed independently of paired oracle; assertion detected',sanitizers='ASan/UBSan native provider contracts; ARM counter instructions adapted; native qsort callback excluded'),limits=['Savedata boundary recorder plus real effective133 provider and126 PSF: independent pristine OFF/ON roots, writer/new reader/errors and independent file parser; file timestamps not compared raw','No complete game HLE equivalence, physical weak ordering or performance gain claimed','Callbacks cover qsort comparator and trace reentry, not every activation or worker lifecycle','Historical effective sources/includes retained and reproduced; original Git provenance incomplete, so no PASS global source-to-object','No NRO, complete compile, ISA audit or FTP'],reproduce=['python3 scripts/t1768/build.py','python3 scripts/t1768/bank.py','python3 scripts/t1768/cache.py','python3 scripts/t1768/savedata.py','python3 scripts/t1768/finish.py'],finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
recipe['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='compose-recipe.json'}
(out/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n');print('PASS bounded package; OFF executable equality; unchanged TLS; generated compile receipts')
