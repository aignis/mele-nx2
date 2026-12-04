"""Rebuild the four effective Thor HLE objects before allowing an LTO variant.
No target execution; inputs are frozen historical receipts, never current E1 sources.
"""
from pathlib import Path
import hashlib,json,subprocess,re,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2850';T=Path('/tmp/me1-build/t2850')
O.mkdir(exist_ok=True);T.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(cmd):return subprocess.check_output(cmd,stderr=subprocess.PIPE)
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n')
assert all(shutil.disk_usage(p).free>40e9 for p in ['/mnt/c','/mnt/v','/tmp'])
receipts=[R/'out/t2030-fast-path/linux-objects'/ (n+'.receipt.json') for n in ['lift_dispatch','lift_fast_libc']]+[R/'out/t2592-thor-01'/(n+'.receipt.json') for n in ['sw_libc_shims','sw_libm_shims']]
result=dict(task='T2850',status='NORMAL_RECONSTRUCTION_PENDING',platform='thor',rows=[],limits=['No execution or measurement; no Switch candidate yet.','Inherited objects outside four units retain historical provenance gaps.'])
try:
 for rp in receipts:
  j=json.loads(rp.read_text());name=rp.name.removesuffix('.receipt.json');S=O/'source'/name;S.mkdir(parents=True,exist_ok=True)
  assert sha(Path(j['object']['path']).read_bytes())==j['object']['sha256']
  compiler=Path(j['toolchain']['compiler_realpath']);assert sha(compiler.read_bytes())==j['toolchain']['compiler_sha256']
  mappings={};proof=[]
  for x in j['sources']+j['headers']:
   old=x['local_path']
   if x['origin']=='git':
    data=run(['git','--git-dir='+str(R/'.git'),'show',x['commit']+':'+x['git_path']]);dest=S/x['git_path']
   else:
    data=Path(old).read_bytes();dest=S/Path(old).name
   assert sha(data)==x['sha256_before']==x['sha256_after'],old
   dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);mappings[old]=str(dest)
   proof.append(dict(original=old,path=str(dest),sha256=sha(data),commit=x.get('commit'),git_path=x.get('git_path')))
  # Recreate include roots using exact receipt header locations.
  for x in j['sources']+j['headers']:
   if x['origin']=='git':mappings[x['local_path'][:-len(x['git_path'])]]=str(S)+'/'
  cmd=[]
  for arg in j['command']:
   for old,new in sorted(mappings.items(),key=lambda z:-len(z[0])):arg=arg.replace(old,new)
   cmd.append(arg)
  obj=T/(name+'.o');dep=T/(name+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
  p=subprocess.run(cmd,capture_output=True);(O/(name+'.normal.log')).write_bytes(p.stdout+p.stderr)
  row=dict(name=name,original_receipt=str(rp),original_receipt_sha256=sha(rp.read_bytes()),inputs=proof,command=cmd,returncode=p.returncode);result['rows'].append(row)
  assert p.returncode==0,name+' normal compile failed'
  def code(path):
   text=run(['aarch64-linux-gnu-objdump','-dr',str(path)]).decode();return text[text.index('Disassembly of section'):]
  oldcode=code(j['object']['path']);newcode=code(obj);row.update(original_codegen_sha256=sha(oldcode.encode()),normal_codegen_sha256=sha(newcode.encode()),codegen_equal=oldcode==newcode,object_sha256=sha(obj.read_bytes()))
  (O/(name+'.original.disasm')).write_text(oldcode);(O/(name+'.normal.disasm')).write_text(newcode)
  assert oldcode==newcode,name+' normal codegen differs'
  # Compare allocated data and relocations too, with debug sections excluded.
  def allocated(path):
   text=run(['aarch64-linux-gnu-objdump','-h',str(path)]).decode();lines=text.splitlines();names=[]
   for i,line in enumerate(lines[:-1]):
    m=re.match(r'\s*\d+\s+(\S+)',line)
    if m and 'ALLOC' in lines[i+1]:names.append(m.group(1))
   data=[]
   for n in names:
    text=run(['aarch64-linux-gnu-objdump','-s','-r','-j',n,str(path)]).decode().splitlines();data.append('\n'.join(text[3:]))
   return data
  row['allocated_data_relocations_equal']=allocated(obj)==allocated(j['object']['path'])
  assert row['allocated_data_relocations_equal'],name+' allocated data/relocations differ'
  print(name,'NORMAL_EQUIVALENT',flush=True)
 result['status']='NORMAL_FOUR_OBJECTS_EQUIVALENT_LTO_NOT_STARTED'
except Exception as exc:
 result.update(status='BLOCKED_NORMAL_RECONSTRUCTION',error=str(exc));print(result['status'],str(exc),flush=True)
finally:save(O/'normal-reconstruction.json',result)
