"""Switch opt-in/default-off objects with exact schema2 provenance."""
from pathlib import Path
import subprocess,os,json,hashlib,shutil,struct
H=Path(__file__).resolve().parent;P=H.parent/'t1816';repo=H.parents[1];O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp-active');S=O.parent/'fast-memcmp';B=Path('/tmp/me1-build/t1828');B.mkdir(parents=True,exist_ok=True)
meta=(repo/'.git').read_text().strip()[8:].replace('V:/','/mnt/v/').replace('C:/','/mnt/c/');os.environ['GIT_DIR']=meta;os.environ['GIT_WORK_TREE']=str(repo)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();assert read(O/'precompile-remote.json')['remote_sha']==commit
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
wrapper=Path('/mnt/v/masseffect/wt-e1-native-compose/scripts/compile_with_receipt.py');assert sha(wrapper)=='85bafafe37899a5b26a22deccf58e758e0e06eb1d23ecc6325cc24367487385d'
base=read(S/'lift_dispatch.o.receipt.json')['command'];base=base[:base.index('-c')];bindings=read(P/'header-binding.json');rows=[]
for mode,value in [('ON',1),('OFF',0)]:
 out=O/mode;out.mkdir(exist_ok=True);temp=B/mode;temp.mkdir(exist_ok=True);obj=temp/'lift_dispatch.o';dep=temp/'selector.d';receipt=out/'lift_dispatch.o.receipt.json'
 cmd=['python3',str(wrapper),'--object',str(obj),'--output-receipt',str(receipt),'--source-repo',str(repo),'--source-commit',commit,'--source','scripts/t1828/candidate-lift_dispatch.c='+str(H/'candidate-lift_dispatch.c'),'--depfile',str(dep),'--depfile-repo-root',str(repo)]
 for row in bindings:
  if 'git_path' in row:cmd+=['--header',row['git_path']+'='+str(P/'include'/Path(row['git_path']).name)]
 cmd+=['--',*base,'-DME1_FAST_MEMCMP_DEFAULT='+str(value),'-MF',str(dep),'-c',str(H/'candidate-lift_dispatch.c'),'-o',str(obj)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-1800:]
 r=read(receipt);assert r['compile_returncode']==0 and r['object']['sha256']==sha(obj)
 for x in r['sources']+r['headers']:assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
 shutil.copy2(obj,out/obj.name);rows.append(dict(mode=mode,define=value,object_sha256=sha(obj),receipt_sha256=sha(receipt),source_commit=commit))
 print('COMPILED',mode,sha(obj),flush=True)
def elf(p):
 b=Path(p).read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);ss=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];st=ss[h[13]];names=b[st[4]:st[4]+st[5]];return {names[s[0]:names.index(0,s[0])].decode():(s,b[s[4]:s[4]+s[5]]) for s in ss}
old,off,on=elf(S/'lift_dispatch.o'),elf(O/'OFF/lift_dispatch.o'),elf(O/'ON/lift_dispatch.o')
compared=[];changed=[]
for name,(hdr,data) in old.items():
 if hdr[2]&2 or (name.startswith('.rela') and not name.startswith('.rela.debug')):
  assert off[name][1]==data,('OFF differs',name);compared.append(name)
  if on[name][1]!=data:changed.append(name)
assert [name for name in changed if name.startswith('.text')]==['.text.lift_patch_imports'],changed
p=subprocess.run(['python3','/mnt/v/masseffect/me1-sw2/out/isa-candidate-runner/templates/audit.py',str(O/'ON/lift_dispatch.o'),str(O/'ON/lift_dispatch.o.isa.json')],capture_output=True,text=True);(O/'ON/isa.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
r=read(O/'ON/lift_dispatch.o.isa.json');assert not r['prohibited'] and not r['observed_sme_sve']
(O/'object-binding.json').write_text(json.dumps(dict(objects=rows,default_off_allocated_and_relocations_identical=True,compared_sections=compared,opt_in_changed_sections=changed,isa_decoded_words=r['decoded_words']),indent=2)+'\n');print('OBJECT_BINDING_PASS',changed)
