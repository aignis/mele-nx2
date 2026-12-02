"""Fresh-only assembly of all 466 corpus members; no historical object fallback."""
from pathlib import Path
import hashlib,json,subprocess,concurrent.futures,shutil,sys,datetime
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2213-f3-corpus';B=Path('/tmp/me1-build/t2213-fresh');C=Path('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,log):
 with log.open('w') as f: subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
def main():
 for mount in ['/mnt/c','/mnt/v','/tmp']: assert shutil.disk_usage(mount).free>40*1024**3
 B.mkdir(parents=True,exist_ok=False); E=O/'elf-fresh';E.mkdir(exist_ok=False)
 m=json.loads((O/'input-manifest.json').read_text());assert len(m['inputs'])==466
 assert all(sha(Path(x['path']))==x['sha256'] for x in m['inputs'])
 assert sha(Path(m['image']['path']))==m['image']['sha256']
 gen=list((O/'emitted-v3').glob('code_*/*.s'));assert len(gen)==465
 sources=gen+[O/'inputs/guest_modules_synth.s']
 def convert(p):
  q=E/p.name;run(['python3',str(W/'tools/macho_asm_to_elf.py'),str(p),str(q)],O/(p.stem+'.convert.log'));return q
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(convert,sources))
 run(['python3',str(W/'tools/rewrite_flagm2.py'),str(E),str(O/'sources'),'--entry-stats'],O/'flagm2.log')
 # Synthetic shim text is source, never an inherited object; remove only certified profiler hooks.
 import re
 p=E/'guest_modules_synth.s';text=p.read_bytes()
 pat=re.compile(rb'    // PF BEGIN\n    stp x29, x30, \[sp, #-16\]!\n    bl pf_bridge\n    \.word ([0-9]+), 0\n    \.quad ([0-9]+)\n    ldp x29, x30, \[sp\], #16\n    // PF END\n')
 clean,n=pat.subn(b'',text);assert b'pf_bridge' not in clean and b'PF BEGIN' not in clean
 (O/'sources/guest_modules_synth.s').write_bytes(clean)
 sys.path.insert(0,str(W/'scripts'));from cpu_abi import ABI_ID,require
 def compile_one(p):
  assert b'pf_bridge' not in p.read_bytes()
  with p.open('a') as f:f.write('\n.section .me1.cpuabi,"a"\n.asciz "'+ABI_ID.decode()+'"\n')
  before=sha(p);obj=B/(p.stem+'.o');assert not obj.exists()
  cmd=[str(C),'-c','-mcpu=cortex-a78c+crypto',str(p),'-o',str(obj)]
  run(cmd,O/(p.stem+'.compile.log'));assert sha(p)==before;require([obj])
  dest=O/'objects'/obj.name;shutil.copyfile(obj,dest)
  return dict(name=obj.name,source=str(p),source_sha256=before,object=str(dest),object_sha256=sha(dest),command=cmd,compiler_sha256=sha(C),fresh_assembly=True)
 (O/'objects').mkdir(exist_ok=False)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(compile_one,sorted((O/'sources').glob('*.s'))))
 assert len(rows)==466 and len({r['name'] for r in rows})==466
 (O/'corpus.rsp').write_text('\n'.join(r['object'] for r in rows)+'\n')
 receipt=dict(task='T2213',status='FRESH_ASSEMBLY_ONLY_VALIDATION_PENDING',rows=rows,object_count=len(rows),historical_object_fallback=False,input_manifest_sha256=sha(O/'input-manifest.json'),generation_manifest_sha256=sha(O/'generation.json'),generator_sources_sha256=sha(O/'generator-sources.json'),transform_hashes={p.name:sha(p) for p in [W/'tools/macho_asm_to_elf.py',W/'tools/rewrite_flagm2.py',Path(__file__)]},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
 (O/'corpus-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('FRESH_ASSEMBLY',len(rows))
if __name__=='__main__':main()
