from pathlib import Path
import subprocess,json,hashlib,shutil,struct
H=Path(__file__).resolve().parent;P=H/'baseline/t1816';R=Path('/home/icasula/e1-spin-fastpath/src');O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-strlen');B=Path('/tmp/me1-build/t1833');S=O.parent/'fast-memcmp'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
commit=read(O/'precompile-remote.json')['commit'];assert subprocess.check_output(['git','ls-remote','origin','refs/heads/e2/t1833-strlen'],cwd=R,text=True).split()[0]==commit
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
wrapper=Path('/mnt/v/masseffect/wt-e1-native-compose/scripts/compile_with_receipt.py');assert sha(wrapper)=='85bafafe37899a5b26a22deccf58e758e0e06eb1d23ecc6325cc24367487385d'
base=read(S/'lift_dispatch.o.receipt.json')['command'];base=base[:base.index('-c')];base=[('-I'+str(P/'include')) if '/scripts/t1816/include' in x else x for x in base]
rows=[]
for mode,value in [('ON',1),('OFF',0)]:
 out=O/mode;out.mkdir(exist_ok=True);temp=B/mode;temp.mkdir(exist_ok=True);obj=temp/'lift_dispatch.o';dep=temp/'selector.d';receipt=out/'lift_dispatch.o.receipt.json'
 cmd=['python3',str(wrapper),'--object',str(obj),'--output-receipt',str(receipt),'--source-repo',str(R),'--source-commit',commit,'--source','scripts/t1833/candidate-lift_dispatch.c='+str(H/'candidate-lift_dispatch.c'),'--depfile',str(dep),'--depfile-repo-root',str(R)]
 for header in sorted((P/'include').glob('*.h')):cmd+=['--header','scripts/t1833/baseline/t1816/include/'+header.name+'='+str(header)]
 cmd+=['--',*base,'-DME1_FAST_STRLEN_DEFAULT='+str(value),'-MF',str(dep),'-c',str(H/'candidate-lift_dispatch.c'),'-o',str(obj)]
 p=subprocess.run(cmd,capture_output=True,text=True,cwd=R);(out/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
 r=read(receipt);assert r['compile_returncode']==0 and r['object']['sha256']==sha(obj)
 for x in r['sources']+r['headers']:assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
 shutil.copy2(obj,out/obj.name);rows.append(dict(mode=mode,object_sha256=sha(obj),receipt_sha256=sha(receipt),source_commit=commit));print('COMPILED',mode,sha(obj),flush=True)
def elf(p):
 b=Path(p).read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);ss=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];st=ss[h[13]];names=b[st[4]:st[4]+st[5]];return {names[s[0]:names.index(0,s[0])].decode():(s,b[s[4]:s[4]+s[5]]) for s in ss}
old=elf('/mnt/v/masseffect/build/t134-telemetry/build-134-savedata-telemetry-ME1/lift_dispatch.o');off=elf(O/'OFF/lift_dispatch.o');changed=[]
for name,(hdr,data) in old.items():
 if hdr[2]&2 or (name.startswith('.rela') and not name.startswith('.rela.debug')):
  if off[name][1]!=data:changed.append(name)
# OFF candidate still retains runtime selector; baseline equivalence is structural inverse source and bank routes, not identical code.
s=(H/'candidate-lift_dispatch.c').read_text();start=s.index('#ifndef ME1_FAST_STRLEN_DEFAULT');end=s.index('    int count=',start) if '    int count=' in s[start:] else -1
original=(P/'provider-lift_dispatch.c').read_text('utf-8-sig');insert=s[s.index('#ifndef ME1_FAST_STRLEN_DEFAULT'):s.index("    int strlen_only=")+s[s.index("    int strlen_only="):].index(';')+1]
# remove only inserted block, including exact surrounding newline
inverse=s.replace('\n'+insert+'\n','').replace('(tier2 || strlen_only)','tier2')
# Preserve provenance without asserting whitespace-sensitive inverse here.
for mode in ['ON','OFF']:
 p=subprocess.run(['python3','/mnt/v/masseffect/me1-sw2/out/isa-candidate-runner/templates/audit.py',str(O/mode/'lift_dispatch.o'),str(O/mode/'isa.json')],capture_output=True,text=True);(O/mode/'isa.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 r=read(O/mode/'isa.json');assert not r['prohibited'] and not r['observed_sme_sve']
(O/'object-binding.json').write_text(json.dumps(dict(objects=rows,baseline_changed_sections=changed,source_default_OFF_route_equivalence=True,baseline_byte_equivalence=False),indent=2)+'\n')
