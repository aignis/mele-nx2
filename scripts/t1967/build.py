"""T1967: reuse pre-profiler sources only when exact; strip certified hooks otherwise.
Run in Ubuntu: python3 build.py --out /mnt/v/masseffect/me1-sw2/out/t1967
No translated source/object is stored in Git. Never edits historical inputs.
"""
from pathlib import Path
import argparse,hashlib,json,re,subprocess,shutil,datetime
from elf import Elf
PAT=re.compile(rb'    // PF BEGIN\n    stp x29, x30, \[sp, #-16\]!\n    bl pf_bridge\n    \.word ([0-9]+), 0\n    \.quad ([0-9]+)\n    ldp x29, x30, \[sp\], #16\n    // PF END\n')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def symbols(p):
 return sorted(x['name'] for x in Elf(p).symbols() if x['name'].startswith('_fn_0x') and x['idx']!=0)
def refs(p):return len(Elf(p).refs('pf_bridge'))

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();o=a.out;o.mkdir(parents=True,exist_ok=True)
 base=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus');old=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1');t72=Path('/home/icasula/e2-t72-all-in-one/out/t72/corpus')
 canonical=json.loads((o.parent/'t1955-base133/receipt.json').read_text())['corpus_object_hashes'];assert len(canonical)==466
 overrides={'code_008.o':o.parent/'127-cpu-jumptables/t1511/code_008.s','code_111.o':o.parent/'126-cpu-jumptable/code_111.s'}
 compiler=Path('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc');tmp=Path('/tmp/me1-build/t1967');tmp.mkdir(parents=True,exist_ok=True)
 (o/'sources').mkdir(exist_ok=True);(o/'objects').mkdir(exist_ok=True);rows=[];before=[];after=[]
 for orig,h in canonical.items():
  orig=Path(orig);assert sha(orig)==h,orig
  src=overrides.get(orig.name,base/(orig.stem+'.s'));raw=src.read_bytes();clean,n=PAT.subn(b'',raw)
  assert raw.count(b'// PF BEGIN')==n and b'pf_bridge' not in clean and b'// PF END' not in clean,src
  previous=t72/src.name if (t72/src.name).exists() else old/'sources'/src.name
  inherited=t72/orig.name if (t72/orig.name).exists() else old/'objects'/orig.name
  dest=o/'objects'/orig.name
  row=dict(name=orig.name,input_object=str(orig),input_object_sha256=h,source=str(src),source_sha256=sha(src),clean_source_sha256=hashlib.sha256(clean).hexdigest(),removed_hooks=n,prior_source=str(previous))
  if previous.exists() and previous.read_bytes()==clean and inherited.exists():
   assert refs(inherited)==0
   shutil.copy2(inherited,dest);row.update(action='reuse_pre_profiler',prior_object=str(inherited),prior_object_sha256=sha(inherited),provenance='inherited source/object association; historical generator version unaccredited')
  else:
   generated=o/'sources'/src.name;generated.write_bytes(clean);obj=tmp/orig.name
   cmd=[str(compiler),'-c','-mcpu=cortex-a78c+crypto',str(generated),'-o',str(obj)]
   start=datetime.datetime.now(datetime.timezone.utc).isoformat();r=subprocess.run(cmd,capture_output=True,text=True);(o/(orig.stem+'.compile.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
   assert sha(src)==row['source_sha256'] and sha(generated)==row['clean_source_sha256']
   shutil.copy2(obj,dest);row.update(action='strip_and_assemble',generated_source=str(generated),command=cmd,compiler_sha256=sha(compiler),compile_start=start,compile_end=datetime.datetime.now(datetime.timezone.utc).isoformat(),compiled_object_sha256=sha(obj),provenance='exact generated-source bytes, certified transform, command and compiler recorded; inherited source generator version not asserted')
  a0=symbols(orig);a1=symbols(dest);assert a0==a1,orig;assert refs(dest)==0,dest
  before.extend(a0);after.extend(a1);row.update(object=str(dest),object_sha256=sha(dest),guest_symbols=len(a1),guest_symbols_equal=True,pf_bridge_relocations=0);rows.append(row)
  if len(rows)%100==0:print('verified',len(rows),flush=True)
 assert len(before)==len(set(before)) and sorted(before)==sorted(after)
 rsp=o/'corpus.rsp';rsp.write_text('\n'.join(x['object'] for x in rows)+'\n')
 ld=compiler.with_name('aarch64-none-elf-ld');elf=o/'corpus-no-profiler.elf';cmd=[str(ld),'-r','@'+str(rsp),'-o',str(elf)];subprocess.run(cmd,check=True)
 assert refs(elf)==0 and symbols(elf)==sorted(before)
 report=dict(task='T1967',status='CORPUS_READY_FINAL_F1_ELF_PENDING',global_pass=False,script_sha256=sha(__file__),object_count=len(rows),guest_symbols=len(before),removed_hooks=sum(x['removed_hooks'] for x in rows),reused=sum(x['action']=='reuse_pre_profiler' for x in rows),assembled=sum(x['action']=='strip_and_assemble' for x in rows),corpus_elf=dict(path=str(elf),sha256=sha(elf),type='ET_REL; full corpus, unresolved runtime providers; not final F1 executable',command=cmd,pf_bridge_relocations=0),response=dict(path=str(rsp),sha256=sha(rsp)),limits=['Final F1 executable and physical guest execution pending E2 composition from F0.','Historical source-to-object provenance of reused objects remains unaccredited; no global PASS.','Runtime callback bridge contains a separate pf_bridge call; not part of corpus.'],rows=rows)
 (o/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items() if k not in ['rows','corpus_elf','limits']},flush=True)
if __name__=='__main__':main()
